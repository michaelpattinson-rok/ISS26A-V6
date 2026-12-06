#include "WaveCard.h"
#ifdef V6_NATIVE_CARD_TEST
#include "card_fixture.h"
#else
#include <Arduino.h>
#include <SPI.h>
#include <SdFat.h>
#include "hardware/gpio.h"
#include "pico/time.h"
#endif
#include <atomic>

class TeamCard final : public V6Medium {
    SdFs fs;
    FsFile file;
    FsFile index;
    V6Context config;
    char index_path[40]{};
    uint8_t batch[2048]{};
    unsigned used = 0, records = 0;
    uint64_t index_offset = 0;
    uint32_t next_flush = 0;
    bool owns_index = false, index_conflict = false, index_retry = false;
    cid_t identity{};
    bool mounted = false, identified = false, own_dir = false, powered = false;
    uint32_t off_ms = 0;

  public:
    unsigned lost = 0, index_errors = 0;
    void reset() {
        identified = own_dir = owns_index = index_conflict = index_retry = false;
        index_offset = next_flush = used = records = lost = index_errors = 0;
        config.size = 0;
    }
    void use_config(const V6Context &cfg) {
        config = cfg;
        if (cfg.size)
            append(cfg);
    }
    void append(const V6Context &record) {
        if (used + record.size > sizeof batch)
            flush_index(!index_retry);
        if (index_conflict || used + record.size > sizeof batch) {
            ++lost;
            return;
        }
        memcpy(batch + used, record.data, record.size);
        used += record.size;
        ++records;
    }
    void flush_index(bool force) {
        if (!used || !mounted || !own_dir || index_conflict || !gpio_get(15) ||
            (!force && (int32_t)(millis() - next_flush) < 0))
            return;
        next_flush = millis() + 1000;
        index_retry = true;
        if (!index) {
            if (!owns_index && fs.exists(index_path)) {
                index_conflict = true;
                ++index_errors;
                return;
            }
            if (!index.open(index_path, owns_index ? O_RDWR : O_RDWR | O_CREAT | O_EXCL)) {
                ++index_errors;
                return;
            }
            owns_index = true;
        }
        uint64_t end = index.fileSize();
        bool ok = end >= index_offset && end <= index_offset + used;
        if (!ok)
            index_conflict = true;
        unsigned have = ok ? (unsigned)(end - index_offset) : 0;
        if (ok)
            ok = index.seekSet(index_offset);
        uint8_t scratch[128];
        for (unsigned i = 0; ok && i < have; i += sizeof scratch) {
            unsigned n = have - i < sizeof scratch ? have - i : sizeof scratch;
            ok = index.read(scratch, n) == (int)n;
            if (ok && memcmp(scratch, batch + i, n)) {
                index_conflict = true;
                ok = false;
            }
        }
        if (ok && (have == used || index.write(batch + have, used - have) == used - have) && index.sync()) {
            index_retry = false;
            index_offset += used;
            used = records = 0;
        } else {
            ++index_errors;
            index.close();
        }
    }
    void saved_window(const uint8_t *raw, v6_trigger t) override {
        if (config.size) {
            V6Context row;
            row.window(config, v6_get(raw + 9, 4), v6_get(raw + 13, 8), t.channel, t.crossings, t.causes,
                       v6_get(raw + 23, 4));
            append(row);
        }
    }
    void finish_context() override { flush_index(true); }
    unsigned pending_context() const { return records; }
    Result open(uint32_t run, uint32_t segment, bool create) override {
        if (!gpio_get(15))
            return unavailable;
        if (!powered) {
            uint32_t rested = millis() - off_ms;
            if (rested < 100)
                delay(100 - rested);
            gpio_put(14, true);
            delay(15); // Qualification must measure the actual card ramp.
            powered = true;
        }
        if (!mounted) {
            SPI1.setRX(12);
            SPI1.setTX(11);
            SPI1.setSCK(10);
            if (!gpio_get(15) || !fs.begin(SdSpiConfig(13, DEDICATED_SPI, SD_SCK_MHZ(8), &SPI1)))
                return unavailable;
            cid_t cid{};
            if (!fs.card()->readCID(&cid)) {
                fs.end();
                return unavailable;
            }
            if (identified && memcmp(&identity, &cid, sizeof cid)) {
                fs.end();
                return conflict;
            }
            identity = cid;
            identified = mounted = true;
        }
        char dir[20], path[40];
        snprintf(dir, sizeof dir, "V6/%08lX", (unsigned long)run);
        snprintf(index_path, sizeof index_path, "%s/CONTEXT.IDX", dir);
        snprintf(path, sizeof path, "%s/%06lX.BIN", dir, (unsigned long)segment);
        if (!own_dir) {
            if (fs.exists(dir))
                return conflict;
            if (!fs.mkdir(dir, true))
                return unavailable;
            own_dir = true;
        }
        if (create && fs.exists(path))
            return conflict;
        if (!file.open(path, create ? O_RDWR | O_CREAT | O_EXCL : O_RDWR))
            return unavailable;
        if (create && !file.sync()) {
            file.close();
            return unavailable;
        }
        return ready;
    }
    uint64_t size() override { return file && gpio_get(15) ? file.fileSize() : UINT64_MAX; }
    bool read(uint32_t off, uint8_t *to, unsigned n) override {
        return gpio_get(15) && file.seekSet(off) && file.read(to, n) == (int)n;
    }
    bool write(uint32_t off, const uint8_t *from, unsigned n) override {
        return gpio_get(15) && file.seekSet(off) && file.write(from, n) == n;
    }
    bool sync() override { return gpio_get(15) && file.sync(); }
    void disconnect() override {
        if (index)
            index.close();
        if (file)
            file.close();
        if (mounted)
            fs.end();
        mounted = false;
    }
    void park() {
        disconnect();
        if (powered)
            SPI1.end();
        for (unsigned pin = 10; pin <= 13; pin++) {
            gpio_set_function(pin, GPIO_FUNC_SIO);
            gpio_put(pin, pin == 13);
            gpio_set_dir(pin, pin != 12);
        }
        gpio_put(14, false);
        powered = false;
        off_ms = millis();
    }
};

