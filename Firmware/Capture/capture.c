#include "capture.h"
#ifdef V6_NATIVE_DMA_TEST
#include "dma_fixture.h"
#else
#include "hardware/dma.h"
#include "hardware/gpio.h"
#include "hardware/irq.h"
#include "hardware/spi.h"
#include "hardware/sync.h"
#include "pico/time.h"
#endif

enum { ADC_CS = 5, ADC_READY = 6 };
static int rx = -1, tx = -1;
static uint8_t null_command;
static uint8_t *samples;
static uint64_t *indices;
enum { BENCH_STROBE = 29 };
static uint8_t *markers;
static bool last_level;
static volatile uint64_t strobes;
static unsigned width, limit;
static unsigned read_slot, write_slot;
static volatile unsigned buffered, high_water;
static volatile uint64_t edges;
static volatile uint64_t completions;
static volatile unsigned fault;
static volatile uint64_t first_us;
static volatile uint32_t last_us;
static unsigned max_interval_us;
static volatile bool armed, lost_sync;
static bool gpio_irq_was_enabled, dma_irq_was_enabled;

static void ready_edge(void);
static void dma_complete(void);

static void gpio_irq(void) {
    if (gpio_get_irq_event_mask(ADC_READY) & GPIO_IRQ_EDGE_FALL) {
        gpio_acknowledge_irq(ADC_READY, GPIO_IRQ_EDGE_FALL);
        ready_edge();
    }
}

bool v6_spi0_transfer(const uint8_t *command, uint8_t *response, size_t length) {
    if (rx >= 0 || !command || !response || (length != 20 && length != 30) ||
        !gpio_get(ADC_CS) || spi_is_readable(spi0) || spi_is_busy(spi0)) return false;
    gpio_put(ADC_CS, false);
    int received = spi_write_read_blocking(spi0, command, response, length);
    while (spi_is_busy(spi0)) tight_loop_contents();
    gpio_put(ADC_CS, true);
    return received == (int)length;
}

static void arm_slot(void) {
    dma_channel_set_write_addr(rx, samples + write_slot * width, false);
    dma_channel_set_trans_count(rx, width, false);
    dma_channel_set_trans_count(tx, width, false);
    armed = true;
}

