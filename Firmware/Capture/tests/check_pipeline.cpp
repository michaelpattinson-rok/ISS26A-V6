// Exercise the production event producer and card writer with deterministic media faults.
#include "acquisition.h"
#include "storage.h"
#include "window_queue.h"
#include "frame.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <vector>
#include <algorithm>

static FILE *host;
static unsigned frame_now, last_accepted, host_refusals, host_during_stall, temps_during_stall;
static bool reject_once = true;
static bool provider(char tag, const char *data) {
    assert(strlen(data) + 2 < 128);
    if (reject_once || (frame_now >= 6400 && frame_now < 9600)) {
        reject_once = false;
        host_refusals++;
        return false;
    }
    fprintf(host, "%u,%u,%c,%s\n", 1700000000u + frame_now / 32, frame_now / 32, tag, data);
    last_accepted = frame_now;
    if (frame_now >= 32000 && frame_now < 192000) {
        if (tag == 'E')
            host_during_stall++;
        if (tag == 'T')
            temps_during_stall++;
    }
    return true;
}
class MemoryCard final : public V6Medium {
  public:
    std::vector<uint8_t> content;
    bool created = false, partial = true, ambiguous = true, present = true, damaged = false;
    Result open(uint32_t, uint32_t seg, bool create) override {
        assert(!seg);
        if (!present)
            return unavailable;
        if (create && created)
            return conflict;
        created = true;
        return ready;
    }
    uint64_t size() override { return content.size(); }
    bool read(uint32_t off, uint8_t *out, unsigned n) override {
        if (off + n > content.size())
            return false;
        memcpy(out, content.data() + off, n);
        return true;
    }
    bool write(uint32_t off, const uint8_t *in, unsigned n) override {
        assert(off <= content.size());
        bool cut = partial && off && n > 32;
        if (cut) {
            n /= 2;
            partial = false;
        }
        content.resize(std::max(content.size(), size_t(off + n)));
        memcpy(content.data() + off, in, n);
        if (cut && damaged)
            content[off + 5] ^= 1;
        return !cut;
    }
    bool sync() override {
        if (!partial && ambiguous) {
            ambiguous = false;
            return false;
        } // All bytes present, durability unknown.
        return true;
    }
    void disconnect() override {}
};
static int32_t code(unsigned f, unsigned ch, unsigned bits) {
    int32_t v = (int(ch) - 4) * 10009 + int((f * 17 + ch * 13) % 103) - 51;
    if (f == 8000 && (ch == 0 || ch == 3))
        v += 500000;
    return bits == 16 ? (v & ~255) : v;
}
static V6Acquisition capture;
static void gap(uint32_t id, uint64_t frame, uint8_t why) {
    capture.gap(id, frame, why);
}
static bool admit(char tag, const char *data) {
    fprintf(host, "1,0,%c,%s\n", tag, data);
    return true;
}
static void schedules_and_pressure(const char *path) {
    host = fopen(path, "wb");
    assert(host);
    int32_t values[8] = {}, levels[8] = {};
    capture.start(32, 1700000000123456ULL, 4000, levels);
    for (unsigned i = 0; i < 1200000; i++) {
        assert(capture.sample(i, values));
        if (i % 128 == 0) {
            while (capture.service(admit)) {
            }
            while (v6_window_retire()) {
            }
        }
    }
    capture.close(0);
    capture.footer();
    while (capture.service(admit)) {
    }
    for (auto &threshold : levels)
        threshold = 200;
    capture.start(33, 1700000400123456ULL, 4000, levels);
    for (unsigned i = 0; i < 2000; i++) {
        for (auto &v : values)
            v = i % 2 ? 10000 : 0;
        assert(capture.sample(i, values));
    }
    assert(capture.congested() && capture.skipped_events > 0);
    for (auto n : capture.crossings) assert(n == 1000);
    assert(!capture.sample(2001, values));
    capture.close(V6_MISSING);
    capture.footer();
    while (capture.service(admit)) {
    }
    fclose(host);
}
int main(int argc, char **argv) {
    if (argc == 2) {
        schedules_and_pressure(argv[1]);
        return 0;
    }
    assert(argc == 6);
    unsigned bits = atoi(argv[1]), stall_seconds = atoi(argv[2]), scenario = atoi(argv[3]);
    host = fopen(argv[4], "wb");
    assert(host);
    uint32_t id = 1700000000 + bits * 100 + scenario;
    int32_t levels[8];
    for (auto &v : levels)
        v = 131072;
    capture.start(id, 1700000000123456ULL, 32000, levels);
    V6Storage writer;
    MemoryCard media;
    media.present = scenario != 2;
    media.damaged = scenario == 3;
    writer.start(id, 1700000000123456ULL, 32000);
    bool crc_seen = false;
    for (frame_now = 0; frame_now < 32000u * (stall_seconds + 3); frame_now++) {
        int32_t values[8];
        for (unsigned ch = 0; ch < 8; ch++)
            values[ch] = code(frame_now, ch, bits);
        if (scenario == 1 && frame_now == 32000 * (stall_seconds + 3) - 4) {
            uint8_t bad[30] = {0};
            assert(!v6_decode_frame(bad, bits / 8 * 10, values));
            capture.close(V6_BAD_ADC);
            crc_seen = true;
            break;
        }
        // One tagged event every 100 ms plus a final tag inside the truncated tail.
        assert(capture.sample(frame_now, values,
                              frame_now % 3200 == 100 || frame_now == 32000 * (stall_seconds + 3) - 15));
        if (frame_now % 32000 == 64) {
            int16_t temps[3] = {2150, -125, 3075};
            capture.temperature(frame_now, temps);
        }
        if (frame_now % 160 == 0 || frame_now < 10)
            capture.service(provider, true);
        if ((frame_now < 32000 || frame_now >= 32000 * (1 + stall_seconds)) && frame_now % 160 == 0)
            writer.poll(media, gap);
    }
    if (!crc_seen)
        capture.close(0);
    writer.close(capture.count(), capture.next_frame());
    for (unsigned i = 0; i < 1000 && !writer.done(); i++)
        writer.poll(media, gap, (scenario == 2 || scenario == 3) && i > 2);
    assert(writer.done());
    capture.footer();
    while (capture.pending())
        assert(capture.service(provider));
    fclose(host);
    FILE *f = fopen(argv[5], "wb");
    assert(f);
    if (!media.content.empty())
        assert(fwrite(media.content.data(), 1, media.content.size(), f) == media.content.size());
    fclose(f);
    assert(host_refusals && capture.retries() == host_refusals && host_during_stall && temps_during_stall);
    assert(scenario == 2 || scenario == 3 ||
           (!media.partial && !media.ambiguous && writer.footer_saved() && writer.errors() >= 2));
    printf(
        "%u bits, %us stall, case %u: %u events, %u synced windows, FIFO %u, %u refused, %u row refusals\n",
        bits, stall_seconds, scenario, capture.count(), writer.writes(), v6_window_high_water(),
        capture.refused_windows(), host_refusals);
}