static TeamCard card;
static V6Storage writer;
static std::atomic<unsigned> prep_ticket{0}, prep_ack{0}, prep_run{0};
static std::atomic<WaveReservation> reservation{WaveReservation::parked};
static std::atomic<unsigned> ticket{0}, completed{0};
static std::atomic<bool> closing{false}, conflict{false}, footer{false};
static std::atomic<unsigned> written{0}, errors{0}, stalls{0}, longest{0}, stall_ms{0};
// Core 0 queues at most five fragments at closure, even if the card worker is stalled.
static constexpr unsigned ContextSlots = 16;
static V6Context requested_config, contexts[ContextSlots];
static std::atomic<unsigned> ctx_head{0}, ctx_tail{0}, ctx_refused{0}, ctx_lost{0}, ctx_errors{0};
void wave_context(const V6Context &row) {
    unsigned h = ctx_head.load(std::memory_order_relaxed);
    bool closing_snapshot = row.capture_closed_fragment();
    unsigned limit = closing_snapshot ? ContextSlots : 8;
    if (h - ctx_tail.load(std::memory_order_acquire) >= limit) {
        ++ctx_refused;
        return;
    }
    contexts[h % ContextSlots] = row;
    ctx_head.store(h + 1, std::memory_order_release);
}
static uint32_t requested_run, requested_rate, end_count;
static uint64_t requested_utc, end_frame;
// Only the writer's final queue abandonment produces entries, at most 51 per run.
struct Loss {
    uint32_t id;
    uint64_t frame;
    uint8_t why;
};
static Loss losses[52];
static std::atomic<unsigned> pushed{0}, popped{0};

