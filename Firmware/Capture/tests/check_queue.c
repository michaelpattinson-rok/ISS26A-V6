// Native FIFO regression, also exercises the resume boundary after 50 arrivals.
#include "window_queue.h"
#include <assert.h>
#include <string.h>

int main(void) {
    unsigned length;
    assert(!v6_window_front(&length) && !v6_window_retire());
    assert(!v6_window_publish(1));
    assert(v6_window_reserve() && !v6_window_reserve());
    assert(!v6_window_publish(V6_WINDOW_BYTES + 1));
    for (unsigned round = 0; round < 80; ++round) {
        for (unsigned i = 0; i < V6_QUEUE_CAPACITY; ++i) {
            uint8_t *p = v6_window_reserve();
            assert(p);
            memset(p, (uint8_t)(round+i), V6_WINDOW_BYTES);
            assert(v6_window_publish(V6_WINDOW_BYTES));
        }
        assert(!v6_window_reserve());
        for (unsigned i = 0; i < V6_QUEUE_CAPACITY; ++i) {
            const uint8_t *p = v6_window_front(&length);
            assert(p && length == V6_WINDOW_BYTES);
            assert(v6_window_front(&length) == p);
            for (unsigned j = 0; j < length; ++j)
                assert(p[j] == (uint8_t)(round+i));
            assert(v6_window_retire());
        }
    }
    assert(!v6_window_front(&length));
}
