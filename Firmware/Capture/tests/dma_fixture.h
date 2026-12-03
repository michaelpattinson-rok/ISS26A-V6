// Substitute Pico registers only. The interrupt handlers, ring, timestamps
// and marker logic in this test are the production implementation.
#pragma once
#include <cassert>
#include <cstdint>
#include <cstring>
namespace hw {
inline bool pins[30]{}, input_enabled[30]{}, owned[2]{}, irq_enabled[2]{};
inline unsigned gp29_access = 0;
inline uint64_t us = 10000;
struct Spi {
    unsigned cr0 = 0x87, cr1 = 2, dr = 0;
};
inline Spi port;
} // namespace hw
constexpr int spi0 = 0, SPI_SSPCR0_DSS_BITS = 15, SPI_SSPCR0_FRF_BITS = 48, SPI_SSPCR0_SPH_BITS = 128,
              SPI_SSPCR0_SPO_BITS = 64, SPI_SSPCR1_SSE_BITS = 2, DMA_IRQ_0 = 0, IO_IRQ_BANK0 = 1,
              DMA_SIZE_8 = 0, GPIO_IRQ_EDGE_FALL = 4, PICO_SHARED_IRQ_HANDLER_DEFAULT_ORDER_PRIORITY = 128;
template <typename... T> inline void unused(T &&...) {}
inline hw::Spi *spi_get_hw(int) {
    return &hw::port;
}
inline bool gpio_get(unsigned p) {
    hw::gp29_access += p == 29;
    return hw::pins[p];
}
inline void gpio_init(unsigned p) {
    hw::gp29_access += p == 29;
}
inline void gpio_set_dir(unsigned p, bool out) {
    assert(p == 29 && !out);
}
inline void gpio_disable_pulls(unsigned p) {
    assert(p == 29);
}
inline void gpio_set_input_enabled(unsigned p, bool on) {
    hw::input_enabled[p] = on;
}
inline void gpio_put(unsigned p, bool on) {
    assert(p != 29);
    hw::pins[p] = on;
}
inline int dma_claim_unused_channel(bool) {
    for (int n = 0; n < 2; n++)
        if (!hw::owned[n]) {
            hw::owned[n] = true;
            return n;
        }
    return -1;
}
inline void dma_channel_unclaim(int n) {
    assert(hw::owned[n]);
    hw::owned[n] = false;
}
inline bool irq_is_enabled(int n) {
    return hw::irq_enabled[n];
}
inline void irq_set_enabled(int n, bool on) {
    hw::irq_enabled[n] = on;
}
inline uint64_t time_us_64() {
    return hw::us;
}
inline uint32_t time_us_32() {
    return hw::us;
}
inline void busy_wait_us_32(unsigned us) {
    hw::us += us;
}
inline unsigned gpio_get_irq_event_mask(unsigned) {
    return GPIO_IRQ_EDGE_FALL;
}
inline bool dma_channel_get_irq0_status(int) {
    return true;
}
inline bool spi_is_readable(int) {
    return false;
}
inline bool spi_is_busy(int) {
    return false;
}
inline int spi_write_read_blocking(int, const uint8_t *, uint8_t *, int n) {
    return n;
}
using dma_channel_config = int;
inline int dma_channel_get_default_config(int) {
    return 0;
}
inline int spi_get_dreq(int, bool) {
    return 0;
}
inline int irq_get_exclusive_handler(int) {
    return 0;
}
inline unsigned irq_get_priority(int) {
    return 128;
}
inline uint32_t save_and_disable_interrupts() {
    return 0;
}
#define restore_interrupts unused
#define gpio_acknowledge_irq unused
#define dma_channel_set_write_addr unused
#define dma_channel_set_trans_count unused
#define channel_config_set_transfer_data_size unused
#define channel_config_set_dreq unused
#define channel_config_set_read_increment unused
#define channel_config_set_write_increment unused
#define dma_channel_configure unused
#define gpio_add_raw_irq_handler unused
#define irq_add_shared_handler unused
#define dma_channel_acknowledge_irq0 unused
#define dma_channel_set_irq0_enabled unused
#define gpio_set_irq_enabled unused
#define dma_start_channel_mask unused
#define gpio_remove_raw_irq_handler unused
#define irq_remove_handler unused
#define dma_channel_abort unused
#define dma_channel_cleanup unused
#define tight_loop_contents unused
#define __dmb unused
