#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

// Blocking SPI0 register exchange for v6_adc_setup, before starting DMA.
bool v6_spi0_transfer(const uint8_t *command, uint8_t *response, size_t length);

// The bench caller owns SPI0, GP5 and GP6 and calls begin/stop on one core.
// Start after verifying MODE/CLOCK and draining the ADC FIFO. Use 8 bit mode 1.
// Each buffer holds 'frames' slots. Wire storage uses 10 * word_bytes per slot.
bool v6_capture_begin(uint8_t *wire, uint64_t *edge_index, unsigned frames,
                      unsigned word_bytes);
// Arm both IRQs and synchronize the ADC with a short GP7 pulse. A DRDY
// interval longer than 1.5 nominal periods ends this epoch as ambiguous.
bool v6_capture_begin_synced(uint8_t *wire, uint64_t *edge_index, unsigned frames,
                             unsigned word_bytes, unsigned rate);
// Optional bench input on GP29. Supply one marker byte per DMA slot. A rising
// level between successive sampled DRDY interrupts marks the latter ordinal.
bool v6_capture_begin_marked(uint8_t *wire, uint64_t *edge_index, uint8_t *marks, unsigned frames,
                            unsigned word_bytes, unsigned rate);
uint64_t v6_capture_mark_count(void);
uint64_t v6_capture_first_us(void);
uint32_t v6_capture_last_us(void);
void v6_capture_clock(uint64_t *edge, uint64_t *monotonic_us);
// One foreground consumer on the IRQ core. Retire after decoding or copying.
const uint8_t *v6_capture_front(uint64_t *edge_index);
const uint8_t *v6_capture_front_marked(uint64_t *edge_index, bool *rising);
bool v6_capture_retire(void);
unsigned v6_capture_high_water(void);
uint64_t v6_capture_edges(void);
uint64_t v6_capture_completions(void);
enum { V6_EDGE_LATE=1, V6_RING_FULL=2, V6_DMA_BUSY=3 };
unsigned v6_capture_fault(void);
bool v6_capture_lost_sync(void);
// Call on the same core. Discards any in-flight slot and releases both channels.
void v6_capture_stop(void);

#ifdef __cplusplus
}
#endif
