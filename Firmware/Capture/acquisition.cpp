#include "acquisition.h"
#include "window_queue.h"
#include <assert.h>
#include <string.h>
#include <stdlib.h>

void V6Acquisition::enqueue(char tag, const uint8_t *data, unsigned n) {
    assert(used < 560 && n <= sizeof(Row::body));
    Row &row = rows[(head + used) % 560];
    row.tag = tag;
    row.len = n;
    memcpy(row.body, data, n);
    if (++used > peak_queue)
        peak_queue = used;
}
void V6Acquisition::start(uint32_t run, uint64_t utc, uint32_t rate, const int32_t levels[8]) {
    assert(!used && !open && run && rate);
    run_id = run;
    rate_hz = rate;
    // Keep the normal pulse freeze and overload recovery in units of time.
    hold_period = rate / 1000;
    recovery_divisor = rate / 250;
    if (!recovery_divisor)
        recovery_divisor = 1;
    sequence = 1;
    events = refused = host_retries = 0;
    head = used = peak_queue = 0;
    memset(crossings, 0, sizeof crossings);
    memset(requested_by_cause, 0, sizeof requested_by_cause);
    memset(refused_by_cause, 0, sizeof refused_by_cause);
    memset(losses, 0, sizeof losses);
    skipped_events = skipped_gap_rows = 0;
    first_skipped = last_skipped = 0;
    next = 0;
    asserted = 0;
    open = true;
    rng = run;
    memcpy(threshold, levels, sizeof threshold);
    memset(candidates, 0, sizeof candidates);
    memset(hold_samples, 0, sizeof hold_samples);
    next_quiet = V6_PRE + (rng % (60 * rate));
    uint8_t data[16];
    v6_anchor(data, utc, rate);
    enqueue('S', data, sizeof data);
}
void V6Acquisition::gap(uint32_t event, uint64_t frame, uint8_t why) {
    if (event) {
        assert(why >= V6_MISSING && why <= V6_UNCONFIRMED);
        ++losses[why];
        if (congested()) {
            ++skipped_gap_rows;
            return;
        }
    }
    uint8_t data[13];
    v6_le(data, event, 4);
    v6_le(data + 4, frame, 8);
    data[12] = why;
    enqueue('G', data, sizeof data);
}
static unsigned window_cause(uint8_t flags, uint8_t channel) {
    if (flags & V6_MARK) return 0;
    if (flags & V6_TIMED) return 1;
    return channel & 0x55 ? 2 : 3;
}
void V6Acquisition::finish(uint64_t trigger) {
    Candidates &c = candidates[trigger % 32];
    unsigned remaining = c.crossings ? c.crossings : 1;
    for (unsigned i = 0; i < c.count; i++) {
        uint8_t channel = remaining & -remaining;
        remaining &= ~channel;
        uint32_t id = c.first + i;
        bool priority = (channel & 0x55) || (c.causes & (V6_TIMED | V6_MARK));
        uint8_t *record = v6_window_reserve_slots(priority ? 0 : 8);
        if (!record) {
            ++refused_by_cause[window_cause(c.causes, channel)];
            ++refused;
            gap(id, trigger - V6_PRE, V6_QUEUE);
            continue;
        }
        unsigned start = (trigger - V6_PRE) % 64;
        unsigned leading = (64 - start) * 24;
        memcpy(record + V6_HEADER, history[start], leading);
        memcpy(record + V6_HEADER + leading, history, V6_RAW - leading);
        unsigned bytes = v6_block(record, V6_RAW_KIND, run_id, id, trigger, V6_RAW);
        if (!v6_window_publish_trigger(bytes, {channel, c.crossings, c.causes})) {
            ++refused_by_cause[window_cause(c.causes, channel)];
            ++refused;
            gap(id, trigger - V6_PRE, V6_QUEUE);
        }
    }
    c.count = 0;
}
bool V6Acquisition::sample(uint64_t frame, const int32_t values[8], bool marker) {
    if (!open || frame != next || events > UINT32_MAX - 9 || sequence > UINT32_MAX - 1024)
        return false;
    uint8_t crossing = 0, level = 0, causes = 0;
    for (unsigned ch = 0; ch < 8; ch++) {
        int32_t v = values[ch];
        uint32_t u = (uint32_t)v;
        uint8_t *slot = history[frame % 64] + 3 * ch;
        slot[0] = u;
        slot[1] = u >> 8;
        slot[2] = u >> 16;
        if (!frame)
            baseline[ch] = v * 16;
        int32_t delta = v - baseline[ch] / 16;
        uint8_t bit = 1u << ch;
        const int32_t limit = threshold[ch];
        const int32_t error = 16 * v - baseline[ch];
        const bool was_high = asserted & bit;
        if (!limit || (was_high ? delta <= limit / 2 : delta < limit)) {
            baseline[ch] += error / 256;
            continue;
        }

        level |= bit;
        if (!was_high)
            hold_samples[ch] = hold_period;
        if (hold_samples[ch]) {
            --hold_samples[ch];
        } else {
            // Follow a persistently displaced signal so it cannot freeze the trigger.
            // A flat plateau rearms once. A new crossing still requires a positive edge.
            const int32_t step = error / (int32_t)recovery_divisor;
            baseline[ch] += step ? step : (error > 0) - (error < 0);
        }
    }
    crossing = level & ~asserted;
    asserted = level;
    if (crossing & 0x55)
        causes |= V6_UPPER;
    if (crossing & 0xaa)
        causes |= V6_LOWER;
    if (marker)
        causes |= V6_MARK;
    if (frame == next_quiet) {
        causes |= V6_TIMED;
        rng ^= rng << 13;
        rng ^= rng >> 17;
        rng ^= rng << 5;
        next_quiet += rate_hz * 30 + (rng % (rate_hz * 60)); // Independent of samples and triggers.
    }
    Candidates &current = candidates[frame % 32];
    assert(!current.count);
    if (causes) {
        current.first = events + 1;
        current.crossings = crossing;
        current.causes = causes;
        uint8_t channels =
            crossing ? crossing : 1; // One representative event for a quiet/marker-only window.
        for (unsigned ch = 0; ch < 8; ch++)
            if (channels & (1u << ch)) {
                uint8_t data[18];
                v6_le(data, ++events, 4);
                v6_le(data + 4, frame, 8);
                v6_le(data + 12, (uint32_t)values[ch], 4);
                data[16] = 1u << ch;
                data[17] = causes;
                ++requested_by_cause[window_cause(causes, 1u << ch)];
                if (crossing)
                    ++crossings[ch];
                if (congested()) {
                    if (!skipped_events) first_skipped = frame;
                    last_skipped = frame;
                    ++skipped_events;
                } else {
                    enqueue('E', data, sizeof data);
                }
                if (frame < V6_PRE)
                    gap(events, 0, V6_MISSING);
                else
                    current.count++;
            }
    }
    ++next;
    if (frame >= 63)
        finish(frame - 31);
    return true;
}
void V6Acquisition::temperature(uint64_t frame, const int16_t values[3]) {
    // During a prolonged provider outage retain the latest temperature triplet.
    if (used >= 550) {
        for (unsigned i = used; i > 0; --i) {
            Row &old = rows[(head+i-1)%560];
            if (old.tag == 'T') {
                v6_le(old.body, frame, 8);
                for (unsigned j=0; j<3; ++j) v6_le(old.body+8+2*j,(uint16_t)values[j],2);
                return;
            }
        }
    }
    uint8_t body[14];
    v6_le(body, frame, 8);
    for (unsigned i = 0; i < 3; i++)
        v6_le(body + 8 + 2 * i, (uint16_t)values[i], 2);
    enqueue('T', body, sizeof body);
}
void V6Acquisition::close(uint8_t reason) {
    if (!open)
        return;
    open = false;
    if (reason)
        gap(0, next, reason); // First conversion outside the verified prefix.
    for (auto &c : candidates) {
        for (unsigned i = 0; i < c.count; i++)
            gap(c.first + i, next, reason ? reason : (uint8_t)V6_MISSING);
        c.count = 0;
    }
}
void V6Acquisition::footer() {
    uint8_t data[12];
    v6_le(data, events, 4);
    v6_le(data + 4, next, 8);
    enqueue('Z', data, sizeof data);
}
bool V6Acquisition::service(Send send, bool flush_small_batch) {
    if (!used)
        return false;
    const char tag = rows[head].tag;
    unsigned count = 1;
    if (tag == 'E') {
        while (count < 3 && count < used && rows[(head + count) % 560].tag == 'E')
            count++;
        if (count == used && count < 3 && !flush_small_batch)
            return false;
    }
    uint8_t body[54];
    unsigned n = 0;
    for (unsigned i = 0; i < count; i++) {
        const Row &r = rows[(head + i) % 560];
        memcpy(body + n, r.body, r.len);
        n += r.len;
    }
    char coded[126];
    v6_provider_data(coded, tag, run_id, sequence, body, n);
    if (!send(tag, coded)) {
        ++host_retries;
        return false;
    }
    ++sequence;
    head = (head + count) % 560;
    used -= count;
    return true;
}