void wave_prepare(uint32_t run) {
    prep_run = run;
    prep_ticket.fetch_add(1, std::memory_order_release);
}
WaveReservation wave_reservation() {
    return prep_ack.load(std::memory_order_acquire) == prep_ticket.load() ? reservation.load()
                                                                          : WaveReservation::pending;
}
void wave_start(uint32_t run, uint64_t utc, uint32_t rate, const V6Context *config) {
    requested_config = config ? *config : V6Context{};
    ctx_lost = ctx_errors = ctx_refused = 0;
    requested_run = run;
    requested_utc = utc;
    requested_rate = rate;
    closing = false;
    conflict = false;
    footer = false;
    written = 0;
    errors = 0;
    stalls = 0;
    longest = 0;
    stall_ms = 0;
    pushed = popped = 0;
    ticket.fetch_add(1, std::memory_order_release);
}
void wave_close(uint32_t n, uint64_t f) {
    end_count = n;
    end_frame = f;
    closing.store(true, std::memory_order_release);
}
bool wave_done() {
    return completed.load(std::memory_order_acquire) == ticket.load();
}
bool wave_conflict() {
    return conflict.load();
}
static void report_loss(uint32_t id, uint64_t frame, uint8_t why) {
    unsigned i = pushed.load(std::memory_order_relaxed);
    assert(i < 52);
    losses[i] = {id, frame, why};
    pushed.store(i + 1, std::memory_order_release);
}
bool wave_loss(uint32_t &id, uint64_t &frame, uint8_t &why) {
    unsigned i = popped.load(std::memory_order_relaxed);
    if (i == pushed.load(std::memory_order_acquire))
        return false;
    const Loss &l = losses[i];
    id = l.id;
    frame = l.frame;
    why = l.why;
    popped.store(i + 1);
    return true;
}
WaveStats wave_stats() {
    return {written.load(), errors.load(), stalls.load(), longest.load(), stall_ms.load(), footer.load(),
            ctx_lost.load() + ctx_refused.load(), ctx_errors.load()};
}
void setup1() {} // Core 0 establishes the safe pin state before publishing a ticket.
void loop1() {
    static unsigned active = 0;
    static bool stopping = false;
    static uint32_t close_ms = 0, retry_ms = 0;
    unsigned prep = prep_ticket.load(std::memory_order_acquire);
    if (active == completed.load() && prep != prep_ack.load()) {
        card.park();
        card.reset();
        unsigned id = prep_run.load();
        auto state = WaveReservation::parked;
        if (id) {
            auto result = card.open(id, 0, true);
            if (result != V6Medium::ready)
                card.disconnect();
            state = result == V6Medium::ready      ? WaveReservation::reserved
                    : result == V6Medium::conflict ? WaveReservation::collision
                                                   : WaveReservation::absent;
        }
        reservation = state;
        prep_ack.store(prep, std::memory_order_release);
    }
    unsigned wanted = ticket.load(std::memory_order_acquire);
    if (wanted != active) {
        // The producer may have started without waiting for a slow card. Never
        // use a handle until the reservation for this exact run has completed.
        if (prep_ack.load() != prep_ticket.load(std::memory_order_acquire)) {
            delay(1);
            return;
        }
        active = wanted;
        stopping = false;
        retry_ms = millis();
        card.use_config(requested_config);
        writer.start(requested_run, requested_utc, requested_rate,
                     reservation.load() == WaveReservation::reserved);
        if (prep_run.load() != requested_run || reservation.load() == WaveReservation::collision ||
            reservation.load() == WaveReservation::parked)
            writer.reservation_conflict();
    }
    if (active == completed.load()) {
        delay(1);
        return;
    }
    if (!stopping && closing.load(std::memory_order_acquire)) {
        stopping = true;
        close_ms = millis();
        writer.close(end_count, end_frame);
    }
    uint32_t now = millis();
    bool abandon = stopping && (writer.has_conflict() || (!gpio_get(15)) ||
                                (writer.failed() && now - close_ms >= 5000));
    if (!abandon && (int32_t)(now - retry_ms) < 0) {
        delay(1);
        return;
    }
    unsigned t = ctx_tail.load(std::memory_order_relaxed);
    unsigned h = ctx_head.load(std::memory_order_acquire);
    while (t != h) {
        card.append(contexts[t++ % ContextSlots]);
        ctx_tail.store(t, std::memory_order_release);
    }
    writer.poll(card, report_loss, abandon);
    card.flush_index(false);
    ctx_lost = card.lost + (writer.done() ? card.pending_context() : 0);
    ctx_errors = card.index_errors;
    uint32_t elapsed = millis() - now;
    if (elapsed >= 100) {
        stalls++;
        unsigned sum = stall_ms.load();
        stall_ms = elapsed > UINT32_MAX - sum ? UINT32_MAX : sum + elapsed;
    }
    if (elapsed > longest.load())
        longest = elapsed;
    written = writer.writes();
    errors = writer.errors();
    conflict = writer.has_conflict();
    retry_ms = millis() + (writer.failed() && !abandon ? 500 : 0);
    if (writer.done()) {
        card.park();
        footer = writer.footer_saved();
        completed.store(active, std::memory_order_release);
    }
    // SDK sleep leaves core 0 and its capture interrupts running.
    if (!stopping)
        delayMicroseconds(50);
}
