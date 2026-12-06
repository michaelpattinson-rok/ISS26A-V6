#include "window_queue.h"
#include <stdatomic.h>
#include <stddef.h>

typedef struct {
    uint16_t length;
    v6_trigger trigger;
    uint8_t bytes[V6_WINDOW_BYTES];
} window_slot;

static window_slot slots[V6_QUEUE_CAPACITY + 1];
static atomic_uint head, tail;
static bool reserved;
static unsigned peak;

static unsigned next(unsigned index) {
    return index == V6_QUEUE_CAPACITY ? 0 : index + 1;
}

uint8_t *v6_window_reserve(void) {
    return v6_window_reserve_slots(0);
}

uint8_t *v6_window_reserve_slots(unsigned leave_free) {
    unsigned index = atomic_load_explicit(&head, memory_order_relaxed);
    unsigned consumer = atomic_load_explicit(&tail, memory_order_acquire);
    unsigned occupied = (index + V6_QUEUE_CAPACITY + 1 - consumer) % (V6_QUEUE_CAPACITY + 1);
    if (reserved || V6_QUEUE_CAPACITY - occupied <= leave_free)
        return NULL;
    reserved = true;
    return slots[index].bytes;
}

bool v6_window_publish(unsigned length) {
    return v6_window_publish_trigger(length, (v6_trigger){0, 0, 0});
}
v6_trigger v6_window_front_trigger(void) {
    return slots[atomic_load_explicit(&tail, memory_order_relaxed)].trigger;
}
bool v6_window_publish_trigger(unsigned length, v6_trigger trigger) {
    if (!reserved) return false;
    reserved = false;
    if (!length || length > V6_WINDOW_BYTES) return false;
    unsigned index = atomic_load_explicit(&head, memory_order_relaxed);
    slots[index].trigger = trigger;
    slots[index].length = length;
    unsigned consumer = atomic_load_explicit(&tail,memory_order_acquire);
    unsigned occupancy = (index+V6_QUEUE_CAPACITY+1-consumer)%(V6_QUEUE_CAPACITY+1)+1;
    if (occupancy>peak) peak=occupancy;
    atomic_store_explicit(&head, next(index), memory_order_release);
    return true;
}
unsigned v6_window_high_water(void) { return peak; }
void v6_window_reset_peak(void) { peak=0; }

const uint8_t *v6_window_front(unsigned *length) {
    unsigned index = atomic_load_explicit(&tail, memory_order_relaxed);
    if (!length || index == atomic_load_explicit(&head, memory_order_acquire))
        return NULL;
    *length = slots[index].length;
    return slots[index].bytes;
}

bool v6_window_retire(void) {
    unsigned index = atomic_load_explicit(&tail, memory_order_relaxed);
    if (index == atomic_load_explicit(&head, memory_order_acquire)) return false;
    atomic_store_explicit(&tail, next(index), memory_order_release);
    return true;
}
