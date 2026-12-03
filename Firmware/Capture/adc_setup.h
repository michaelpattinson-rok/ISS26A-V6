#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif
// Exchange exactly length bytes under one select, before enabling capture.
// Start from a hardware reset with CLKIN stable. On failure, reset before retry.
typedef bool (*v6_adc_transfer)(const uint8_t *tx, uint8_t *rx, size_t length);
bool v6_adc_setup(v6_adc_transfer transfer, unsigned word_bytes, unsigned samples_per_second);
#ifdef __cplusplus
}
#endif
