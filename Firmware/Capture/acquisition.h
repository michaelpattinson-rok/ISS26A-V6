#pragma once
#include "records.h"
#include <stdint.h>
#include <stddef.h>

// All methods run on the acquisition core. The card FIFO is the only cross-core producer.
class V6Acquisition {
  public:
    typedef bool (*Send)(char topic, const char *data);
    void start(uint32_t run, uint64_t utc, uint32_t rate, const int32_t thresholds[8]);
    bool sample(uint64_t frame, const int32_t values[8], bool marker = false);
    void temperature(uint64_t frame, const int16_t values[3]);
    void gap(uint32_t event, uint64_t frame, uint8_t reason);
    void close(uint8_t reason);
    void footer();
    bool service(Send send, bool flush_small_batch = true);
    uint64_t crossings[8]{};
    uint32_t losses[6]{}, skipped_events = 0, skipped_gap_rows = 0;
    // Exclusive buckets: marked, timed, upper, lower. A multichannel crossing requests one ID per channel.
    uint32_t requested_by_cause[4]{}, refused_by_cause[4]{};
    uint64_t first_skipped = 0, last_skipped = 0;
    unsigned pending() const { return used; }
    bool congested() const { return used > 220; }
    uint32_t count() const { return events; }
    uint64_t next_frame() const { return next; }
    uint32_t refused_windows() const { return refused; }
    uint32_t retries() const { return host_retries; }
    unsigned host_peak() const { return peak_queue; }
    uint8_t trigger_levels() const { return asserted; }

  private:
    struct Row {
        char tag;
        uint8_t len;
        uint8_t body[18];
    };
    // Reserve room to identify every one of the preceding 31 x 8 pending events
    // plus the writer's 51 older slots, shutdown, diagnostics and a temperature.
    Row rows[560];
    struct Candidates {
        uint32_t first;
        uint8_t count, crossings, causes;
    };
    Candidates candidates[32];
    uint8_t history[64][24];
    int32_t threshold[8], baseline[8];
    uint32_t hold_samples[8], hold_period, recovery_divisor;
    uint32_t run_id, rate_hz, sequence, events = 0, refused = 0, host_retries = 0, rng;
    uint64_t next = 0, next_quiet;
    unsigned head, used = 0, peak_queue = 0;
    uint8_t asserted;
    bool open = false;
    void enqueue(char tag, const uint8_t *data, unsigned size);
    void finish(uint64_t trigger);
};
