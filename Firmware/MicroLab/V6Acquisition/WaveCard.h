#pragma once
#include "storage.h"
#include "context.h"
#include <stdint.h>

// Producer on core 0. Each start follows completion of the preceding writer.
enum class WaveReservation { pending, reserved, absent, collision, parked };
void wave_prepare(uint32_t run); // Zero cancels a reservation and parks the card.
WaveReservation wave_reservation();
void wave_start(uint32_t run, uint64_t utc, uint32_t rate, const V6Context *config = nullptr);
void wave_context(const V6Context &record);
void wave_close(uint32_t events, uint64_t stop);
bool wave_done();
bool wave_conflict();
bool wave_loss(uint32_t &event, uint64_t &frame, uint8_t &why);
struct WaveStats {
    unsigned written, errors, stalls, longest_ms, stall_ms;
    bool footer;
    unsigned context_lost, context_errors;
};
WaveStats wave_stats();
