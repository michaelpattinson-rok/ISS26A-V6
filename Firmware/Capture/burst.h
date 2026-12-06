#pragma once
#include "acquisition.h"
#include "context.h"

// A cut in the stream must leave the last complete snapshot decodable.
// Each fragment has its own V6IX identity, boundary, stage, length and CRC.
struct BurstSnapshot {
    V6Context parts[5];
    unsigned size = 0;
    void take(const V6Acquisition &a, const V6Context &config, unsigned stage);
};

// Finish a partially delivered snapshot. While blocked, retain just the latest successor.
class BurstSender {
  public:
    void offer(const BurstSnapshot &value) {
        if (part) latest = value;
        else active = value;
    }
    const V6Context *front() const { return active.size ? &active.parts[part] : nullptr; }
    void retire() {
        if (++part == active.size) {
            active = latest;
            latest.size = part = 0;
        }
    }
  private:
    BurstSnapshot active{}, latest{};
    unsigned part = 0;
};
