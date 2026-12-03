#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif
// Full conversion frame, including a single register read or write response.
bool v6_frame_crc_ok(const uint8_t *wire, size_t length);

// Normal NULL response in gain-independent, signed 24 bit code units.
// On failure the caller's output is left untouched.
bool v6_decode_frame(const uint8_t *wire, size_t length, int32_t out[8]);
#ifdef __cplusplus
}
#endif
