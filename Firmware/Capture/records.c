#include "records.h"
#include <string.h>
#include <assert.h>

void v6_le(uint8_t *p, uint64_t v, unsigned n) {
    while (n--) {
        *p++ = (uint8_t)v;
        v >>= 8;
    }
}
uint64_t v6_get(const uint8_t *p, unsigned n) {
    uint64_t v = 0;
    while (n)
        v = v * 256 + p[--n];
    return v;
}
static uint32_t update_crc(uint32_t crc, const uint8_t *p, unsigned n) {
    static const uint32_t nibble[16] = {
        0,          0x1db71064, 0x3b6e20c8, 0x26d930ac, 0x76dc4190, 0x6b6b51f4, 0x4db26158, 0x5005713c,
        0xedb88320, 0xf00f9344, 0xd6d6a3e8, 0xcb61b38c, 0x9b64c2b0, 0x86d3d2d4, 0xa00ae278, 0xbdbdf21c};
    while (n--) {
        crc ^= *p++;
        crc = (crc >> 4) ^ nibble[crc & 15];
        crc = (crc >> 4) ^ nibble[crc & 15];
    }
    return crc;
}
uint32_t v6_crc32(const uint8_t *p, size_t n) {
    return ~update_crc(~0u, p, n);
}
void v6_anchor(uint8_t b[16], uint64_t utc, uint32_t rate) {
    v6_le(b, utc, 8);
    v6_le(b + 8, rate, 4);
    v6_le(b + 12, V6_FRAMES, 2);
    b[14] = V6_PRE;
    b[15] = 255;
}
unsigned v6_block(uint8_t *o, unsigned kind, uint32_t run, uint32_t id, uint64_t frame, unsigned size) {
    assert(size <= V6_RAW);
    memcpy(o, "ISW6", 4);
    o[4] = (uint8_t)kind;
    v6_le(o + 5, run, 4);
    v6_le(o + 9, id, 4);
    v6_le(o + 13, frame, 8);
    v6_le(o + 21, size, 2);
    v6_le(o + 23, ~update_crc(update_crc(~0u, o, 23), o + V6_HEADER, size), 4);
    return V6_HEADER + size;
}
void v6_provider_data(char out[126], char tag, uint32_t run, uint32_t seq, const uint8_t *body,
                      unsigned n) {
    uint8_t packet[94];
    assert(n <= 81);
    packet[0] = (uint8_t)tag;
    v6_le(packet + 1, run, 4);
    v6_le(packet + 5, seq, 4);
    memcpy(packet + 9, body, n);
    v6_le(packet + 9 + n, v6_crc32(packet, 9 + n), 4);
    v6_base64(out, packet + 1, 12 + n);
}
void v6_base64(char out[126], const uint8_t *data, unsigned n) {
    static const char alphabet[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
    assert(n <= 93);
    unsigned bits = 0, pos = 0;
    uint32_t acc = 0;
    for (unsigned i = 0; i < n; i++) {
        acc = (acc << 8) | data[i];
        bits += 8;
        while (bits >= 6) {
            bits -= 6;
            out[pos++] = alphabet[(acc >> bits) & 63];
        }
    }
    if (bits)
        out[pos++] = alphabet[(acc << (6 - bits)) & 63];
    out[pos] = 0;
}

// Fixed Huffman DEFLATE with distance 1 runs in each shuffled significance plane.
// The original record is retained whenever compression does not reduce its length.
typedef struct {
    uint8_t *out;
    unsigned n, bits, acc;
} bitstream;
static void bits(bitstream *s, unsigned v, unsigned count) {
    s->acc |= v << s->bits;
    s->bits += count;
    while (s->bits >= 8) {
        if (s->n < V6_RAW)
            s->out[s->n] = (uint8_t)s->acc;
        s->n++;
        s->bits -= 8;
        s->acc >>= 8;
    }
}
static void symbol(bitstream *s, unsigned v) {
    unsigned code, n;
    if (v < 144) {
        code = 48 + v;
        n = 8;
    } else if (v < 256) {
        code = 400 + v - 144;
        n = 9;
    } else if (v < 280) {
        code = v - 256;
        n = 7;
    } else {
        code = 192 + v - 280;
        n = 8;
    }
    unsigned rev = 0;
    for (unsigned i = 0; i < n; i++) {
        rev = rev * 2 + (code & 1);
        code >>= 1;
    }
    bits(s, rev, n);
}
const uint8_t *v6_compress(const uint8_t *raw, unsigned *length) {
    static uint8_t packed[V6_HEADER + V6_RAW], planes[V6_RAW];
    static const unsigned short bases[] = {3,  4,  5,  6,  7,  8,  9,  10, 11,  13,  15,  17,  19,  23, 27,
                                           31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258};
    if (*length != V6_HEADER + V6_RAW || raw[4] != V6_RAW_KIND)
        return raw;
    unsigned a = 1, b = 0;
    for (unsigned i = 0; i < V6_RAW; i++) {
        planes[i] = raw[V6_HEADER + 3 * (i % 512) + i / 512];
        a += planes[i];
        b += a;
        a %= 65521;
        b %= 65521;
    }
    uint8_t *data = packed + V6_HEADER;
    data[0] = 0x78;
    data[1] = 0x01;
    bitstream stream = {data, 2, 0, 0};
    bits(&stream, 3, 3);
    for (unsigned i = 0; i < V6_RAW;) {
        unsigned n = 0;
        if (i && planes[i] == planes[i - 1]) {
            while (n < 258 && i + n < V6_RAW && planes[i + n] == planes[i - 1])
                n++;
        }
        if (n < 3) {
            symbol(&stream, planes[i++]);
            continue;
        }
        unsigned k = 0;
        while (k < 28 && bases[k + 1] <= n)
            k++;
        symbol(&stream, 257 + k);
        unsigned extra = k >= 8 && k < 28 ? (k - 4) / 4 : 0;
        bits(&stream, n - bases[k], extra);
        bits(&stream, 0, 5); // Distance 1.
        i += n;
    }
    symbol(&stream, 256);
    if (stream.bits)
        bits(&stream, 0, 8 - stream.bits);
    if (stream.n + 4 >= V6_RAW)
        return raw;
    data[stream.n++] = (uint8_t)(b >> 8);
    data[stream.n++] = (uint8_t)b;
    data[stream.n++] = (uint8_t)(a >> 8);
    data[stream.n++] = (uint8_t)a;
    *length = v6_block(packed, V6_COMPRESSED, (uint32_t)v6_get(raw + 5, 4), (uint32_t)v6_get(raw + 9, 4),
                       v6_get(raw + 13, 8), stream.n);
    return packed;
}
