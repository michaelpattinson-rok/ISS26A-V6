#define V6_NATIVE_DMA_TEST
#include "../capture.c"
#include <cstdio>
#include <initializer_list>

int main() {
    uint8_t wire[8 * 30], markers[8];
    uint64_t slots[8], ordinal;
    hw::pins[5] = true;
    for (unsigned width : {2u, 3u}) {
        hw::pins[29] = true; // Already high at arm. Wait for a low before the first rising mark.
        assert(v6_capture_begin_marked(wire, slots, markers, 8, width, 32000));
        assert(hw::input_enabled[29]);
        for (unsigned base = 0; base < 32; base += 8) {
            for (unsigned i = 0; i < 8; i++) {
                hw::pins[29] = i == 0 || i == 2 || i == 3 || i >= 6;
                hw::us += 31;
                gpio_irq();
                dma_complete();
            }
            hw::pins[29] = false;
            for (unsigned i = 0; i < 8; i++) {
                bool marked = false;
                assert(v6_capture_front_marked(&ordinal, &marked) == wire + i * 10 * width);
                assert(ordinal == base + i + 1 && marked == (i == 2 || i == 6));
                assert(v6_capture_retire());
            }
        }
        assert(!v6_capture_lost_sync() && v6_capture_mark_count() == 8);
        hw::us += 150;
        gpio_irq();
        assert(v6_capture_lost_sync() && v6_capture_fault() == V6_EDGE_LATE);
        assert(!v6_capture_front(&ordinal));
        v6_capture_stop();
        assert(!hw::input_enabled[29] && !hw::owned[0] && !hw::owned[1]);
        unsigned touched = hw::gp29_access;
        hw::us = (1ULL << 32) - 50;
        assert(v6_capture_begin_synced(wire, slots, 8, width, 32000));
        hw::us += 31;
        gpio_irq();
        dma_complete();
        uint64_t edge_time = hw::us, snapshot, edge;
        hw::us += 90; // The foreground timer wraps after the last interrupt.
        v6_capture_clock(&edge, &snapshot);
        assert(edge == 1 && snapshot == edge_time);
        bool marked = true;
        assert(v6_capture_front_marked(&ordinal, &marked) && !marked);
        v6_capture_stop();
        assert(hw::gp29_access == touched);
    }
    puts("Both actual DMA handlers retained GP29 rising ordinals at eight frames backlog and across ring "
         "wrap; ordinary capture left GP29 untouched.");
}
