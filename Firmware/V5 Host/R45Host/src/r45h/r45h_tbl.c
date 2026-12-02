/* r45h_tbl.c -- see r45h_tbl.h. */
#include "r45h_tbl.h"

#include <string.h>

uint32_t r45h_tbl_crc(const r45h_tbl_t *t)
{
    return r45h_crc32(0xFFFFFFFFu, (const uint8_t *)t, sizeof(*t) - 4u) ^ 0xFFFFFFFFu;
}

bool r45h_tbl_valid(const r45h_tbl_t *t)
{
    if (t->magic != R45H_TBL_MAGIC || t->version != R45H_TBL_VERSION) {
        return false;
    }
    if (t->crc32 != r45h_tbl_crc(t)) {
        return false;
    }
    if ((t->head_enable & ~0xFu) != 0u) {
        return false;
    }
    if (t->xt_thr_q2 != 0u && (t->xt_thr_q2 < 8u || t->xt_thr_q2 > 4000u)) {
        return false;
    }
    for (uint32_t i = 0; i < 8u; i++) {                      /* copy of r45_ilm_window_valid */
        const uint32_t w = t->ilm_window[i];
        if (w != 0u && ((w & 0xFFFFu) < 10u || (w & 0xFFFFu) > 400u || (w >> 16) < 4u || (w >> 16) > 200u)) {
            return false;
        }
    }
    if (t->polymer_map != 0u) {                              /* copy of r45_polymer_map_valid */
        uint32_t seen = 0;
        for (uint32_t h = 0; h < R45H_NHEAD; h++) {
            const uint32_t c = (t->polymer_map >> (8u * h)) & 0xFFu;
            if (c < 1u || c > 4u || (seen & (1u << c)) != 0u) {
                return false;
            }
            seen |= 1u << c;
        }
    }
    if (t->settle_frames < 1u || t->settle_frames > 10u || t->blank_frames > 16u) {          /* v4.2: <= 10 so the 16-frame FIR output history always covers the onset search */
        return false;
    }
    if (t->reset_period_us < 200u || t->reset_period_us > 100000u || t->reset_pulse_us < 5u || t->reset_pulse_us > 100u) {
        return false;
    }
    if (t->trig_mode > 1u || t->trg_arm_pct < 10u || t->trg_arm_pct > 100u || t->fo_confirm_frames < 2u || t->fo_confirm_frames > 24u /* v4.19.3 R45_FO_CONFIRM_MAX (was 64) */ ||
        t->defer_frames > 200u || t->trg_storm_per_s > 100000u || t->rise_defer_q2 < 4u || t->front_lag_frames < 1u || t->front_lag_frames > 12u) {
        return false;
    }
    if (t->front_only_thr_q2 < 8 || t->front_arm_q2 < 8 || t->mf_enable > 1u || t->hist_max_shift > 3u || t->list_rate_per_s > 2000u ||
        t->list_burst > 4096u || t->hist_epoch_ms > 3600000u || (t->hist_epoch_ms != 0u && t->hist_epoch_ms < 100u)) {
        return false;
    }
    if (t->ped_rate_millihz > 100000u || t->cal_hold_ms > 2000u || t->rear_freeze_frames > 100000u) {
        return false;
    }
    for (uint32_t h = 0; h < R45H_NHEAD; h++) {
        if (t->head_chip[h] >= R45H_NCHIP || t->head_rear_ch[h] < 6u || t->head_rear_ch[h] > 7u) {
            return false;
        }
        if (t->rear_thr_full_q2[h] < 8 || t->rear_thr_inc_q2[h] < 8 || t->mf_scale_q14[h] == 0u || t->mf_scale_q14[h] > 65536u) {
            return false;
        }
        if (t->trg_thr_q4[h] < 16 || t->trg_thr_q4[h] > 16 * 32767) {
            return false;
        }
        if (t->rear_sign[h] != 1 && t->rear_sign[h] != -1) {
            return false;
        }
        if (t->rear_pga[h] != 2u && t->rear_pga[h] != 1u) {
            return false;
        }
        if (t->rear_gain_q16[h] == 0u) {
            return false;
        }
    }
    for (uint32_t i = 0; i < R45H_NHEAD * R45H_FRONT_PER_HEAD; i++) {
        if (t->head_front_ch[i] > 5u || t->front_gain_q16[i] == 0u) {
            return false;
        }
    }
    for (uint32_t i = 1; i < R45H_FLOOR_BINS; i++) {
        if (t->floor_age_us[i] <= t->floor_age_us[i - 1u]) {
            return false;
        }
    }
    return true;
}
