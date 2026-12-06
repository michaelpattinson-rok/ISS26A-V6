#ifdef V6_NATIVE_CAPTURE_TEST
#include "provider_fixture.h"
#else
#include <Arduino.h>
#include <MicroLab.h>
#include <hardware/adc.h>
#include <hardware/gpio.h>
#include <hardware/spi.h>
#include <pico/time.h>
#include <pico/rand.h>
#include <hardware/watchdog.h>
#endif
#include <math.h>
#include "capture.h"
#include "adc_setup.h"
#include "frame.h"
#include "window_queue.h"
#include "burst.h"
#include "acquisition.h"
#include "WaveCard.h"

#ifndef V6_DEFAULT_BITS
#define V6_DEFAULT_BITS 16
#endif
bool core1_separate_stack = true;
static V6Acquisition acquisition;
static constexpr unsigned Slots = 4096, Discard = 8;
static uint8_t wire[Slots * 30];
static uint64_t ordinals[Slots];
static uint8_t strobes[Slots];
enum Phase { Idle, Rails, Reserve, Warm, Sampling, Closing, Flush, Park };
static Phase phase = Idle;
static int bits = V6_DEFAULT_BITS, rate = 32000, halt = 0, mark = 0, last_mark = 0;
static int bench_strobe = 0;
static bool use_strobe = false;
static WaveReservation initial_media = WaveReservation::pending;
static uint64_t accepted_strobes, warm_strobes;
static int levels[8] = {131072, 131072, 131072, 131072, 131072, 131072, 131072, 131072};
static int32_t active_levels[8];
static unsigned width, hz, spi_hz, ring_peak, crc_errors, status_errors;
static uint32_t run_id, wait_ms, next_temp_ms, next_bg_ms, next_diag_ms, last_send_ms;
static uint64_t first_ordinal, observed_edges, dma_completed, utc_start;
static uint8_t boot_nonce[16];
static uint32_t epoch, next_alias, next_context_ms, host_context_lost;
static bool watchdog_boot, first_clock;
static V6Context run_config, host_context[6];
static unsigned context_head, context_count;
static uint32_t proposed_run, good_since;
static uint32_t retry_provider_ms;
static unsigned config_line, health_line;
static uint64_t bad_edge;
static uint64_t dashboard_edge;
static uint8_t bad_wire[30];
static bool footer_queued, spi_active;
static const char *reason = "boot";

