#include "frame.h"

static uint16_t crc16(const uint8_t *bytes, size_t count) {
    uint16_t value = 0xffff;
    while (count--) {
        uint16_t x=(value>>8)^*bytes++;
        x^=x>>4;
        value=(uint16_t)((value<<8)^(x<<12)^(x<<5)^x);
    }
    return value;
}

bool v6_frame_crc_ok(const uint8_t *wire, size_t length) {
    if (!wire || (length != 20 && length != 30)) return false;
    unsigned w = (unsigned)length / 10;
    const uint8_t *check = wire + 9*w;
    uint16_t expected = (uint16_t)(check[0] << 8) | check[1];
    return (w == 2 || (wire[2] == 0 && check[2] == 0)) && crc16(wire, 9*w) == expected;
}

bool v6_decode_frame(const uint8_t *wire, size_t length, int32_t out[8]) {
    if (!out || !v6_frame_crc_ok(wire,length)) return false;
    unsigned w = (unsigned)length / 10;
    // CCITT, no fault flags, selected word length, all eight channels ready.
    if (wire[0] != w-2 || wire[1] != 0xff) return false;
    for (unsigned ch = 0; ch < 8; ++ch) {
        const uint8_t *sample = wire + (ch+1)*w;
        int32_t value = (sample[0] << 16) | (sample[1] << 8);
        if (w == 3) value |= sample[2];
        out[ch] = value & 0x800000 ? value - 0x1000000 : value;
    }
    return true;
}
