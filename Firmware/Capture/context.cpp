#include "context.h"
#include <string.h>

static constexpr unsigned Header = 35;
void V6Context::begin(const V6Context &cfg, char type, unsigned body) {
    memcpy(data, cfg.data, Header);
    data[5] = type;
    data[6] = body;
    size = Header + body + 4;
}
void V6Context::seal() { v6_le(data + size - 4, v6_crc32(data, size - 4), 4); }
void V6Context::config(const uint8_t boot[16], uint32_t epoch, uint32_t alias, unsigned bits, uint8_t mode,
                       uint32_t hz, uint32_t spi, uint64_t first, const int32_t levels[8]) {
    memcpy(data, "V6IX", 4);
    data[4] = 1;
    data[5] = 'C';
    data[6] = 50;
    memcpy(data + 7, boot, 16);
    v6_le(data + 23, epoch, 4);
    v6_le(data + 27, alias, 4);
    uint8_t *p = data + Header;
    p[0] = bits;
    p[1] = mode;
    v6_le(p + 2, hz, 4);
    v6_le(p + 6, spi, 4);
    v6_le(p + 10, first, 8);
    for (unsigned i = 0; i < 8; ++i)
        v6_le(p + 18 + i * 4, levels[i], 4);
    v6_le(data + 31, v6_crc32(p, 50), 4);
    size = Header + 50 + 4;
    seal();
}
void V6Context::clock(const V6Context &cfg, uint64_t frame, uint64_t processed, uint64_t mono,
                      uint64_t utc, uint32_t uncertainty, uint32_t events) {
    begin(cfg, 'A', 40);
    uint8_t *p = data + Header;
    v6_le(p, frame, 8);
    v6_le(p + 8, processed, 8);
    v6_le(p + 16, mono, 8);
    v6_le(p + 24, utc, 8);
    v6_le(p + 32, uncertainty, 4);
    v6_le(p + 36, events, 4);
    seal();
}
void V6Context::window(const V6Context &cfg, uint32_t id, uint64_t frame, uint8_t channel,
                       uint8_t crossings, uint8_t flags, uint32_t crc) {
    begin(cfg, 'W', 19);
    uint8_t *p = data + Header;
    v6_le(p, id, 4);
    v6_le(p + 4, frame, 8);
    p[12] = channel;
    p[13] = crossings;
    p[14] = flags;
    v6_le(p + 15, crc, 4);
    seal();
}
void V6Context::encode(char out[126]) const { v6_base64(out, data, size); }