static bool begin(uint8_t *wire, uint64_t *edge_index, unsigned frames,
                  unsigned word_bytes, unsigned rate, uint8_t *marks) {
    if (rx >= 0 || !wire || !edge_index || !frames ||
        (word_bytes != 2 && word_bytes != 3) || frames > UINT32_MAX / (10 * word_bytes))
        return false;
    const unsigned format = SPI_SSPCR0_DSS_BITS | SPI_SSPCR0_FRF_BITS |
                            SPI_SSPCR0_SPH_BITS | SPI_SSPCR0_SPO_BITS;
    if ((spi_get_hw(spi0)->cr0 & format) != (SPI_SSPCR0_SPH_BITS | 7u) ||
        spi_get_hw(spi0)->cr1 != SPI_SSPCR1_SSE_BITS || spi_is_busy(spi0) ||
        spi_is_readable(spi0) || !gpio_get(ADC_CS) ||
        irq_get_exclusive_handler(DMA_IRQ_0) || irq_get_exclusive_handler(IO_IRQ_BANK0) ||
        irq_get_priority(DMA_IRQ_0) != irq_get_priority(IO_IRQ_BANK0))
        return false;
    rx = dma_claim_unused_channel(false);
    if (rx < 0) return false;
    tx = dma_claim_unused_channel(false);
    if (tx < 0) {
        dma_channel_unclaim(rx);
        rx = -1;
        return false;
    }
    samples = wire;
    indices = edge_index;
    width = 10 * word_bytes;
    limit = frames;
    read_slot = write_slot = 0;
    buffered = high_water = 0;
    edges = 0;
    completions=0; fault=0;
    first_us = 0;
    last_us = time_us_32();
    max_interval_us = rate ? (1500000u + rate-1)/rate : 0;
    lost_sync = false;

    dma_channel_config rc = dma_channel_get_default_config(rx);
    channel_config_set_transfer_data_size(&rc, DMA_SIZE_8);
    channel_config_set_dreq(&rc, spi_get_dreq(spi0, false));
    channel_config_set_read_increment(&rc, false);
    channel_config_set_write_increment(&rc, true);
    dma_channel_configure(rx, &rc, wire, &spi_get_hw(spi0)->dr, width, false);

    dma_channel_config tc = dma_channel_get_default_config(tx);
    channel_config_set_transfer_data_size(&tc, DMA_SIZE_8);
    channel_config_set_dreq(&tc, spi_get_dreq(spi0, true));
    channel_config_set_read_increment(&tc, false);
    channel_config_set_write_increment(&tc, false);
    dma_channel_configure(tx, &tc, &spi_get_hw(spi0)->dr, &null_command, width, false);
    uint32_t flags = save_and_disable_interrupts();
    gpio_irq_was_enabled = irq_is_enabled(IO_IRQ_BANK0);
    dma_irq_was_enabled = irq_is_enabled(DMA_IRQ_0);
    gpio_add_raw_irq_handler(ADC_READY, gpio_irq);
    irq_add_shared_handler(DMA_IRQ_0, dma_complete, PICO_SHARED_IRQ_HANDLER_DEFAULT_ORDER_PRIORITY);
    dma_channel_acknowledge_irq0(rx);
    dma_channel_set_irq0_enabled(rx, true);
    arm_slot();
    markers = marks;
    strobes = 0;
    if (markers) {
        gpio_init(BENCH_STROBE);
        gpio_set_dir(BENCH_STROBE, false);
        gpio_disable_pulls(BENCH_STROBE);
        gpio_set_input_enabled(BENCH_STROBE, true);
        last_level = gpio_get(BENCH_STROBE);
    }
    // A short SYNC clears both FIFO positions. Finish setup before releasing
    // SYNC so the next conversion has a receiver ready for its falling edge.
    if (rate) {
        gpio_put(7, false);
        busy_wait_us_32(4);
    }
    gpio_set_irq_enabled(ADC_READY, GPIO_IRQ_EDGE_FALL, true);
    irq_set_enabled(IO_IRQ_BANK0, true);
    irq_set_enabled(DMA_IRQ_0, true);
    if (rate) gpio_put(7, true);
    restore_interrupts(flags);
    return true;
}

bool v6_capture_begin(uint8_t *wire, uint64_t *index, unsigned frames, unsigned bytes) {
    return begin(wire, index, frames, bytes, 0, NULL);
}
bool v6_capture_begin_synced(uint8_t *wire, uint64_t *index, unsigned frames, unsigned bytes,
                             unsigned rate) {
    if (rate != 4000 && rate != 16000 && rate != 32000) return false;
    return begin(wire, index, frames, bytes, rate, NULL);
}
bool v6_capture_begin_marked(uint8_t *wire, uint64_t *index, uint8_t *marks, unsigned frames,
                             unsigned bytes, unsigned rate) {
    if (!marks || (rate != 4000 && rate != 16000 && rate != 32000)) return false;
    return begin(wire, index, frames, bytes, rate, marks);
}
uint64_t v6_capture_mark_count(void) {
    uint32_t state = save_and_disable_interrupts();
    uint64_t count = strobes;
    restore_interrupts(state);
    return count;
}
uint64_t v6_capture_first_us(void) {
    uint32_t flags = save_and_disable_interrupts();
    uint64_t t = first_us;
    restore_interrupts(flags);
    return t;
}
uint32_t v6_capture_last_us(void) { return last_us; }
// Called on core 0 during capture, within the 100 ms DRDY timeout.
void v6_capture_clock(uint64_t *edge, uint64_t *monotonic_us) {
    uint32_t flags = save_and_disable_interrupts();
    uint64_t now = time_us_64();
    *edge = edges;
    *monotonic_us = now - ((uint32_t)now - last_us);
    restore_interrupts(flags);
}

