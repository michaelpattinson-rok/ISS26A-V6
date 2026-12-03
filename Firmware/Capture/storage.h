#pragma once
#include "records.h"
#include "window_queue.h"

class V6Medium {
  public:
    enum Result { ready, unavailable, conflict };
    virtual Result open(uint32_t run, uint32_t segment, bool create) = 0;
    virtual uint64_t size() = 0;
    virtual bool read(uint32_t offset, uint8_t *to, unsigned n) = 0;
    virtual bool write(uint32_t offset, const uint8_t *from, unsigned n) = 0;
    virtual bool sync() = 0;
    virtual void finish_context() {}
    virtual void saved_window(const uint8_t *, v6_trigger) {}
    virtual void disconnect() = 0;
};

// Single SPI1 consumer. Keep the FIFO front and its file offset until sync succeeds.
class V6Storage {
  public:
    using Lost = void (*)(uint32_t event, uint64_t frame, uint8_t reason);
    void start(uint32_t run, uint64_t utc, uint32_t rate, bool reserved_segment = false);
    void close(uint32_t events, uint64_t stop);
    void poll(V6Medium &medium, Lost lost, bool abandon = false);
    bool done() const { return stage == Done; }
    bool failed() const { return transient || collision; }
    bool has_conflict() const { return collision; }
    void reservation_conflict() {
        collision = true;
        ++failures;
    }
    uint32_t writes() const { return written; }
    uint32_t errors() const { return failures; }
    bool footer_saved() const { return footer_ok; }

  private:
    enum Stage { Start, Waves, Footer, Done } stage = Done;
    uint8_t control[V6_HEADER + 16];
    uint32_t run_id = 0, segment = 0, offset = 0, written = 0, failures = 0, end_count = 0;
    uint64_t stop_frame = 0;
    bool closing = false, opened = false, created = false, uncertain = false, transient = false,
         collision = false, footer_ok = false;
};
