/* r45_ads131.c -- see r45_ads131.h. */
#include "r45_ads131.h"

#include "fw_crc.h"

#include <string.h>

uint16_t r45_ads_frame_crc(const uint16_t *words, uint32_t n)
{
    uint16_t crc = 0xFFFFu;
    for (uint32_t i = 0; i < n; i++) {
        uint8_t b[2] = {(uint8_t)(words[i] >> 8), (uint8_t)(words[i] & 0xFFu)};
        crc = fw_crc16_update(crc, b, 2);
    }
    return crc;
}

void r45_ads_parse(const uint16_t rx[R45_FRAME_WORDS], bool expect_clean_status, r45_ads_frame_t *out)
{
    out->status = rx[0];
    for (uint32_t c = 0; c < R45_ADC_NCH; c++) {
        out->ch[c] = (int16_t)rx[1u + c];
    }
    out->crc_ok = (r45_ads_frame_crc(rx, R45_FRAME_WORDS - 1u) == rx[R45_FRAME_WORDS - 1u]);
    out->has_err = false;
    if (expect_clean_status) {
        const uint16_t bad = (uint16_t)(R45_STATUS_CRC_ERR | R45_STATUS_F_RESYNC | R45_STATUS_REG_MAP | R45_STATUS_RESET);
        out->has_err = ((rx[0] & bad) != 0u);
    }
}

uint16_t r45_ads_rreg_word(uint8_t addr, uint8_t n) { return (uint16_t)(0xA000u | ((uint16_t)addr << 7) | (n & 0x7Fu)); }
uint16_t r45_ads_wreg_word(uint8_t addr, uint8_t n) { return (uint16_t)(0x6000u | ((uint16_t)addr << 7) | (n & 0x7Fu)); }

static fw_status_t frame(const r45_ads_ops_t *o, uint8_t chip, const uint16_t *tx, uint16_t *rx)
{
    return o->xfer(o->ctx, chip, tx, rx, R45_FRAME_WORDS);
}

fw_status_t r45_ads_seq_begin(const r45_ads_ops_t *o)
{
    return o->seq_begin != NULL ? o->seq_begin(o->ctx) : FW_OK;
}
void r45_ads_seq_end(const r45_ads_ops_t *o)
{
    if (o->seq_end != NULL) {
        o->seq_end(o->ctx);
    }
}

void r45_ads_reset_pulse(const r45_ads_ops_t *o)
{
    o->sync_reset(o->ctx, false);
    o->delay_us(o->ctx, 300u);   /* >= 2048 tCLKIN = 250 us, with the clock running */
    o->sync_reset(o->ctx, true);
    o->delay_us(o->ctx, 1000u);  /* tREGACQ 5 us, DRDY / first data within 0.5 ms (fast startup) */
}

void r45_ads_resync(const r45_ads_ops_t *o)
{
    if (o->resync != NULL) {     /* v4.19: the HAL owns the pulse (the reader pulses the pin itself after it is released) */
        o->resync(o->ctx);
        return;
    }
    o->sync_reset(o->ctx, false);
    o->delay_us(o->ctx, R45_RESYNC_PULSE_US);
    o->sync_reset(o->ctx, true);
}

fw_status_t r45_ads_write_reg(const r45_ads_ops_t *o, uint8_t chip, uint8_t addr, uint16_t value)
{
    uint16_t tx[R45_FRAME_WORDS], rx[R45_FRAME_WORDS];
    fw_status_t s = r45_ads_seq_begin(o);               /* v4.17: both frames with the reader off the bus */
    if (s != FW_OK) {
        return s;
    }
    memset(tx, 0, sizeof tx);
    tx[0] = r45_ads_wreg_word(addr, 0);
    tx[1] = value;
    s = frame(o, chip, tx, rx);
    if (s == FW_OK) {
        memset(tx, 0, sizeof tx);   /* NULL frame carries the acknowledgement 010a aaaa ammm mmmm */
        s = frame(o, chip, tx, rx);
        if (s == FW_OK) {
            const uint16_t ack = (uint16_t)(0x4000u | ((uint16_t)addr << 7));
            s = ((rx[0] & 0xFF80u) == ack) ? FW_OK : FW_ERR_VERIFY;
        }
    }
    r45_ads_seq_end(o);
    return s;
}

fw_status_t r45_ads_read_regs(const r45_ads_ops_t *o, uint8_t chip, uint8_t addr, uint32_t nregs, uint16_t *out)
{
    uint16_t tx[R45_FRAME_WORDS], rx[R45_FRAME_WORDS];
    if (nregs < 1u || nregs > R45_ADS_RREG_MAX || (uint32_t)addr + nregs > 0x40u) {
        return FW_ERR_ARG;
    }
    fw_status_t s = r45_ads_seq_begin(o);               /* v4.17: the command frame and the answer frame with the reader off the bus */
    if (s != FW_OK) {
        return s;
    }
    memset(tx, 0, sizeof tx);
    tx[0] = r45_ads_rreg_word(addr, (uint8_t)(nregs - 1u));
    s = frame(o, chip, tx, rx);
    if (s == FW_OK) {
        memset(tx, 0, sizeof tx);
        memset(rx, 0, sizeof rx);
        s = frame(o, chip, tx, rx);
        if (s == FW_OK) {
            if (nregs == 1u) {
                out[0] = rx[0];
            } else if (rx[0] == (uint16_t)(0xE000u | ((uint16_t)addr << 7) | (nregs - 1u))) {
                for (uint32_t k = 0; k < nregs; k++) {
                    out[k] = rx[1u + k];
                }
            } else {
                s = FW_ERR_VERIFY;
            }
        }
    }
    r45_ads_seq_end(o);
    return s;
}