static void output(unsigned pin, bool level) {
    gpio_init(pin);
    gpio_put(pin, level);
    gpio_set_dir(pin, true);
}
static bool submit(char topic, const char *data) {
    char name[] = {topic, 0};
    if (!MicroLab.write(name, data))
        return false;
    last_send_ms = millis();
    return true;
}
static bool diagnostic(unsigned part) {
    char line[116];
    WaveStats w = wave_stats();
    if (part == 0)
        snprintf(line, sizeof line, "%lu %s f=%llu e=%llu dma=%llu", (unsigned long)run_id, reason,
                 (unsigned long long)acquisition.next_frame(), (unsigned long long)observed_edges,
                 (unsigned long long)dma_completed);
    else if (part == 1)
        snprintf(line, sizeof line, "%lu ring=%u fifo=%u host=%u pr=%lu crc=%u st=%u refused=%lu",
                 (unsigned long)run_id, ring_peak, v6_window_high_water(), acquisition.host_peak(),
                 (unsigned long)acquisition.retries(), crc_errors, status_errors,
                 (unsigned long)acquisition.refused_windows());
    else if (part == 2)
        snprintf(line, sizeof line, "%lu sd=%u err=%u stall=%u maxms=%u stallms=%u end=%d",
                 (unsigned long)run_id, w.written, w.errors, w.stalls, w.longest_ms, w.stall_ms, w.footer);
    else if (part == 3)
        snprintf(line, sizeof line, "%lu strobe_seen=%llu accepted=%llu warm=%llu", (unsigned long)run_id,
                 (unsigned long long)v6_capture_mark_count(), (unsigned long long)accepted_strobes,
                 (unsigned long long)warm_strobes);
    else if (part == 5)
        snprintf(line, sizeof line, "%lu ctx_host_drop=%lu ctx_sd_unconfirmed=%u ctx_sd_err=%u",
                 (unsigned long)run_id, (unsigned long)host_context_lost, w.context_lost, w.context_errors);
    else {
        unsigned len = snprintf(line, sizeof line, "%lu edge=%llu wire=", (unsigned long)run_id,
                                (unsigned long long)bad_edge);
        for (unsigned i = 0; i < width * 10; i++)
            snprintf(line + len + i * 2, 3, "%02x", bad_wire[i]);
        return MicroLab.write("V6fault", line);
    }
    return MicroLab.write("V6status", line);
}
static void startup_note(const char *message) {
    char line[88];
    snprintf(line, sizeof line, "candidate=%lu %s", (unsigned long)proposed_run, message);
    MicroLab.write("V6startup", line);
}
static bool send_config() {
    char line[122];
    if (config_line == 0)
        snprintf(line, sizeof line, "%lu bits=%u rate=%u spi=%u first=%llu sd=%s mark=%s",
                 (unsigned long)run_id, width * 8, hz, spi_hz, (unsigned long long)first_ordinal,
                 initial_media == WaveReservation::reserved ? "reserved"
                 : initial_media == WaveReservation::absent ? "absent"
                                                            : "pending",
                 use_strobe ? "GP29" : "dashboard");
    else
        snprintf(line, sizeof line, "%lu thresholds=%ld/%ld/%ld/%ld/%ld/%ld/%ld/%ld", (unsigned long)run_id,
                 (long)active_levels[0], (long)active_levels[1], (long)active_levels[2],
                 (long)active_levels[3], (long)active_levels[4], (long)active_levels[5],
                 (long)active_levels[6], (long)active_levels[7]);
    if (!MicroLab.write("V6config", line))
        return false;
    ++config_line;
    return true;
}
static unsigned health_count() {
    return (use_strobe ? 5u : 4u) + (phase == Flush && bad_edge ? 1u : 0u);
}
static void host_context_enqueue(const V6Context &row) {
    if (context_count == 6) {
        ++host_context_lost;
        return;
    }
    host_context[(context_head + context_count++) % 6] = row;
}
static uint64_t read_utc_at(uint64_t mono, uint32_t &uncertainty) {
    uint64_t before = time_us_64();
    uint64_t ms = MicroLab.getAbsoluteTime(); // Milliseconds; the provider does not expose its sync accuracy.
    uint64_t after = time_us_64();
    uint64_t span = after - before;
    uncertainty = span < UINT32_MAX - 1000 ? (uint32_t)span + 1000 : UINT32_MAX;
    if (ms < 1600000000000ULL || ms > UINT64_MAX / 1000 || before < mono)
        return 0;
    uint64_t elapsed = before - mono + span / 2;
    return ms * 1000 >= elapsed ? ms * 1000 - elapsed : 0;
}
static void clock_context(bool repeat_config) {
    uint64_t edge, mono;
    v6_capture_clock(&edge, &mono);
    if (edge < first_ordinal)
        return;
    uint32_t uncertainty;
    uint64_t utc = read_utc_at(mono, uncertainty);
    V6Context anchor;
    anchor.clock(run_config, edge - first_ordinal, acquisition.next_frame(), mono, utc, uncertainty, acquisition.count());
    if (repeat_config) {
        wave_context(run_config);
        host_context_enqueue(run_config);
    }
    wave_context(anchor);
    host_context_enqueue(anchor);
}
static BurstSender burst_sender;
static uint64_t next_snapshot_frame;
static void snapshot(unsigned stage) {
    BurstSnapshot cut;
    cut.take(acquisition, run_config, stage);
    burst_sender.offer(cut);
    if (stage != 2)
        for (unsigned i=0; i<cut.size; ++i) wave_context(cut.parts[i]);
}
static void service_provider(uint32_t now) {
    if ((int32_t)(now - retry_provider_ms) < 0)
        return;
    if (const auto *part = burst_sender.front()) {
        char line[126];
        part->encode(line);
        bool ok = MicroLab.write("V6ctx", line);
        if (ok) burst_sender.retire();
        retry_provider_ms = millis() + (ok ? 2 : 10);
        return;
    }
    if (context_count && acquisition.congested()) {
        char line[126];
        host_context[context_head].encode(line);
        bool ok = MicroLab.write("V6ctx", line);
        if (ok) {
            context_head = (context_head + 1) % 6;
            --context_count;
        }
        retry_provider_ms = millis() + (ok ? 2 : 10);
        return;
    }
    uint32_t before = acquisition.retries();
    bool sent = acquisition.service(submit, phase != Sampling || now - last_send_ms >= 1000);
    unsigned delay_ms = 2; // The provider stamps each accepted row in whole milliseconds.
    if (!sent) {
        if (acquisition.retries() != before)
            delay_ms = 10;
        else if (context_count) {
            char line[126];
            host_context[context_head].encode(line);
            if (MicroLab.write("V6ctx", line)) {
                context_head = (context_head + 1) % 6;
                --context_count;
            } else
                delay_ms = 10;
        } else if (config_line < 2)
            delay_ms = send_config() ? 2 : 10;
        else if ((phase == Sampling || phase == Flush) && health_line < health_count() &&
                 acquisition.pending() < 8) {
            unsigned regular = use_strobe ? 4u : 3u;
            unsigned part = health_line < regular ? health_line : health_line == regular ? 5 : 4;
            if (diagnostic(part))
                ++health_line;
            else
                delay_ms = 10;
        }
    }
    retry_provider_ms = millis() + delay_ms;
}
static void sleep_rails() {
    gpio_put(7, false);
    if (spi_active) {
        spi_deinit(spi0);
        spi_active = false;
    }
    output(2, false);
    output(3, false);
    gpio_init(4);
    gpio_disable_pulls(4);
    gpio_put(8, false);
}
static void end_run(const char *cause, uint8_t gap) {
    v6_capture_stop();
    observed_edges = v6_capture_edges();
    dma_completed = v6_capture_completions();
    ring_peak = v6_capture_high_water();
    acquisition.close(gap);
    snapshot(1);
    wave_close(acquisition.count(), acquisition.next_frame());
    reason = cause;
    health_line = 0;
    footer_queued = false;
    phase = Closing;
}
static void startup_failure(const char *cause) {
    v6_capture_stop();
    gpio_put(7, false);
    wave_prepare(0);
    reason = cause;
    phase = Park;
    startup_note(cause);
}
static int16_t thermometer(unsigned channel) {
    adc_select_input(channel);
    adc_read();
    unsigned sum = 0;
    for (unsigned i = 0; i < 8; i++)
        sum += adc_read();
    float raw = sum / 8.0f;
    if (raw <= 1 || raw >= 4094)
        return INT16_MIN;
    float c = 1.0f / (1.0f / 298.15f + logf(raw / (4095.0f - raw)) / 3570.0f) - 273.15f;
    return c >= -150 && c <= 160 ? (int16_t)lroundf(100 * c) : INT16_MIN;
}
void setup() {
    output(2, false);
    output(3, false);
    gpio_init(4);
    gpio_disable_pulls(4);
    output(8, false);
    output(14, false);
    output(5, true);
    output(13, true);
    output(7, false);
    output(9, false);
    output(10, false);
    output(11, false);
    gpio_init(12);
    gpio_disable_pulls(12);
    gpio_init(15);
    gpio_disable_pulls(15);
    gpio_init(6);
    gpio_disable_pulls(6);
    adc_init();
    for (unsigned p = 26; p <= 28; p++)
        adc_gpio_init(p);
    rng_128_t nonce;
    get_rand_128(&nonce);
    memcpy(boot_nonce, &nonce, sizeof boot_nonce);
    next_alias = v6_crc32(boot_nonce, sizeof boot_nonce);
    watchdog_boot = watchdog_caused_reboot();
    MicroLab.begin();
    MicroLab.setCameraLED("off");
    MicroLab.linkToTopic("v6_bits", bits);
    MicroLab.linkToTopic("v6_rate", rate);
    MicroLab.linkToTopic("v6_stop", halt);
    MicroLab.linkToTopic("v6_mark", mark);
    MicroLab.linkToTopic("v6_strobe", bench_strobe);
    for (unsigned i = 0; i < 8; i++) {
        char key[] = "v6_thr0";
        key[6] = '0' + i;
        MicroLab.linkToTopic(key, levels[i]);
    }
    wait_ms = millis() + 100;
    next_bg_ms = millis();
}
void loop() {
    uint32_t now = millis();
    if (phase == Sampling || phase == Closing || phase == Flush) {
        service_provider(now);
    }
    if ((int32_t)(now - next_bg_ms) >= 0) {
        MicroLab.doBackgroundTasks();
        next_bg_ms = millis() + 2;
    }
    now = millis();
    if (phase == Park) {
        if (wave_reservation() == WaveReservation::parked) {
            sleep_rails();
            wait_ms = now + 2000;
            phase = Idle;
        }
        return;
    } else if (phase == Idle) {
        if (halt) {
            wait_ms = now;
            return;
        }
        if ((int32_t)(now - wait_ms) < 0)
            return;
        if (epoch == UINT32_MAX)
            return;
        if ((bits != 16 && bits != 24) || (rate != 4000 && rate != 16000 && rate != 32000) ||
            (bench_strobe != 0 && bench_strobe != 1)) {
            wait_ms = now + 2000;
            startup_note("invalid configuration");
            return;
        }
        for (int v : levels)
            if (v < 0 || v > 8388607) {
                wait_ms = now + 2000;
                startup_note("invalid threshold");
                return;
            }
        for (unsigned i = 0; i < 8; i++)
            active_levels[i] = levels[i];
        use_strobe = bench_strobe == 1;
        ++epoch;
        if (!++next_alias)
            ++next_alias;
        proposed_run = next_alias;
        width = bits / 8;
        hz = rate;
        gpio_put(8, true);
        wait_ms = now;
        good_since = 0;
        phase = Rails;
        return;
    }
    if (phase == Rails) {
        if (halt || now - wait_ms > 1500) {
            startup_failure("rail timeout or stop");
            return;
        }
        if (!gpio_get(15)) {
            good_since = 0;
            return;
        }
        if (!good_since)
            good_since = now;
        if (now - good_since < 100)
            return;
        gpio_put(7, true);
        busy_wait_us_32(1000);
        spi_hz = spi_init(spi0, 8000000);
        spi_active = true;
        spi_set_format(spi0, 8, SPI_CPOL_0, SPI_CPHA_1, SPI_MSB_FIRST);
        for (unsigned p = 2; p <= 4; p++)
            gpio_set_function(p, GPIO_FUNC_SPI);
        if (!spi_hz || spi_hz > 8333334 || (uint64_t)10 * width * 8 * hz >= spi_hz || !gpio_get(15) ||
            !v6_adc_setup(v6_spi0_transfer, width, hz)) {
            startup_failure("ADC setup");
            return;
        }
        wave_prepare(proposed_run);
        wait_ms = now;
        phase = Reserve;
        return;
    }
    if (phase == Reserve) {
        if (halt || !gpio_get(15)) {
            startup_failure("reserve interrupted");
            return;
        }
        auto result = wave_reservation();
        if (result == WaveReservation::pending && now - wait_ms < 2000)
            return;
        if (result == WaveReservation::parked) {
            startup_failure("reservation cancelled");
            return;
        }
        if (result == WaveReservation::collision) {
            if (proposed_run == UINT32_MAX) {
                startup_failure("run namespace exhausted");
                return;
            }
            next_alias = ++proposed_run;
            wave_prepare(proposed_run);
            wait_ms = now;
            return;
        }
        initial_media = result;
        bool armed = use_strobe ? v6_capture_begin_marked(wire, ordinals, strobes, Slots, width, hz)
                                : v6_capture_begin_synced(wire, ordinals, Slots, width, hz);
        if (!armed) {
            startup_failure("DMA or IRQ ownership");
            return;
        }
        warm_strobes = accepted_strobes = 0;
        phase = Warm;
        wait_ms = now;
        return;
    }
    if (phase == Warm || phase == Sampling) {
        bool live = phase == Sampling;
        if (live && !use_strobe && mark != last_mark) {
            last_mark = mark;
            dashboard_edge = v6_capture_edges() + 1;
        }
        bool timed_out = time_us_32() - v6_capture_last_us() > 100000u;
        if (halt || !gpio_get(15) || v6_capture_lost_sync() || timed_out || (live && wave_conflict())) {
            const char *label = halt                                 ? "operator stop"
                                : !gpio_get(15)                      ? "power lost"
                                : timed_out                          ? "no DRDY"
                                : live && wave_conflict()            ? "card identity conflict"
                                : v6_capture_fault() == V6_RING_FULL ? "wire ring full"
                                : v6_capture_fault() == V6_DMA_BUSY  ? "overlapping DRDY"
                                                                     : "late DRDY";
            if (live)
                end_run(label, halt ? 0 : V6_MISSING);
            else
                startup_failure(label);
            return;
        }
        for (unsigned n = 0; n < 512; n++) {
            uint64_t edge;
            bool rising = false;
            const uint8_t *data = v6_capture_front_marked(&edge, &rising);
            if (!data)
                break;
            if (phase == Warm && edge <= Discard) {
                warm_strobes += rising;
                v6_capture_retire();
                continue;
            }
            int32_t samples[8];
            if (!v6_decode_frame(data, 10 * width, samples)) {
                if (v6_frame_crc_ok(data, 10 * width))
                    ++status_errors;
                else
                    ++crc_errors;
                if (phase == Warm)
                    startup_failure("ADC warmup status or CRC");
                else {
                    bad_edge = edge;
                    memcpy(bad_wire, data, 10 * width);
                    end_run("ADC status or CRC", V6_BAD_ADC);
                }
                return;
            }
            if (phase == Warm) {
                uint64_t first_sample = v6_capture_first_us() + ((edge - 1) * 1000000u) / hz;
                uint32_t uncertainty;
                utc_start = read_utc_at(first_sample, uncertainty);
                run_id = proposed_run;
                first_ordinal = edge;
                last_mark = mark;
                dashboard_edge = 0;
                v6_window_reset_peak();
                acquisition.start(run_id, utc_start, hz, active_levels);
                run_config.config(boot_nonce, epoch, run_id, width * 8, use_strobe | (watchdog_boot << 1),
                                  hz, spi_hz, first_ordinal, active_levels);
                wave_start(run_id, utc_start, hz, &run_config);
                context_head = context_count = host_context_lost = 0;
                host_context_enqueue(run_config);
                first_clock = true;
                next_snapshot_frame = hz;
                next_context_ms = now;
                config_line = 0;
                health_line = 5;
                retry_provider_ms = now;
                next_temp_ms = now;
                next_diag_ms = now + 60000;
                ring_peak = crc_errors = status_errors = 0;
                bad_edge = 0;
                reason = "capture";
                phase = Sampling;
            }
            bool marked = use_strobe ? rising : edge == dashboard_edge;
            if (!acquisition.sample(edge - first_ordinal, samples, marked)) {
                end_run("frame discontinuity or identifier exhausted", V6_MISSING);
                return;
            }
            if (acquisition.next_frame() == next_snapshot_frame) {
                snapshot(0);
                next_snapshot_frame += hz;
            }
            accepted_strobes += rising;
            v6_capture_retire();
        }
        if (phase == Sampling && (int32_t)(now - next_context_ms) >= 0) {
            clock_context(!first_clock);
            first_clock = false;
            next_context_ms = now + 60000;
        }
        if (phase == Sampling && (int32_t)(now - next_temp_ms) >= 0) {
            int16_t temp[3] = {thermometer(0), thermometer(1), thermometer(2)};
            acquisition.temperature(v6_capture_edges() - first_ordinal, temp);
            next_temp_ms = now + 60000;
        }
        if (phase == Sampling && (int32_t)(now - next_diag_ms) >= 0 && acquisition.pending() < 8) {
            observed_edges = v6_capture_edges();
            dma_completed = v6_capture_completions();
            ring_peak = v6_capture_high_water();
            health_line = 0;
            next_diag_ms = now + 60000;
        }
    } else if (phase == Closing) {
        uint32_t id;
        uint64_t f;
        uint8_t why;
        bool done = wave_done(); // Acquire the publisher before the final drain.
        while (wave_loss(id, f, why))
            acquisition.gap(id, f, why);
        if (done) {
            snapshot(2);
            acquisition.footer();
            footer_queued = true;
            sleep_rails();
            phase = Flush;
        }
    } else if (phase == Flush && footer_queued && !acquisition.pending() && !context_count && !burst_sender.front() && config_line == 2) {
        if (health_line < health_count())
            return;
        MicroLab.flush();
        phase = Idle;
        wait_ms = millis() + 1000;
    }
}
