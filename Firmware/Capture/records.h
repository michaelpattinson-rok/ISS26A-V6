#pragma once
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif

enum { V6_CHANNELS = 8, V6_PRE = 32, V6_FRAMES = 64, V6_RAW = 1536, V6_HEADER = 27 };
enum { V6_COMPRESSED = 1, V6_RAW_KIND = 2, V6_START = 3, V6_END = 4 };
enum { V6_UPPER = 16, V6_LOWER = 32, V6_TIMED = 64, V6_MARK = 128 };
enum { V6_MISSING = 1, V6_BAD_ADC = 2, V6_QUEUE = 3, V6_CAPACITY = 4, V6_UNCONFIRMED = 5 };
void v6_le(uint8_t *p, uint64_t value, unsigned bytes);
uint64_t v6_get(const uint8_t *p, unsigned bytes);
uint32_t v6_crc32(const uint8_t *p, size_t n);
void v6_anchor(uint8_t body[16], uint64_t utc_us, uint32_t rate);
// Payload is already at out + V6_HEADER.
unsigned v6_block(uint8_t *out, unsigned kind, uint32_t run, uint32_t id, uint64_t frame, unsigned size);
// A single writer transforms a raw frame into a compressed record or returns the original.
const uint8_t *v6_compress(const uint8_t *raw, unsigned *length);
// Provider supplies the timestamp columns. Return unpadded base64url for the data column.
void v6_base64(char out[126], const uint8_t *data, unsigned n);
void v6_provider_data(char out[126], char tag, uint32_t run, uint32_t seq, const uint8_t *body, unsigned n);
#ifdef __cplusplus
}
#endif