static void ready_edge(void) {
    if (rx < 0 || lost_sync) return;
    bool rising = false;
    if (markers) {
        bool level = gpio_get(BENCH_STROBE);
        rising = level && !last_level;
        last_level = level;
        if (rising) ++strobes;
    }
    ++edges;
    uint32_t now = time_us_32();
    if (edges == 1) first_us = time_us_64();
    bool late = edges > 1 && max_interval_us && now - last_us > max_interval_us;
    last_us = now;
    if (!armed || late) {
        fault = !armed ? (buffered == limit ? V6_RING_FULL : V6_DMA_BUSY) : V6_EDGE_LATE;
        lost_sync = true;
        return;
    }
    armed = false;
    if(markers) markers[write_slot]=rising;
    indices[write_slot] = edges;
    gpio_put(ADC_CS, false);
    dma_start_channel_mask((1u << rx) | (1u << tx));
}

static void dma_complete(void) {
    if (rx < 0 || !dma_channel_get_irq0_status(rx)) return;
    dma_channel_acknowledge_irq0(rx);
    ++completions;
    // RX completion follows the last sampled bit. Finish the CS hold interval.
    while (spi_is_busy(spi0)) tight_loop_contents();
    gpio_put(ADC_CS, true);
    __dmb();
    if (lost_sync) return;  // The in-flight conversion has ambiguous timing.
    write_slot = write_slot + 1 == limit ? 0 : write_slot + 1;
    ++buffered;
    if (buffered > high_water) high_water = buffered;
    if (buffered < limit) arm_slot();
}

const uint8_t *v6_capture_front(uint64_t *edge_index) { return v6_capture_front_marked(edge_index, NULL); }
const uint8_t *v6_capture_front_marked(uint64_t *edge_index, bool *rising) {
    if (!edge_index || !buffered) return NULL;
    __dmb();
    *edge_index = indices[read_slot];
    if (rising) *rising = markers && markers[read_slot];
    return samples + read_slot * width;
}

bool v6_capture_retire(void) {
    uint32_t flags = save_and_disable_interrupts();
    bool valid = buffered != 0;
    if (valid) {
        bool was_full = buffered == limit;
        read_slot = read_slot + 1 == limit ? 0 : read_slot + 1;
        --buffered;
        if (was_full && rx >= 0 && !lost_sync) arm_slot();
    }
    restore_interrupts(flags);
    return valid;
}

unsigned v6_capture_high_water(void) { return high_water; }
uint64_t v6_capture_edges(void) {
    uint32_t flags = save_and_disable_interrupts();
    uint64_t count = edges;
    restore_interrupts(flags);
    return count;
}
bool v6_capture_lost_sync(void) { return lost_sync; }
unsigned v6_capture_fault(void) { return fault; }
uint64_t v6_capture_completions(void) {
    uint32_t flags = save_and_disable_interrupts();
    uint64_t count = completions;
    restore_interrupts(flags);
    return count;
}

void v6_capture_stop(void) {
    uint32_t flags = save_and_disable_interrupts();
    if (rx >= 0) {
        armed = false;
        gpio_set_irq_enabled(ADC_READY, GPIO_IRQ_EDGE_FALL, false);
        gpio_remove_raw_irq_handler(ADC_READY, gpio_irq);
        irq_remove_handler(DMA_IRQ_0, dma_complete);
        irq_set_enabled(IO_IRQ_BANK0, gpio_irq_was_enabled);
        irq_set_enabled(DMA_IRQ_0, dma_irq_was_enabled);
        dma_channel_set_irq0_enabled(rx, false);
        dma_channel_abort(tx);
        dma_channel_abort(rx);
        while (spi_is_busy(spi0)) tight_loop_contents();
        gpio_put(ADC_CS, true);
        while (spi_is_readable(spi0)) (void)spi_get_hw(spi0)->dr;
        dma_channel_acknowledge_irq0(rx);
        dma_channel_cleanup(tx);
        dma_channel_cleanup(rx);
        dma_channel_unclaim(tx);
        dma_channel_unclaim(rx);
        if(markers) {
            gpio_set_input_enabled(BENCH_STROBE,false);
            markers=NULL;
        }
        rx = tx = -1;
    }
    restore_interrupts(flags);
}
