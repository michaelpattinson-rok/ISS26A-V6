#include "adc_setup.h"
#include "frame.h"
#include <string.h>

static bool command(v6_adc_transfer transfer, unsigned old_width, unsigned new_width,
                    uint16_t cmd, uint16_t value, uint16_t *response) {
    uint8_t tx[30] = {0}, rx[30];
    tx[0] = cmd >> 8;
    tx[1] = (uint8_t)cmd;
    tx[old_width] = value >> 8;
    tx[old_width + 1] = (uint8_t)value;
    if (!transfer(tx, rx, 10*old_width) || !v6_frame_crc_ok(rx, 10*old_width)) return false;
    memset(tx, 0, sizeof tx);
    if (!transfer(tx, rx, 10*new_width) || !v6_frame_crc_ok(rx, 10*new_width)) return false;
    *response = (uint16_t)(rx[0] << 8) | rx[1];
    return true;
}

static bool read_equals(v6_adc_transfer transfer, unsigned width, unsigned reg, uint16_t value) {
    uint16_t readback;
    return command(transfer,width,width,0xa000 | (reg << 7),0,&readback) && readback == value;
}

bool v6_adc_setup(v6_adc_transfer transfer, unsigned w, unsigned rate) {
    if (!transfer || (w != 2 && w != 3)) return false;
    uint16_t clock;
    switch (rate) {
        case 4000: clock = 0xff8e; break;
        case 16000: clock = 0xff86; break;
        case 32000: clock = 0xff82; break;
        default: return false;
    }
    uint16_t response;
    uint16_t mode = w == 2 ? 0x0010 : 0x0110;
    if (!command(transfer,3,3,0xa000,0,&response) || (response >> 8) != 0x28 ||
        !command(transfer,3,w,0x6100,mode,&response) || response != 0x4100 ||
        !command(transfer,w,w,0x6180,clock,&response) || response != 0x4180 ||
        !read_equals(transfer,w,2,mode) || !read_equals(transfer,w,3,clock) ||
        !read_equals(transfer,w,4,0) || !read_equals(transfer,w,5,0) ||
        !read_equals(transfer,w,6,0x0600)) return false;
    for (unsigned ch = 0; ch < 8; ++ch)
        if (!read_equals(transfer,w,9+5*ch,0)) return false;
    return true;
}
