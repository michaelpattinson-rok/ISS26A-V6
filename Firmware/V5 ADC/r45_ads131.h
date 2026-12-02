/* r45_ads131.h -- ADS131M08 (and M04) driver core: command words, frame build/parse, init sequence, register
 * verify. Hardware access goes through r45_ads_ops_t so the host tests drive a software model of the chip.
 * Facts used (SBAS890D): 16-bit words give the 16 MSBs of the 24-bit result; the frame is response + N channels +
 * CRC (CCITT, init 0xFFFF, over the 16-bit words MSB first); the output CRC is always present; a RESET command needs a
 * full frame; the ADC keeps a 2-deep FIFO per channel, so EVERY output period must be read in full (8.5.1.9.1). */
#ifndef R45_ADS131_H
#define R45_ADS131_H

#include "r45_cfg.h"

typedef struct {
    /* One full-duplex frame of nwords 16-bit words with CS low for the whole frame (one chip). tx may be NULL (zeros). */
    fw_status_t (*xfer)(void *ctx, uint8_t chip, const uint16_t *tx, uint16_t *rx, uint32_t nwords);
    void (*sync_reset)(void *ctx, bool level);   /* common SYNC/RESET_N (PIN_SYNC_RESET_N in hal_r45.h) */
    void (*delay_us)(void *ctx, uint32_t us);
    void *ctx;
    /* v4.17 (W388, W385 F1): a register sequence is SEVERAL frames (command, answer in the NEXT frame, FIFO flush) and the answer is returned to whoever clocks the next frame. While the acquisition reader runs
     * on the other core, the sequence therefore must keep the reader off the bus for ALL its frames, not frame by frame. seq_begin parks the reader (nests; FW_ERR_TIMEOUT = it did not stand down: send nothing),
     * seq_end lets it go when the outermost sequence ends. Both optional (NULL: nothing to hold, as in the host models and before the reader starts). Last members: positional initialisers stay valid. */
    fw_status_t (*seq_begin)(void *ctx);
    void (*seq_end)(void *ctx);
    /* v4.19 (W395): OPTIONAL. The SYNC/RESET resync pulse (R45_RESYNC_PULSE_US low, then high) done by the HAL. With the reader running the HAL only REQUESTS it here (inside the hold) and the reader pulses the pin itself the
     * moment it is released, so that it is back at its DRDY poll within one conversion period of the pulse (hal/r45_pause.h; a pulse from core 0 followed by the 60 us grace of v4.18 was undone by the next unread conversion).
     * NULL: r45_ads_resync() pulses sync_reset / delay_us itself (the host models). Last member: positional initialisers stay valid. */
    void (*resync)(void *ctx);
} r45_ads_ops_t;

typedef struct {
    uint16_t status;               /* response word of the frame (STATUS for NULL) */
    int16_t ch[R45_ADC_NCH];       /* 16-bit two's complement, 16 MSBs of the 24-bit result */
    bool crc_ok;
    bool has_err;                  /* STATUS.CRC_ERR | F_RESYNC | RESET after init | REG_MAP */
} r45_ads_frame_t;

/* CRC-16/CCITT-FALSE over the first R45_FRAME_WORDS-1 words (big-endian byte order), as the chip does. */
uint16_t r45_ads_frame_crc(const uint16_t *words, uint32_t nwords_without_crc);
/* Parse one received frame (10 words). expect_clean_status: treat RESET/F_RESYNC/REG_MAP/CRC_ERR as errors. */
void r45_ads_parse(const uint16_t rx[R45_FRAME_WORDS], bool expect_clean_status, r45_ads_frame_t *out);

/* Command words. */
uint16_t r45_ads_rreg_word(uint8_t addr, uint8_t nregs_minus1);
uint16_t r45_ads_wreg_word(uint8_t addr, uint8_t nregs_minus1);

/* Bring one chip from reset to running: RESET via SYNC/RESET_N low >= 2048 tCLKIN (the caller runs the clock first),
 * wait tREGACQ, clear STATUS.RESET (MODE write), write MODE/CLOCK/GAIN1/GAIN2, read every written register back and
 * compare (FW_ERR_VERIFY on a mismatch). Returns FW_OK and the REGMAP_CRC the chip reports in *regmap_crc. */
fw_status_t r45_ads_init_chip(const r45_ads_ops_t *ops, uint8_t chip, uint16_t *regmap_crc);
/* v4.4: the same with an explicit GAIN2 register value (per-channel rear PGA: PGAGAIN4 bits 2:0, 5 bits 6:4, 6 bits 10:8, 7 bits 14:12; ch4/5 stay at the front gain). */
fw_status_t r45_ads_init_chip_g(const r45_ads_ops_t *ops, uint8_t chip, uint16_t gain2, uint16_t *regmap_crc);
/* v4.20: the same with an explicit CLOCK register value (the clock-source check retries once with the alternate XTAL_DIS setting); _g uses R45_CLOCK_VALUE. */
fw_status_t r45_ads_init_chip_gc(const r45_ads_ops_t *ops, uint8_t chip, uint16_t gain2, uint16_t clock, uint16_t *regmap_crc);
/* Common reset pulse for both chips (the pin is shared). */
void r45_ads_reset_pulse(const r45_ads_ops_t *ops);
/* Hold / release the bus for a multi-frame sequence made of several of the calls below (nests; every call below also holds for its own frames). A failed begin must NOT be followed by an end. */
fw_status_t r45_ads_seq_begin(const r45_ads_ops_t *ops);
void r45_ads_seq_end(const r45_ads_ops_t *ops);
/* v4.17: read nregs (1..R45_ADS_RREG_MAX) CONSECUTIVE registers with ONE RREG command (nnn nnnn = nregs - 1) and the following NULL frame. nregs = 1: the register is the response word (as r45_ads_read_reg);
 * nregs > 1: the response frame starts with the acknowledgment 111a aaaa annn nnnn followed by the register data (SBAS950B 8.5.1.10.7.2, Table 8-11 note 1; no conversion data in that frame).
 * FW_ERR_VERIFY = the acknowledgment is not the one the command asks for (the answer was swallowed, the command not understood): nothing in out[] is a register value then. */
#define R45_ADS_RREG_MAX 8u
fw_status_t r45_ads_read_regs(const r45_ads_ops_t *ops, uint8_t chip, uint8_t addr, uint32_t nregs, uint16_t *out);
/* Read one register (two frames: command, then the response in the next frame). */
fw_status_t r45_ads_read_reg(const r45_ads_ops_t *ops, uint8_t chip, uint8_t addr, uint16_t *value);
fw_status_t r45_ads_write_reg(const r45_ads_ops_t *ops, uint8_t chip, uint8_t addr, uint16_t value);
/* v4.18 (v4.19: through ops->resync when the HAL provides it): SYNC/RESET low for R45_RESYNC_PULSE_US then high: both chips (one shared pin) restart their conversions on the same CLKIN edge and clear their FIFOs (SBAS950B 8.5.1.9.1); F_RESYNC is set in the
 * next STATUS word of each. Call only with the acquisition reader parked (inside r45_ads_seq_begin / end). */
void r45_ads_resync(const r45_ads_ops_t *ops);
/* After init and after any pause in reading: two quick data frames to empty the 2-deep FIFO (8.5.1.9.1). */
fw_status_t r45_ads_flush_fifo(const r45_ads_ops_t *ops, uint8_t chip);

#endif /* R45_ADS131_H */
