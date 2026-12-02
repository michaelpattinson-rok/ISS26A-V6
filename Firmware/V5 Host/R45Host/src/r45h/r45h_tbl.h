/* r45h_tbl.h -- host-side mirror of the fw_v4p2 table layout 3 (core/include/r45_tables.h r45_tbl_t, core/src/r45_tables.c r45_tbl_valid).
 * The struct and the range check are copied verbatim (renamed r45_ -> r45h_) so the host can refuse an image BEFORE sending a byte;
 * tests/test_host.c proves equality with the firmware's own r45_tbl_valid on random single-field mutations. If the firmware's table
 * layout/version changes, R45H_TBL_VERSION below must change and this file be regenerated (tools/regen_tbl_mirror.sh). */
#ifndef R45H_TBL_H
#define R45H_TBL_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define R45H_NHEAD 4u
#define R45H_NCHIP 2u
#define R45H_FRONT_PER_HEAD 3u
#define R45H_FLOOR_BINS 16u
#define R45H_TRG_TAPS 20u
#define R45H_MF_NPRE 12u
#define R45H_MF_NPOST 24u
#define R45H_MF_N (R45H_MF_NPRE + R45H_MF_NPOST)
#define R45H_MF_NT 20u
#define R45H_TBL_MAGIC 0x52343554u
#define R45H_TBL_VERSION 6u
#define R45H_TBL_BYTES 2116u

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint32_t magic;                       /* R45_TBL_MAGIC */
    uint32_t version;                     /* R45_TBL_VERSION */
    uint32_t seq;                         /* monotonic upload counter (flash slot arbitration) */
    uint32_t table_id;                    /* ground-assigned id, echoed in STATUS */
    uint32_t head_enable;                 /* bit h: head h runs */
    int32_t rear_thr_full_q2[R45H_NHEAD];  /* per head: e[n] - e[n-3] >= this -> rear trigger (0.25 keV counts); about 4.5 sigma of the hot rear noise */
    int32_t rear_thr_inc_q2[R45H_NHEAD];   /* per head: e[n] - e[n-1] >= this -> rear trigger */
    int32_t front_only_thr_q2;            /* front excess over floor(age) >= this -> front-only record */
    int32_t front_arm_q2;                 /* front frame-to-frame rise >= this postpones a reset and flags pile-up */
    uint32_t reset_period_us;             /* periodic hold reset interval per head */
    uint32_t reset_pulse_us;
    uint32_t settle_frames;               /* frames from the trigger frame to the front sample */
    uint32_t blank_frames;                /* frames after a reset in which front data is unusable */
    uint32_t ped_rate_millihz;            /* random pedestal reads per head, mHz */
    uint32_t cal_period_s;                /* 0 = CAL off */
    uint32_t cal_hold_ms;
    uint32_t rear_freeze_frames;          /* rear baseline frozen this long after a trigger (rear tail 2 ms) */
    uint32_t fo_confirm_frames;           /* v4.2: frames a front excess must persist before it is a front-only record (FIR mode: later than the latest rear trigger) */
    uint32_t defer_frames;                /* v4.2: periodic hold reset deferred this long after a front rise / FIR arming */
    uint32_t front_lag_frames;            /* v4.2: front sample = FIR onset estimate + this many frames (taken from the 16-frame front history) */
    uint32_t head_chip[R45H_NHEAD];        /* chip 0/1 */
    uint32_t head_front_ch[R45H_NHEAD * R45H_FRONT_PER_HEAD]; /* ADC channel 0..5 */
    uint32_t head_rear_ch[R45H_NHEAD];     /* ADC channel 6/7 */
    int32_t front_off[R45H_NHEAD * R45H_FRONT_PER_HEAD];      /* code offset (pedestal baseline) */
    uint32_t front_gain_q16[R45H_NHEAD * R45H_FRONT_PER_HEAD];/* q2 per LSB, Q16 */
    int32_t rear_off[R45H_NHEAD];
    uint32_t rear_gain_q16[R45H_NHEAD];
    int32_t rear_sign[R45H_NHEAD];         /* +1 positive-going rear pulse, -1 inverted */
    uint32_t floor_age_us[R45H_FLOOR_BINS];/* age axis of the running-max floor */
    int32_t floor_q2[R45H_FLOOR_BINS];     /* mean floor of the hold at that age (AFE lane MC, replaced by flight data) */
    uint32_t mf_enable;                   /* 1 = matched-filter rear amplitude (W317); 0 = raw peak sample as in fw_v4p0 */
    uint32_t mf_scale_q14[R45H_NHEAD];     /* per-head amplitude scale (gain trim), 16384 = 1.0 */
    uint32_t list_rate_per_s;             /* event-list admission rate, instrument total (token bucket) */
    uint32_t list_burst;
    uint32_t hist_epoch_ms;               /* histogram epoch length (0 = histograms off: the list takes everything it can) */
    uint32_t hist_hi_cells, hist_lo_cells;/* backlog thresholds that coarsen / refine the bins at the next epoch */
    uint32_t hist_max_shift;
    uint32_t ovl_floor_q2;                /* a previous pulse's tail above this at the window start marks the next filter job overlapped */
    uint32_t trig_mode;                   /* v4.2: 1 = rear trigger on the FIR-filtered stream (default); 0 = legacy raw-sample increments (v4.0/4.1) */
    uint32_t trg_arm_pct;                 /* v4.2: percent of the threshold at which the FIR output defers the periodic reset */
    uint32_t rise_defer_q2;               /* v4.2: a front rise this large between consecutive frames defers the periodic hold reset (q2 = 0.25 keV); front_arm_q2 stays the pile-up flag threshold */
    uint32_t trg_storm_per_s;             /* v4.2: noise-storm limiter: a head triggering more often than this per second raises its FIR threshold by 25 % per second (max x2) until it is quiet again (0 = off) */
    int32_t trg_thr_q4[R45H_NHEAD];        /* v4.2: per head, FIR trigger threshold in 1/16 filter code (peak-sample ADC codes): 4.5 sigma_r through the rear gain */
    uint32_t rear_pga[R45H_NHEAD];
    int16_t trg_w[R45H_TRG_TAPS];          /* v4.2: trigger FIR, Q14, 12 pre + 8 post taps, sum 0, positive-going convention (rear_sign applied after the sum) */
    int16_t trg_w_x2[R45H_TRG_TAPS];
    int16_t mf_w[R45H_MF_NT][R45H_MF_N];    /* matched-filter bank, Q14, positive-going convention; filter output is in peak-sample codes */
    uint32_t polymer_map;                 /* v4.7: coupon per head (1 OPEN, 2 PP, 3 HDPE, 4 SPECTRUM; byte h = head h); 0 = not assigned yet, else a permutation */
    uint32_t ilm_window[8];               /* v4.7 commissioning: expected load-current baseline per mode, centre | tol << 16 codes, 0 = unset */
    uint32_t xt_thr_q2;                   /* v4.8: CMP_5 fire level (q2, absolute hold level), 0 = cross-talk pattern off */
    uint32_t crc32;                       /* CRC-32/ISO-HDLC over all previous bytes */
} r45h_tbl_t;

#ifdef __cplusplus
static_assert(sizeof(r45h_tbl_t) == R45H_TBL_BYTES, "table layout 6 is 2116 bytes");
#else
_Static_assert(sizeof(r45h_tbl_t) == R45H_TBL_BYTES, "table layout 6 is 2116 bytes");
#endif

uint32_t r45h_crc32(uint32_t state, const uint8_t *data, size_t len);   /* running CRC-32/ISO-HDLC: start 0xFFFFFFFF, finish ^0xFFFFFFFF */
uint32_t r45h_tbl_crc(const r45h_tbl_t *t);
/* magic, version, CRC-32, every range check of the firmware (copy of r45_tbl_valid). */
bool r45h_tbl_valid(const r45h_tbl_t *t);

#ifdef __cplusplus
}
#endif

#endif /* R45H_TBL_H */
