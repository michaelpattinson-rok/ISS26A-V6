#include "storage.h"
#include "window_queue.h"
#include <string.h>
#include <limits.h>

void V6Storage::start(uint32_t run, uint64_t utc, uint32_t rate, bool reserved_segment) {
    *this = V6Storage();
    run_id = run;
    stage = Start;
    opened = created = reserved_segment;
    v6_anchor(control + V6_HEADER, utc, rate);
    v6_block(control, V6_START, run, 0, 0, 16);
}
void V6Storage::close(uint32_t events, uint64_t stop) {
    closing = true;
    end_count = events;
    stop_frame = stop;
}
void V6Storage::poll(V6Medium &m, Lost lost, bool abandon) {
    if (done())
        return;
    unsigned length = 0;
    const uint8_t *record = control;
    if (abandon && closing) {
        // A failed sync may still have left a valid record. Preserve that distinction.
        if ((record = v6_window_front(&length))) {
            lost((uint32_t)v6_get(record + 9, 4), v6_get(record + 13, 8) - V6_PRE,
                 uncertain && stage == Waves ? V6_UNCONFIRMED : V6_CAPACITY);
            v6_window_retire();
            uncertain = false;
            return;
        }
        m.disconnect();
        stage = Done;
        return;
    }
    if (collision)
        return;
    if (stage == Start)
        length = V6_HEADER + 16;
    else if (stage == Waves) {
        record = v6_window_front(&length);
        if (!record) {
            if (!closing)
                return;
            stage = Footer;
            v6_block(control, V6_END, run_id, end_count, stop_frame, 0);
            record = control;
            length = V6_HEADER;
        } else
            record = v6_compress(record, &length);
    } else
        length = V6_HEADER;
    if (offset > 32u * 1024 * 1024 - length) {
        m.disconnect();
        segment++;
        offset = 0;
        opened = created = false;
    }
    if (!opened) {
        auto result = m.open(run_id, segment, !created);
        if (result != V6Medium::ready) {
            ++failures;
            transient = true;
            collision = result == V6Medium::conflict;
            m.disconnect();
            return;
        }
        opened = created = true;
    }
    bool success = false;
    if (uncertain) {
        // Our prior exclusive file may contain zero bytes, an exact prefix, or the full block.
        // Refuse an unexpected suffix or stale medium rather than altering someone else's data.
        uint64_t end = m.size();
        if (end != UINT64_MAX && (end < offset || end > offset + length))
            collision = true;
        else if (end != UINT64_MAX) {
            unsigned have = (unsigned)(end - offset);
            uint8_t buf[128];
            bool matched = true;
            for (unsigned i = 0; i < have && matched; i += sizeof buf) {
                unsigned n = have - i < sizeof buf ? have - i : sizeof buf;
                if (!m.read(offset + i, buf, n))
                    matched = false;
                else if (memcmp(buf, record + i, n)) {
                    collision = true;
                    matched = false;
                }
            }
            if (matched)
                success =
                    (have == length || m.write(offset + have, record + have, length - have)) && m.sync();
        }
    } else {
        uncertain = true;
        success = m.write(offset, record, length) && m.sync();
    }
    if (!success) {
        ++failures;
        transient = true;
        opened = false;
        m.disconnect();
        return;
    }
    offset += length;
    uncertain = transient = false;
    if (stage == Start)
        stage = Waves;
    else if (stage == Waves) {
        m.saved_window(v6_window_front(&length), v6_window_front_trigger());
        v6_window_retire();
        ++written;
    } else {
        m.finish_context();
        footer_ok = true;
        stage = Done;
        m.disconnect();
    }
}
