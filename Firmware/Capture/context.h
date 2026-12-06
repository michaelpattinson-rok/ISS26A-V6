#pragma once
#include "records.h"

// Serialized explicitly. Each record identifies its boot, run within that boot,
// legacy alias and configuration. The same C/A bytes fit one provider CSV row.
struct V6Context {
    uint8_t data[90]{};
    unsigned size = 0;
    void config(const uint8_t boot[16], uint32_t epoch, uint32_t alias, unsigned bits, uint8_t mode,
                uint32_t hz, uint32_t spi, uint64_t first, const int32_t levels[8]);
    void clock(const V6Context &cfg, uint64_t frame, uint64_t processed, uint64_t monotonic_us,
               uint64_t utc_us, uint32_t read_uncertainty_us, uint32_t events);
    void window(const V6Context &cfg, uint32_t id, uint64_t frame, uint8_t channel, uint8_t crossings,
                uint8_t flags, uint32_t raw_block_crc);
    bool capture_closed_fragment() const {
        return size >= 50 && data[5] >= '0' && data[5] <= '4' && data[43] == 1;
    }
    friend struct BurstSnapshot;
    void encode(char out[126]) const;
  private:
    void begin(const V6Context &cfg, char type, unsigned body);
    void seal();
};