fw_status_t r45_ads_read_reg(const r45_ads_ops_t *o, uint8_t chip, uint8_t addr, uint16_t *value)
{
    return r45_ads_read_regs(o, chip, addr, 1u, value);
}

fw_status_t r45_ads_flush_fifo(const r45_ads_ops_t *o, uint8_t chip)
{
    uint16_t tx[R45_FRAME_WORDS], rx[R45_FRAME_WORDS];
    fw_status_t s = r45_ads_seq_begin(o);
    if (s != FW_OK) {
        return s;
    }
    memset(tx, 0, sizeof tx);
    for (int i = 0; i < 2 && s == FW_OK; i++) {
        s = frame(o, chip, tx, rx);
    }
    r45_ads_seq_end(o);
    return s;
}

fw_status_t r45_ads_init_chip(const r45_ads_ops_t *o, uint8_t chip, uint16_t *regmap_crc)
{
    return r45_ads_init_chip_g(o, chip, (uint16_t)R45_GAIN2_VALUE, regmap_crc);
}

static fw_status_t init_chip_seq(const r45_ads_ops_t *o, uint8_t chip, uint16_t gain2, uint16_t clock, uint16_t *regmap_crc)
{
    struct { uint8_t addr; uint16_t val; } w[] = {
        {R45_REG_MODE, (uint16_t)R45_MODE_VALUE},
        {R45_REG_CLOCK, clock},
        {R45_REG_GAIN1, (uint16_t)R45_GAIN1_VALUE},
        {R45_REG_GAIN2, gain2},
    };
    for (unsigned i = 0; i < sizeof w / sizeof w[0]; i++) {
        fw_status_t s = r45_ads_write_reg(o, chip, w[i].addr, w[i].val);
        if (s != FW_OK) {
            return s;
        }
    }
    for (unsigned i = 0; i < sizeof w / sizeof w[0]; i++) {
        uint16_t v = 0;
        fw_status_t s = r45_ads_read_reg(o, chip, w[i].addr, &v);
        if (s != FW_OK) {
            return s;
        }
        if (v != w[i].val) {
            return FW_ERR_VERIFY;
        }
    }
    if (R45_ADC_A_PHASE_TMOD != 0 && chip == 0u) {                  /* v4.21 option: chip A (half A, J7001) only; MUX and DCBLK_DIS keep their reset value 0 (full known register value) */
        const uint16_t cfg = (uint16_t)(((uint16_t)R45_ADC_A_PHASE_TMOD & 0x3FFu) << 6);
        for (uint8_t n = 0; n < R45_ADC_NCH; n++) {
            const uint8_t addr = (uint8_t)(R45_REG_CH0_CFG + 5u * n);
            fw_status_t sw = r45_ads_write_reg(o, chip, addr, cfg);
            if (sw != FW_OK) {
                return sw;
            }
        }
        for (uint8_t n = 0; n < R45_ADC_NCH; n++) {
            uint16_t v = 0;
            fw_status_t sr = r45_ads_read_reg(o, chip, (uint8_t)(R45_REG_CH0_CFG + 5u * n), &v);
            if (sr != FW_OK) {
                return sr;
            }
            if (v != cfg) {
                return FW_ERR_VERIFY;
            }
        }
    }
    uint16_t crc = 0;                                               /* the map CRC (addresses 02h..30h, SBAS950B 8.3.13) is read AFTER the phase writes, so it covers them */
    fw_status_t s = r45_ads_read_reg(o, chip, R45_REG_REGMAP_CRC, &crc);
    if (s != FW_OK) {
        return s;
    }
    if (regmap_crc != NULL) {
        *regmap_crc = crc;
    }
    return r45_ads_flush_fifo(o, chip);
}

/* v4.17: the whole initialisation (4 writes, 4 read-backs, the REGMAP_CRC read, the flush: ~20 frames) is ONE sequence: the reader is off the bus from the first command to the last flush frame */
fw_status_t r45_ads_init_chip_g(const r45_ads_ops_t *o, uint8_t chip, uint16_t gain2, uint16_t *regmap_crc)
{
    return r45_ads_init_chip_gc(o, chip, gain2, (uint16_t)R45_CLOCK_VALUE, regmap_crc);
}

fw_status_t r45_ads_init_chip_gc(const r45_ads_ops_t *o, uint8_t chip, uint16_t gain2, uint16_t clock, uint16_t *regmap_crc)
{
    fw_status_t s = r45_ads_seq_begin(o);
    if (s != FW_OK) {
        return s;
    }
    s = init_chip_seq(o, chip, gain2, clock, regmap_crc);
    r45_ads_seq_end(o);
    return s;
}
