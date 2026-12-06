#pragma once
#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif
enum { V6_WINDOW_BYTES = 1563, V6_QUEUE_CAPACITY = 51 };

// One producer reserves space, encodes one complete framed window, then publishes.
// A null reserve means full. Report the dropped ID through the event logger.
uint8_t *v6_window_reserve(void);
uint8_t *v6_window_reserve_slots(unsigned leave_free);
typedef struct { uint8_t channel, crossings, causes; } v6_trigger;
bool v6_window_publish(unsigned length);
bool v6_window_publish_trigger(unsigned length, v6_trigger trigger);
v6_trigger v6_window_front_trigger(void);
// One consumer retires only after successful storage. The pointer stays valid
// while a write is in flight or a failed write is being reconciled.
const uint8_t *v6_window_front(unsigned *length);
bool v6_window_retire(void);
unsigned v6_window_high_water(void);
// Producer calls at a run boundary after the previous writer finished.
void v6_window_reset_peak(void);
#ifdef __cplusplus
}
#endif
