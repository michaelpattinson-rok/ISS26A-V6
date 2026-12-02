/* r45h.c -- see r45h.h. Portable C11, no malloc, no blocking. */
#include "r45h.h"

#include <stdarg.h>
#include <stdio.h>
#include <string.h>

/* ================================================================================================ CRC, base64url, byte helpers */
static uint16_t g_t16[256];
static uint32_t g_t32[256];
static bool g_tab;

static void tabs(void)
{
    for (uint32_t i = 0; i < 256u; i++) {
        uint16_t c = (uint16_t)(i << 8);
        uint32_t d = i;
        for (int b = 0; b < 8; b++) {
            c = (c & 0x8000u) ? (uint16_t)((c << 1) ^ 0x1021u) : (uint16_t)(c << 1);
            d = (d & 1u) ? ((d >> 1) ^ 0xEDB88320u) : (d >> 1);
        }
        g_t16[i] = c;
        g_t32[i] = d;
    }
    g_tab = true;
}

uint32_t r45h_crc16(const uint8_t *d, size_t n)
{
    if (!g_tab) {
        tabs();
    }
    uint16_t c = 0xFFFFu;
    for (size_t i = 0; i < n; i++) {
        c = (uint16_t)((c << 8) ^ g_t16[((c >> 8) ^ d[i]) & 0xFFu]);
    }
    return c;
}

uint32_t r45h_crc32(uint32_t state, const uint8_t *d, size_t n)
{
    if (!g_tab) {
        tabs();
    }
    for (size_t i = 0; i < n; i++) {
        state = (state >> 8) ^ g_t32[(state ^ d[i]) & 0xFFu];
    }
    return state;
}

uint32_t r45h_crc32_once(const uint8_t *d, size_t n) { return r45h_crc32(0xFFFFFFFFu, d, n) ^ 0xFFFFFFFFu; }

uint32_t r45h_b64url(const uint8_t *in, size_t n, char *out)
{
    static const char a[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
    uint32_t o = 0;
    size_t i = 0;
    for (; i + 3u <= n; i += 3u) {
        const uint32_t v = ((uint32_t)in[i] << 16) | ((uint32_t)in[i + 1u] << 8) | in[i + 2u];
        out[o++] = a[(v >> 18) & 63u];
        out[o++] = a[(v >> 12) & 63u];
        out[o++] = a[(v >> 6) & 63u];
        out[o++] = a[v & 63u];
    }
    if (n - i == 1u) {
        const uint32_t v = (uint32_t)in[i] << 16;
        out[o++] = a[(v >> 18) & 63u];
        out[o++] = a[(v >> 12) & 63u];
    } else if (n - i == 2u) {
        const uint32_t v = ((uint32_t)in[i] << 16) | ((uint32_t)in[i + 1u] << 8);
        out[o++] = a[(v >> 18) & 63u];
        out[o++] = a[(v >> 12) & 63u];
        out[o++] = a[(v >> 6) & 63u];
    }
    out[o] = 0;
    return o;
}

static void put16(uint8_t *p, uint32_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); }
static void put32(uint8_t *p, uint32_t v) { put16(p, v & 0xFFFFu); put16(p + 2, v >> 16); }
static void put64(uint8_t *p, uint64_t v) { put32(p, (uint32_t)v); put32(p + 4, (uint32_t)(v >> 32)); }
static uint32_t get16(const uint8_t *p) { return (uint32_t)p[0] | ((uint32_t)p[1] << 8); }
static uint32_t get32(const uint8_t *p) { return get16(p) | (get16(p + 2) << 16); }
static void pc_request(r45h_t *h, uint64_t now, uint8_t reason);

/* ================================================================================================ frames */
void r45h_mosi_build_f(uint8_t b[R45H_LINK_BYTES], uint8_t hseq, uint8_t cmd, bool ack, bool pipelined, uint8_t ack_lseq, uint32_t arg0, uint32_t arg1,
                       const uint8_t *payload, size_t plen)
{
    memset(b, 0, R45H_LINK_BYTES);
    b[0] = 0x5Au;
    b[1] = R45H_PROTO_VER;
    b[2] = hseq;
    b[3] = cmd;
    b[4] = ack_lseq;
    /* bit0 ACK, bit1 HOST_TIME valid (stamped by r45h_stamp), bit2 PIPELINED: ack_lseq belongs to the frame of the PREVIOUS transaction (firmware >= 4.4.0) */
    b[5] = (uint8_t)((ack ? 1u : 0u) | 2u | (pipelined ? 4u : 0u));
    put32(b + 8, arg0);
    put32(b + 12, arg1);
    if (plen > 102u) {
        plen = 102u;
    }
    if (plen != 0u && payload != NULL) {
        memcpy(b + 24, payload, plen);
    }
    put16(b + 126, r45h_crc16(b, 126));
}

void r45h_mosi_build(uint8_t b[R45H_LINK_BYTES], uint8_t hseq, uint8_t cmd, bool ack, uint8_t ack_lseq, uint32_t arg0, uint32_t arg1,
                     const uint8_t *payload, size_t plen)
{
    r45h_mosi_build_f(b, hseq, cmd, ack, false, ack_lseq, arg0, arg1, payload, plen);
}

uint32_t r45h_align_us(const r45h_t *h, uint64_t host_us)
{
    if (!h->align_next) {
        return 0;
    }
    int64_t v = (int64_t)host_us - h->step_total_us + (int64_t)h->cfg.stamp_comp_us;
    if (v < 0) {
        v = 0;
    }
    const uint32_t frac = (uint32_t)((uint64_t)v % 1000u);
    return frac == 0u ? 0u : 1000u - frac;
}

uint32_t r45h_comp_us(uint32_t sclk_hz)
{
    if (sclk_hz == 0u) {
        sclk_hz = 1000000u;
    }
    return 2u + (uint32_t)((128ull * 8ull * 1000000ull + sclk_hz / 2u) / sclk_hz) + 1u;
}

void r45h_stamp(r45h_t *h, uint8_t *mosi, uint64_t host_us)
{
    int64_t v = (int64_t)host_us - h->step_total_us + (int64_t)h->cfg.stamp_comp_us;
    if (v < 0) {
        v = 0;
    }
    put64(mosi + 16, ((uint64_t)v + 500u) / 1000u);        /* rounded, not truncated: unbiased against the device CS-rise stamp */
    mosi[5] |= 2u;
    put16(mosi + 126, r45h_crc16(mosi, 126));
}

int r45h_miso_parse(const uint8_t b[R45H_LINK_BYTES], uint8_t *lseq, uint8_t *ftype, uint8_t *ack_hseq, uint8_t *ack_result, uint8_t *mode,
                    uint8_t *lflags, const uint8_t **payload, uint8_t *plen)
{
    if (b[0] != 0xA5u) {
        return 1;
    }
    if (r45h_crc16(b, 126) != get16(b + 126)) {
        return 2;
    }
    if (b[1] != R45H_PROTO_VER || b[8] > R45H_PKT_MAX) {
        return 3;
    }
    *lseq = b[2];
    *ftype = b[3];
    *ack_hseq = b[4];
    *ack_result = b[5];
    *mode = b[6];
    *lflags = b[7];
    *plen = b[8];
    *payload = b + 10;
    return 0;
}

int r45h_pkt_parse(const uint8_t *p, size_t n, uint8_t *type, uint8_t *layout, uint8_t *flags, uint32_t *seq, const uint8_t **body, uint8_t *body_len)
{
    if (n < R45H_PKT_HDR + 2u || n > R45H_PKT_MAX) {
        return 1;
    }
    if (r45h_crc16(p, n - 2u) != get16(p + n - 2u)) {
        return 2;
    }
    *type = p[0] & 15u;
    *layout = (uint8_t)(p[0] >> 4);
    *flags = p[1];
    *seq = get32(p + 2);
    *body = p + R45H_PKT_HDR;
    *body_len = (uint8_t)(n - R45H_PKT_HDR - 2u);
    return 0;
}

/* ================================================================================================ config */
void r45h_cfg_defaults(r45h_cfg_t *c)
{
    memset(c, 0, sizeof(*c));
    c->sclk_hz = 1000000u;
    c->txn_min_gap_us = 10000u;
    c->poll_fast_us = 10000u;
    c->poll_idle_us = 20000u;
    c->poll_quiet_us = 250000u;
    c->poll_dead_us = 1000000u;
    c->quiet_after_us = 2000000u;
    c->dead_after_us = 60000000u;
    c->hb_timeout_ms = 5000u;
    c->pc_hold_ms = 1500u;
    c->pc_boot_wait_ms = 8000u;
    c->pc_max_per_hour = 3u;
    c->pc_gap_ms[0] = 0u;
    c->pc_gap_ms[1] = 60000u;
    c->pc_gap_ms[2] = 300000u;
    c->pc_gap_ms[3] = 1200000u;
    c->mode_stuck_ms = 300000u;
    c->host_pause_us = 1000000u;
    c->sync_period_ms = 10000u;
    c->sync_burst_n = 8u;
    c->sync_burst_gap_ms = 1100u;
    c->jump_thresh_us = 20000u;
    c->stamp_comp_us = r45h_comp_us(c->sclk_hz);
    c->cmd_timeout_ms = 400u;
    c->cmd_timeout_flash_ms = 3000u;
    c->cmd_tries = 6u;
    c->flash_cmd_gap_ms = 8u;
    c->flash_commit_gap_ms = 400u;
    c->cmd_idle_txns = 3u;
    c->dl_lines_per_10s = 190u;
    c->dl_burst = 4u;
    c->bp_shed_after_ms = 20000u;
    c->table_id_is_seq = false;
    c->table_min_seq = 0u;
    c->table_retry_gap_ms = 60000u;
    c->image_slot_reliable = false;
    c->image_min_uptime_s = 120u;
    c->image_buy_wait_s = 75u;
    c->link_mode = R45H_LINK_AUTO;
    c->seq_hole_ms = 500u;
}

/* ================================================================================================ internals */
enum { CL_HOST = 0, CL_CTRL = 1, CL_DATA = 2 };
enum { SRC_OP = 0, SRC_STATUS = 1, SRC_SYNC = 2, SRC_TBL = 3, SRC_IMG = 4, SRC_AUTO = 5 };
#define MS(x) ((uint64_t)(x) * 1000u)

static void hlog(r45h_t *h, const char *fmt, ...);
static void sens_boot(r45h_t *h, uint64_t now, uint32_t boot_count, uint8_t cause);
static void link_reset(r45h_t *h, bool clear_window);
static void img_fail(r45h_t *h, const char *why);

/* ---------------------------------------------------------------- ring */
static void ring_remove(r45h_t *h, uint32_t i)
{
    for (uint32_t k = i; k + 1u < h->ring_n; k++) {
        h->ring[(h->ring_head + k) % R45H_RING] = h->ring[(h->ring_head + k + 1u) % R45H_RING];
    }
    h->ring_n--;
}

static bool ring_shed_one(r45h_t *h)
{
    for (uint32_t i = 0; i < h->ring_n; i++) {
        if (h->ring[(h->ring_head + i) % R45H_RING].cls == CL_DATA) {
            ring_remove(h, i);
            h->st.pkts_shed++;
            return true;
        }
    }
    return false;
}

#define RING_HOST_RESERVE 4u         /* slots only the host's own status lines may use: a back-pressure episode can always be reported */
static bool ring_push(r45h_t *h, uint8_t cls, const uint8_t *d, uint8_t len)
{
    if (h->ring_n >= (cls == CL_HOST ? R45H_RING : R45H_RING - RING_HOST_RESERVE)) {
        return false;
    }
    r45h_slot_t *s = &h->ring[(h->ring_head + h->ring_n) % R45H_RING];
    s->cls = cls;
    s->len = len;
    memcpy(s->data, d, len);
    h->ring_n++;
    if (h->ring_n > h->st.ring_hwm) {
        h->st.ring_hwm = h->ring_n;
    }
    return true;
}

static void hlog(r45h_t *h, const char *fmt, ...)
{
    char buf[R45H_PKT_MAX + 1u];
    const uint64_t now = h->port.mono_us(h->port.ctx);
    int n = snprintf(buf, sizeof buf, "%lu ", (unsigned long)(now / 1000u));
    if (n < 0 || n >= (int)sizeof buf) {
        return;
    }
    va_list ap;
    va_start(ap, fmt);
    const int m = vsnprintf(buf + n, sizeof buf - (size_t)n, fmt, ap);
    va_end(ap);
    if (m < 0) {
        return;
    }
    size_t len = (size_t)n + (size_t)m;
    if (len > R45H_PKT_MAX) {
        len = R45H_PKT_MAX;
    }
    for (size_t i = 0; i < len; i++) {            /* v4.9: Quest's write() refuses ',' '\n' '\r' in the data (MICROLAB-API-20261104): a host log line never carries them */
        if (buf[i] == ',') {
            buf[i] = ';';
        } else if (buf[i] == '\n' || buf[i] == '\r') {
            buf[i] = ' ';
        }
    }
    if (ring_push(h, CL_HOST, (const uint8_t *)buf, (uint8_t)len)) {
        h->st.log_lines++;
    } else {
        h->st.log_lost++;
    }
}

static char topic_of(const r45h_slot_t *s)
{
    if (s->cls == CL_HOST) {
        return 'Q';
    }
    switch (s->data[0] & 15u) {
    case R45H_PT_EVENT: return 'E';
    case R45H_PT_HK: return 'K';
    case R45H_PT_RATE: return 'R';
    case R45H_PT_SYNC: return 'T';
    case R45H_PT_STATUS: return 'S';
    case R45H_PT_HIST: return 'G';
    case R45H_PT_LIVE: return 'L';   /* v4.20 LIVE packet: its own topic, so the ground tools and the resend planner can account for its sequence numbers (was 'X' = unknown) */
    default: return 'X';
    }
}

/* ---------------------------------------------------------------- retransmit ring (v4.9) */
static char topic_of_type(uint8_t type)
{
    switch (type & 15u) {
    case R45H_PT_EVENT: return 'E';
    case R45H_PT_HK: return 'K';
    case R45H_PT_RATE: return 'R';
    case R45H_PT_SYNC: return 'T';
    case R45H_PT_STATUS: return 'S';
    case R45H_PT_HIST: return 'G';
    case R45H_PT_LIVE: return 'L';   /* v4.20 LIVE packet: its own topic, so the ground tools and the resend planner can account for its sequence numbers (was 'X' = unknown) */
    default: return 'X';
    }
}

void r45h_retx_attach(r45h_t *h, r45h_retx_slot_t *mem, uint32_t n)
{
    memset(&h->rx, 0, sizeof h->rx);
    h->rx.slot = mem;
    h->rx.n = mem != NULL ? n : 0u;
}

static void retx_store(r45h_t *h, uint32_t seq, const uint8_t *pl, uint8_t plen)
{
    if (h->rx.slot == NULL || h->rx.n == 0u || plen > R45H_PKT_MAX) {
        return;
    }
    r45h_retx_slot_t *s = &h->rx.slot[h->rx.head];
    s->len = plen;
    s->life = (uint8_t)h->st.seq_restarts;
    memcpy(s->data, pl, plen);
    h->rx.head = (h->rx.head + 1u) % h->rx.n;
    if (h->rx.count < h->rx.n) {
        h->rx.count++;
    }
    if (!h->rx.have_newest || h->rx.newest_life != s->life || (int32_t)(seq - h->rx.newest) > 0) {
        h->rx.newest = seq;
        h->rx.newest_life = s->life;
        h->rx.have_newest = true;
    }
    h->st.retx_stored++;
}

bool r45h_request_resend(r45h_t *h, uint32_t from, uint32_t to)
{
    if (h->rx.slot == NULL) {
        return false;
    }
    h->st.retx_requests++;
    if (h->rx.act && (int32_t)(from - h->rx.cursor) >= 0 && (int32_t)(to - h->rx.act_to) <= 0 && to != 0xFFFFFFFFu) {
        return true;                                          /* inside the part of the running request that is still to be sent */
    }
    for (uint8_t i = 0; i < h->rx.rq_n; i++) {
        if ((int32_t)(from - h->rx.rq_from[i]) >= 0 && (int32_t)(to - h->rx.rq_to[i]) <= 0) {
            return true;                                      /* already queued (covered by an earlier request) */
        }
    }
    if (h->rx.rq_n >= R45H_RETX_RQ) {
        h->st.retx_req_dropped++;
        return false;
    }
    h->rx.rq_from[h->rx.rq_n] = from;
    h->rx.rq_to[h->rx.rq_n] = to;
    h->rx.rq_n++;
    return true;
}

/* the retained packet of the current life with the smallest seq in [cursor, to]; NULL if none */
static const r45h_retx_slot_t *retx_find(const r45h_t *h, uint32_t cursor, uint32_t to, uint32_t *seq_out)
{
    const r45h_retx_slot_t *best = NULL;
    uint32_t bq = 0;
    for (uint32_t i = 0; i < h->rx.count; i++) {
        const r45h_retx_slot_t *s = &h->rx.slot[i];
        if (s->life != (uint8_t)h->st.seq_restarts) {
            continue;
        }
        const uint32_t q = get32(s->data + 2);
        if ((int32_t)(q - cursor) < 0 || (int32_t)(q - to) > 0) {
            continue;
        }
        if (best == NULL || (int32_t)(q - bq) < 0) {
            best = s;
            bq = q;
        }
    }
    *seq_out = bq;
    return best;
}

/* serves the oldest queued request with the spare line budget: only when the live ring is empty, at most 2 lines per call (each find scans the ring: about 1,000 compares) */
static void retx_service(r45h_t *h)
{
    for (int k = 0; k < 2 && h->rx.slot != NULL && h->ring_n == 0u && h->dl_tokens_x1000 >= 1000; k++) {
        if (!h->rx.act) {
            if (h->rx.rq_n == 0u) {
                return;
            }
            h->rx.act_from = h->rx.rq_from[0];
            h->rx.act_to = h->rx.rq_to[0];
            for (uint8_t i = 1; i < h->rx.rq_n; i++) {
                h->rx.rq_from[i - 1u] = h->rx.rq_from[i];
                h->rx.rq_to[i - 1u] = h->rx.rq_to[i];
            }
            h->rx.rq_n--;
            if (!h->rx.have_newest || (uint32_t)(h->rx.act_to) == 0xFFFFFFFFu || (int32_t)(h->rx.act_to - h->rx.newest) > 0) {
                h->rx.act_to = h->rx.have_newest ? h->rx.newest : h->rx.act_from;
            }
            h->rx.cursor = h->rx.act_from;
            h->rx.act_sent = 0;
            h->rx.act = true;
        }
        uint32_t seq;
        const r45h_retx_slot_t *s = retx_find(h, h->rx.cursor, h->rx.act_to, &seq);
        if (s == NULL) {
            const uint32_t want = (int32_t)(h->rx.act_to - h->rx.act_from) >= 0 ? h->rx.act_to - h->rx.act_from + 1u : 0u;
            const uint32_t miss = want > h->rx.act_sent ? want - h->rx.act_sent : 0u;
            h->st.retx_missing += miss;
            h->rx.act = false;
            hlog(h, "RSND from=%lu to=%lu sent=%lu not_retained=%lu", (unsigned long)h->rx.act_from, (unsigned long)h->rx.act_to, (unsigned long)h->rx.act_sent, (unsigned long)miss);
            continue;
        }
        char line[R45H_PKT_MAX * 4u / 3u + 8u];
        const size_t len = r45h_b64url(s->data, s->len, line);
        const char tp = (char)(topic_of_type(s->data[0]) + 32);                  /* e k r t s g (x): a recovery copy */
        if (!h->port.emit(h->port.ctx, tp, line, len)) {
            h->st.emit_fail++;
            return;
        }
        if (h->port.store != NULL) {
            h->port.store(h->port.ctx, tp, line, len);
        }
        h->st.emitted++;
        h->st.retx_resent++;
        h->rx.act_sent++;
        h->rx.cursor = seq + 1u;
        h->dl_tokens_x1000 -= 1000;
    }
}

static void dl_service(r45h_t *h, uint64_t now)
{
    const uint64_t dt = now - h->dl_last_us;
    h->dl_last_us = now;
    int64_t t = (int64_t)h->dl_tokens_x1000 + (int64_t)(dt * h->cfg.dl_lines_per_10s / 10000u);
    const int64_t cap = (int64_t)h->cfg.dl_burst * 1000;
    if (t > cap) {
        t = cap;
    }
    h->dl_tokens_x1000 = (int32_t)t;
    for (int k = 0; k < 4 && h->ring_n != 0u && h->dl_tokens_x1000 >= 1000; k++) {
        const r45h_slot_t *s = &h->ring[h->ring_head];
        char line[R45H_PKT_MAX * 4u / 3u + 8u];
        size_t len;
        if (s->cls == CL_HOST) {
            memcpy(line, s->data, s->len);
            line[s->len] = 0;
            len = s->len;
        } else {
            len = r45h_b64url(s->data, s->len, line);
        }
        const char tp = topic_of(s);
        if (!h->port.emit(h->port.ctx, tp, line, len)) {
            h->st.emit_fail++;
            break;
        }
        if (h->port.store != NULL) {
            h->port.store(h->port.ctx, tp, line, len);
        }
        h->st.emitted++;
        h->dl_tokens_x1000 -= 1000;
        h->ring_head = (h->ring_head + 1u) % R45H_RING;
        h->ring_n--;
    }
    if (h->bp_active && h->ring_n < (R45H_RING * 3u) / 4u) {   /* hysteresis: BP ends when the ring is 3/4 empty */
        h->bp_active = false;
        hlog(h, "BP end shed=%lu", (unsigned long)h->st.pkts_shed);
    }
    retx_service(h);                                           /* v4.9: recovery copies use only what the live lines leave over */
}

/* ---------------------------------------------------------------- host clock steps */
static void jump_detect(r45h_t *h, uint64_t now)
{
    const int64_t off = (int64_t)h->port.host_us(h->port.ctx) - (int64_t)now;
    const int64_t d = off - h->ref_off_us;
    const int64_t ad = d < 0 ? -d : d;
    if (ad > (int64_t)h->cfg.jump_thresh_us) {
        /* the host clock stepped (RTC set, NTP, restart of the time source): the sensor is fed a CONTINUOUS time (the step is removed), the
         * step is logged so the ground can rebuild absolute time, and the sensor's pair window is NOT poisoned */
        h->step_total_us += d;
        h->ref_off_us = off;
        h->st.time_jumps++;
        hlog(h, "TJUMP step_ms=%ld total_ms=%ld", (long)(d / 1000), (long)(h->step_total_us / 1000));
    } else {
        h->ref_off_us += d / 64;     /* follow slow host-clock drift without calling it a step */
    }
}

/* ---------------------------------------------------------------- commands */
static bool is_flash_cmd(uint8_t c)
{
    return c == R45H_CMD_TABLE_COMMIT || c == R45H_CMD_TABLE_REVERT || c == R45H_CMD_FLASH_BEGIN || c == R45H_CMD_FLASH_DATA ||
           c == R45H_CMD_FLASH_COMMIT || c == R45H_CMD_TABLE_LOAD;
}
static bool is_idempotent(uint8_t c)
{
    return c == R45H_CMD_GET_STATUS || c == R45H_CMD_TIME_SYNC || c == R45H_CMD_CLEAR_FAULTS || c == R45H_CMD_SET_MODE || c == R45H_CMD_CAL_NOW;
}

static void cmd_begin(r45h_t *h, const r45h_cmdspec_t *c)
{
    h->cmd.c = *c;
    h->cmd.active = true;
    h->cmd.sent = false;
    h->cmd.tries = 0;
    h->cmd.txn_since = 0;
    h->hseq_next = (uint8_t)(h->hseq_next + 1u);
    h->cmd.hseq = h->hseq_next;
    h->cmd.timeout_ms = (c->cmd == R45H_CMD_FLASH_BEGIN || c->cmd == R45H_CMD_FLASH_COMMIT || c->cmd == R45H_CMD_TABLE_COMMIT)
                            ? h->cfg.cmd_timeout_flash_ms
                            : (is_flash_cmd(c->cmd) || c->cmd == R45H_CMD_FLASH_DATA ? h->cfg.cmd_timeout_flash_ms / 2u : h->cfg.cmd_timeout_ms);
}

static void tbl_cmd_done(r45h_t *h, uint64_t now, uint8_t res);
static void img_cmd_done(r45h_t *h, uint64_t now, uint8_t res);
static void status_from_resp(r45h_t *h, uint64_t now, const uint8_t *p, uint8_t n);

static void cmd_finish(r45h_t *h, uint64_t now, uint8_t res, const uint8_t *resp, uint8_t rlen)
{
    const uint8_t src = h->cmd.c.src;
    const uint8_t cmd = h->cmd.c.cmd;
    h->cmd.active = false;
    h->cmd.sent = false;
    h->idle_txns = 0;
    h->hseq_last = h->cmd.hseq;
    if (res == R45H_ACK_OK) {
        h->st.cmds_ok++;
    } else {
        h->st.cmds_failed++;
    }
    uint32_t gap = 0;
    if (cmd == R45H_CMD_FLASH_DATA || cmd == R45H_CMD_TABLE_LOAD) {
        gap = h->cfg.flash_cmd_gap_ms;
    } else if (is_flash_cmd(cmd)) {
        gap = h->cfg.flash_commit_gap_ms;
    }
    h->cmd_gap_until_us = now + MS(gap);
    if (rlen > sizeof h->res) {
        rlen = (uint8_t)sizeof h->res;
    }
    if (rlen != 0u && resp != NULL) {
        memcpy(h->res, resp, rlen);
    }
    h->res_len = rlen;
    h->res_code = res;
    h->res_src = src;
    h->res_cmd = cmd;
    h->res_ready = true;
    if (cmd == R45H_CMD_GET_STATUS && res == R45H_ACK_OK) {
        h->fail_status = 0;
        status_from_resp(h, now, h->res, rlen);
    }
    switch (src) {
    case SRC_STATUS:
        if (res == R45H_ACK_NONE) {
            h->need_status = true;                 /* try again later, backing off 4 s .. 64 s */
            if (h->fail_status < 5u) {
                h->fail_status++;
            }
            h->status_asked_us = now + MS(2000u << h->fail_status) - MS(200);
        }
        break;
    case SRC_SYNC:
        if (res == R45H_ACK_OK) {
            h->st.syncs_ok++;
            h->fail_sync = 0;
            h->ts.last_ok_us = now;
            h->ts.first_done = true;
            if (h->ts.burst_left > 0u) {
                h->ts.burst_left--;
            }
            h->ts.next_us = now + MS(h->ts.burst_left != 0u ? h->cfg.sync_burst_gap_ms : h->cfg.sync_period_ms);
        } else {
            if (h->fail_sync < 6u) {
                h->fail_sync++;
            }
            h->ts.next_us = now + MS(1000u << h->fail_sync);       /* 2 s .. 64 s */
        }
        break;
    case SRC_TBL:
        tbl_cmd_done(h, now, res);
        break;
    case SRC_IMG:
        img_cmd_done(h, now, res);
        break;
    case SRC_OP:
    case SRC_AUTO:
    default:
        hlog(h, "CMD op=%02x res=%u", (unsigned)cmd, (unsigned)res);
        break;
    }
}

/* ---------------------------------------------------------------- sensor knowledge */
static void sens_boot(r45h_t *h, uint64_t now, uint32_t boot_count, uint8_t cause)
{
    r45h_sensor_t *s = &h->sens;
    if (!s->have_status) {
        s->have_status = true;
        s->boot_count = boot_count;
        s->reset_cause = cause;
        s->latch_flag = false;                   /* a new sensor life starts with a clean detector */
        memset(s->polymer, 0, sizeof s->polymer);
        hlog(h, "ATTACH boots=%lu cause=%u", (unsigned long)boot_count, (unsigned)cause);
        h->mode_since_us = now;
        h->tbl.recheck = true;
        return;
    }
    if (boot_count != s->boot_count) {
        h->st.boots_seen++;
        hlog(h, "BOOT boots=%lu->%lu cause=%u", (unsigned long)s->boot_count, (unsigned long)boot_count, (unsigned)cause);
        s->boot_count = boot_count;
        s->reset_cause = cause;
        link_reset(h, false);                    /* new sensor life: the firmware may be another version */
        h->mode_since_us = now;
        h->mode_action_us = 0;
        s->table_id_valid = false;               /* the next STATUS packet tells which table the new boot holds */
        h->ts.burst_left = h->cfg.sync_burst_n;            /* the device clock restarted: new pair window */
        h->ts.next_us = now;
        h->tbl.recheck = true;
        /* an interrupted table/image session died with the boot: the staged table / open flash session are gone in the sensor */
        if (h->cmd.active && (h->cmd.c.src == SRC_TBL || h->cmd.c.src == SRC_IMG)) {
            h->cmd.active = false;
            h->cmd.sent = false;
        }
        if (h->tbl.state == R45H_TBL_UPLOAD || h->tbl.state == R45H_TBL_COMMIT || h->tbl.state == R45H_TBL_VERIFY) {
            if (++h->tbl.restarts > 3u) {
                h->tbl.state = R45H_TBL_FAILED;
                h->st.tbl_failed++;
                hlog(h, "TBL FAILED (sensor rebooted %u times during the upload)", (unsigned)h->tbl.restarts);
            } else {
                h->tbl.state = R45H_TBL_CHECK;               /* maybe the commit finished before the boot: compare the CRC first */
                hlog(h, "TBL RESTART (sensor rebooted) n=%u", (unsigned)h->tbl.restarts);
            }
        }
        if (h->img.state == R45H_IMG_BEGIN || h->img.state == R45H_IMG_DATA || h->img.state == R45H_IMG_COMMIT) {
            if (++h->img.restarts > 2u) {
                img_fail(h, "sensor rebooted during the session");
            } else {
                h->img.state = R45H_IMG_WAIT;                /* start over from BEGIN when the preconditions hold again */
                hlog(h, "IMG RESTART (sensor rebooted) n=%u", (unsigned)h->img.restarts);
            }
        }
    } else {
        s->reset_cause = cause;
    }
}

static void status_from_resp(r45h_t *h, uint64_t now, const uint8_t *p, uint8_t n)
{
    if (n < 19u) {
        return;
    }
    r45h_sensor_t *s = &h->sens;
    s->fault_bits = get32(p + 4);
    s->table_crc = get32(p + 8);
    s->image_version = get32(p + 12);
    s->mode = p[16];
    s->mode_valid = true;
    s->bias_state = p[17];
    sens_boot(h, now, get32(p), p[18]);
    s->table_crc = get32(p + 8);
    h->pc.verify_status = true;
}

/* ---------------------------------------------------------------- heartbeat */
static void heartbeat_note(r45h_t *h, uint64_t now, uint32_t frames)
{
    h->st.heartbeats++;
    const bool adv = !h->hb_frames_valid || frames != h->hb_frames;
    if (h->hb_frames_valid && frames < h->hb_frames && !(h->hb_frames > 0xE0000000u && frames < 0x20000000u)) {
        h->need_status = true;               /* frames_total went backwards: the sensor rebooted */
    }
    h->hb_frames = frames;
    h->hb_frames_valid = true;
    h->sens.frames_total = frames;
    if (adv) {
        h->hb_last_us = now;
        h->hb_stall_count = 0;
        h->hb_seen_since_guard = true;
    } else {
        h->hb_stall_count++;
        h->st.hb_stalled++;
    }
}

/* ---------------------------------------------------------------- link mode (host_v4p4): pipelined by default, legacy fallback */
static void link_reset(r45h_t *h, bool clear_window)
{
    /* a new sensor life (host start, power cycle, reboot seen in STATUS): decide the link mode again. The dedupe window is cleared only when no copy of an old frame
     * can still arrive (host start, power cycle): a reboot is noticed from a STATUS packet some frames AFTER the new life began, and the copies of those frames
     * (v4.2 rule: every frame is sent twice) must still be recognised. */
    if (clear_window) {
        h->have_rx = false;
        h->rxw_n = 0;
        h->rxw_head = 0;
    }
    h->lk_new = 0;
    h->lk_dup = 0;
    h->link_fw = 0;
    h->pipe = (h->cfg.link_mode != R45H_LINK_LEGACY);
}

static void link_fallback(r45h_t *h, const char *why, unsigned a, unsigned b)
{
    if (!h->pipe || h->cfg.link_mode != R45H_LINK_AUTO) {
        return;
    }
    h->pipe = false;
    h->lk_new = 0;
    h->lk_dup = 0;
    h->st.link_fallbacks++;
    hlog(h, "LINK legacy (%s %u/%u): HFLAGS bit 2 off, 2 transactions per packet", why, a, b);
}

/* firmware version from a STATUS packet: older than 4.4.0 cannot honour HFLAGS bit 2 */
static void link_note_version(r45h_t *h, uint32_t fw_version)
{
    h->link_fw = fw_version;
    if (h->cfg.link_mode == R45H_LINK_AUTO && fw_version < R45H_FW_PIPELINED_MIN) {
        link_fallback(h, "fw<4.4.0", (unsigned)(fw_version >> 16), (unsigned)((fw_version >> 8) & 255u));
    }
}

/* behavioural check: a sensor that honours bit 2 repeats a frame only after a loss (a few %), one that ignores it clocks EVERY frame out twice (50 %) */
static void link_probe(r45h_t *h)
{
    if (h->cfg.link_mode != R45H_LINK_AUTO || !h->pipe) {
        return;
    }
    const uint32_t n = (uint32_t)h->lk_new + (uint32_t)h->lk_dup;
    if (n < 32u) {
        return;
    }
    if ((uint32_t)h->lk_dup * 5u >= n * 2u) {
        link_fallback(h, "bit 2 not honoured, copies", (unsigned)h->lk_dup, (unsigned)n);
        return;
    }
    h->lk_new = 0;
    h->lk_dup = 0;
}

static bool rxw_has(const r45h_t *h, uint8_t lseq, uint16_t crc)
{
    for (uint8_t i = 0; i < h->rxw_n; i++) {
        /* A late copy follows its original within a few transactions. An entry older than R45H_RXW_TXNS is stale: with sparse traffic the window spans more than
         * 256 frames (IDLE frames also take an LSEQ), and a new packet may reuse an old LSEQ and, once in ~65,000, its 16-bit CRC as well. */
        if (h->rxw_lseq[i] == lseq && h->rxw_crc[i] == crc && h->st.txns - h->rxw_txn[i] <= R45H_RXW_TXNS) {
            return true;
        }
    }
    return false;
}

/* a telemetry / RESP frame the host takes over (forwarded, or damaged inside the sensor and dropped): remember it and acknowledge it */
static void rx_accept(r45h_t *h, uint8_t lseq, uint16_t pcrc)
{
    h->have_rx = true;
    h->last_rx_lseq = lseq;
    h->last_rx_crc = pcrc;
    h->rxw_lseq[h->rxw_head] = lseq;
    h->rxw_crc[h->rxw_head] = pcrc;
    h->rxw_txn[h->rxw_head] = h->st.txns;
    h->rxw_head = (uint8_t)((h->rxw_head + 1u) & 15u);
    if (h->rxw_n < 16u) {
        h->rxw_n++;
    }
    h->ack_valid = true;
    h->ack_lseq = lseq;
    if (h->lk_new < 65535u) {
        h->lk_new++;
    }
}

/* ---------------------------------------------------------------- packet sequence tracker (order tolerant)
 * seq_last is the highest sequence number seen; bit i of seq_mask says packet (seq_last - i) has arrived. A pipelined link resends a lost frame AFTER its
 * successor, so a number that is missing is only a HOLE. A late arrival fills it (pkts_late). A hole is counted lost when it leaves the 32-wide window, or
 * when seq_hole_ms pass without a (re)send. seq_gaps / seq_lost in the statistics are "final + holes still open", so a gap that is real shows at once
 * (as in v4.2) and a hole that gets filled disappears again. */
static uint32_t pop32(uint32_t v)
{
    v = v - ((v >> 1) & 0x55555555u);
    v = (v & 0x33333333u) + ((v >> 2) & 0x33333333u);
    return (((v + (v >> 4)) & 0x0F0F0F0Fu) * 0x01010101u) >> 24;
}
static uint32_t runs32(uint32_t holes) { return pop32(holes & ~(holes << 1)); }

static void seq_refresh(r45h_t *h)
{
    const uint32_t holes = ~h->seq_mask;
    h->st.seq_lost = h->st.seq_lost_final + pop32(holes);
    h->st.seq_gaps = h->seq_gaps_final + runs32(holes);
}

static void seq_final(r45h_t *h, uint32_t lost, uint32_t runs, uint32_t at_seq)
{
    if (lost == 0u) {
        return;
    }
    h->st.seq_lost_final += lost;
    h->seq_gaps_final += runs;
    if (h->gap_log_us == 0u || h->last_poll_us - h->gap_log_us >= MS(1000)) {
        h->gap_log_us = h->last_poll_us;
        hlog(h, "GAP lost=%lu at seq=%lu", (unsigned long)lost, (unsigned long)at_seq);
    }
}

static void seq_note(r45h_t *h, uint64_t now, uint32_t seq)
{
    if (!h->seq_have) {
        h->seq_have = true;
        h->seq_last = seq;
        h->seq_mask = 0xFFFFFFFFu;
        seq_refresh(h);
        return;
    }
    const uint32_t d = seq - h->seq_last;
    if (d == 0u) {
        h->st.seq_dups++;
    } else if (d < 0x80000000u) {
        const uint32_t holes_old = ~h->seq_mask;
        uint32_t out_lost, out_runs;
        if (d >= 32u) {
            out_lost = pop32(holes_old) + (d - 32u);        /* everything older than the 31 retained numbers is final */
            out_runs = runs32(holes_old) + (d > 32u ? 1u : 0u);
            h->seq_mask = 1u;
        } else {
            const uint32_t top = holes_old >> (32u - d);     /* the d oldest bits leave the window */
            out_lost = pop32(top);
            out_runs = runs32(top);
            h->seq_mask = (h->seq_mask << d) | 1u;
        }
        if (d > 1u) {
            h->seq_hole_us = now;
        }
        h->seq_last = seq;
        seq_final(h, out_lost, out_runs, seq);
    } else {
        const uint32_t b = h->seq_last - seq;
        if (b < 32u && ((h->seq_mask >> b) & 1u) == 0u) {
            h->seq_mask |= (1u << b);                        /* a resent frame arrives after its successor: not a gap */
            h->st.pkts_late++;
        } else if (b >= 32u || seq <= 16u) {
            /* the sensor restarted its counter: what was still open is lost */
            const uint32_t holes = ~h->seq_mask;
            seq_final(h, pop32(holes), runs32(holes), h->seq_last);
            h->st.seq_restarts++;
            h->seq_last = seq;
            h->seq_mask = 0xFFFFFFFFu;
            h->need_status = true;
        } else {
            h->st.seq_dups++;
        }
    }
    seq_refresh(h);
}

static void seq_age(r45h_t *h, uint64_t now)
{
    if (h->seq_have && h->seq_mask != 0xFFFFFFFFu && now - h->seq_hole_us >= MS(h->cfg.seq_hole_ms)) {
        const uint32_t holes = ~h->seq_mask;
        h->seq_mask = 0xFFFFFFFFu;
        seq_final(h, pop32(holes), runs32(holes), h->seq_last);
        seq_refresh(h);
    }
}

void r45h_seq_flush(r45h_t *h)
{
    if (!h->seq_have) {
        return;
    }
    const uint32_t holes = ~h->seq_mask;
    h->seq_mask = 0xFFFFFFFFu;
    seq_final(h, pop32(holes), runs32(holes), h->seq_last);
    seq_refresh(h);
}

bool r45h_link_pipelined(const r45h_t *h) { return h->pipe; }

/* ---------------------------------------------------------------- received packets */
static void status_pkt(r45h_t *h, uint64_t now, const uint8_t *b, uint8_t n)
{
    if (n < 62u) {
        return;
    }
    r45h_sensor_t *s = &h->sens;
    s->fw_version = get32(b);
    s->table_id = get32(b + 4);
    s->table_id_valid = true;
    s->table_crc = get32(b + 8);
    s->image_version = get32(b + 12);
    s->uptime_s = get32(b + 20);
    s->mode = b[25];
    s->mode_valid = true;
    s->fault_bits = get32(b + 26);
    s->image_slot = get32(b + 48);
    s->status_count++;
    sens_boot(h, now, get32(b + 16), b[24]);
    link_note_version(h, s->fw_version);       /* after sens_boot: a new boot decides the link mode afresh */
    h->pc.verify_status = true;
    if (h->tbl.state == R45H_TBL_OK && h->tbl.image != NULL && s->table_crc != h->tbl.image_crc) {
        h->tbl.recheck = true;               /* the table the sensor holds is no longer ours (SEU, revert to defaults, torn commit) */
    }
}

static void rx_valid_frame(r45h_t *h, uint64_t now, const uint8_t *miso)
{
    uint8_t lseq, ft, ahs, ares, mode, lfl, plen;
    const uint8_t *pl;
    (void)r45h_miso_parse(miso, &lseq, &ft, &ahs, &ares, &mode, &lfl, &pl, &plen);
    h->sens.lflags = lfl;
    h->sens.time_valid = (lfl & 32u) != 0u;
    if (!h->sens.mode_valid || h->mode_prev != mode) {
        h->mode_since_us = now;
        h->mode_prev = mode;
    }
    h->sens.mode = mode;
    h->sens.mode_valid = true;
    h->last_frame_us = now;
    if (ft == R45H_FT_IDLE) {
        h->need_fast = false;
        return;
    }
    h->need_fast = true;
    const uint16_t pcrc = (uint16_t)r45h_crc16(pl, plen);
    if (rxw_has(h, lseq, pcrc)) {
        /* a copy of a frame we already hold: the sensor repeats a frame until it sees the ACK (legacy: every frame, pipelined: after a loss, possibly AFTER
         * its successor). Acknowledge the copy as well, or the sensor keeps resending it. */
        h->st.pkts_dup++;
        if (h->lk_dup < 65535u) {
            h->lk_dup++;
        }
        h->ack_valid = true;
        h->ack_lseq = lseq;
        link_probe(h);
        return;
    }
    if (ft == R45H_FT_RESP) {
        rx_accept(h, lseq, pcrc);
        link_probe(h);
        if (h->cmd.active && h->cmd.sent && ahs == h->cmd.hseq) {
            cmd_finish(h, now, ares, pl, plen);
        } else {
            h->st.resp_stale++;
        }
        return;
    }
    if (ft != R45H_FT_TLM) {
        return;
    }
    uint8_t type, layout, flags, blen;
    uint32_t seq;
    const uint8_t *body;
    if (r45h_pkt_parse(pl, plen, &type, &layout, &flags, &seq, &body, &blen) != 0) {
        /* link CRC good, packet CRC bad: damaged inside the sensor. Acknowledge (or the board repeats it forever) and drop it. */
        h->st.pkts_bad++;
        rx_accept(h, lseq, pcrc);
        link_probe(h);
        return;
    }
    const uint8_t cls = (type == R45H_PT_EVENT || type == R45H_PT_HIST) ? CL_DATA : CL_CTRL;
    bool ok = ring_push(h, cls, pl, plen);
    if (!ok && h->bp_active && now - h->bp_since_us >= MS(h->cfg.bp_shed_after_ms) && ring_shed_one(h)) {
        ok = ring_push(h, cls, pl, plen);       /* only after the dashboard has refused for bp_shed_after_ms: the oldest event/histogram packet goes, any class may enter */
    }
    if (!ok) {
        /* the host buffer is full: do not acknowledge, the sensor keeps the frame and repeats it */
        h->st.pkts_refused_full++;
        if (!h->bp_active) {
            h->bp_active = true;
            h->bp_since_us = now;
            h->st.bp_events++;
            hlog(h, "BP start ring=%lu", (unsigned long)h->ring_n);
        }
        return;
    }
    h->st.pkts_new++;
    rx_accept(h, lseq, pcrc);
    link_probe(h);
    if (layout != R45H_LAYOUT) {
        h->st.pkts_layout_bad++;
        if (h->st.pkts_layout_bad == 1u) {
            hlog(h, "LAYOUT %u (expected %u)", (unsigned)layout, (unsigned)R45H_LAYOUT);
        }
    }
    /* sequence tracker: the packet seq counts every packet the sensor built */
    seq_note(h, now, seq);
    retx_store(h, seq, pl, plen);                                /* v4.9: kept for a ground-commanded resend (after seq_note: the life counter is up to date) */
    if (type == R45H_PT_RATE && blen >= 4u) {
        heartbeat_note(h, now, get32(body));
        if (blen >= 80u && (body[79] & 1u) != 0u) {      /* v4.7: latch-up flag: do not wait for the 5 s heartbeat rule */
            h->sens.latch_flag = true;
            h->st.latch_flags++;
            if (h->pc.state == R45H_PC_IDLE) {
                pc_request(h, now, R45H_PC_LATCHUP);
            }
        }
    } else if (type == R45H_PT_HK && blen >= 34u) {
        h->sens.load_ma10 = get16(body + 26);
        h->sens.latch_rise_ma10 = get16(body + 30);
        if (blen >= 38u && memcmp(h->sens.polymer, body + 34, 4) != 0) {         /* v4.7: log the coupon map once per change, and the mismatch against the operator's expectation */
            static const char *const nm[] = {"unassigned", "OPEN", "PP", "HDPE", "Spectrum", "?"};
            memcpy(h->sens.polymer, body + 34, 4);
            hlog(h, "MAP polymer H0..H3=%s/%s/%s/%s", nm[body[34] < 5u ? body[34] : 5u], nm[body[35] < 5u ? body[35] : 5u], nm[body[36] < 5u ? body[36] : 5u], nm[body[37] < 5u ? body[37] : 5u]);
            if ((h->cfg.polymer_expect[0] | h->cfg.polymer_expect[1] | h->cfg.polymer_expect[2] | h->cfg.polymer_expect[3]) != 0u && memcmp(h->cfg.polymer_expect, body + 34, 4) != 0) {
                hlog(h, "MAP MISMATCH expected %u/%u/%u/%u", h->cfg.polymer_expect[0], h->cfg.polymer_expect[1], h->cfg.polymer_expect[2], h->cfg.polymer_expect[3]);
            }
        }
    } else if (type == R45H_PT_STATUS) {
        status_pkt(h, now, body, blen);
    }
}

/* ================================================================================================ table job */
int r45h_table_check(const uint8_t *image, size_t len, uint32_t min_seq)
{
    if (image == NULL || len != R45H_TBL_BYTES) {
        return R45H_TBLREG_SIZE;
    }
    r45h_tbl_t t;
    memcpy(&t, image, sizeof t);
    if (t.magic != R45H_TBL_MAGIC || t.version != R45H_TBL_VERSION) {
        return R45H_TBLREG_MAGIC;
    }
    if (t.crc32 != r45h_tbl_crc(&t)) {
        return R45H_TBLREG_CRC;
    }
    if (!r45h_tbl_valid(&t)) {
        return R45H_TBLREG_RANGE;
    }
    if (t.seq <= min_seq) {
        return R45H_TBLREG_STALE;
    }
    return R45H_TBLREG_OK;
}

int r45h_table_register(r45h_t *h, const uint8_t *image, size_t len)
{
    const int r = r45h_table_check(image, len, h->cfg.table_min_seq);
    if (r != R45H_TBLREG_OK) {
        h->st.tbl_refused++;
        hlog(h, "TBL REFUSED code=%d", r);
        return r;
    }
    h->tbl.image = image;
    h->tbl.image_crc = get32(image + R45H_TBL_BYTES - 4u);
    h->tbl.image_seq = get32(image + 8);
    h->tbl.image_id = get32(image + 12);
    h->tbl.state = R45H_TBL_CHECK;
    h->tbl.restarts = 0;
    h->tbl.recheck = false;
    h->tbl.last_try_us = 0;
    h->tbl.n_hour = 0;
    return R45H_TBLREG_OK;
}

static bool tbl_rate_ok(r45h_t *h, uint64_t now)
{
    if (now - h->tbl.hour_start_us >= MS(3600000u)) {
        h->tbl.hour_start_us = now;
        h->tbl.n_hour = 0;
    }
    return h->tbl.n_hour < 5u;
}

/* the table job offers its next command; returns false if it has nothing to send now */
static bool tbl_next(r45h_t *h, uint64_t now, r45h_cmdspec_t *c)
{
    if (h->tbl.image == NULL || h->tbl.state == R45H_TBL_NONE) {
        return false;
    }
    if (h->img.state >= R45H_IMG_BEGIN && h->img.state <= R45H_IMG_VERIFY) {
        return false;                                              /* one flash session at a time */
    }
    switch (h->tbl.state) {
    case R45H_TBL_OK:
    case R45H_TBL_STALE:
        if (h->tbl.recheck) {
            h->tbl.recheck = false;
            h->tbl.state = R45H_TBL_CHECK;
        }
        return false;
    case R45H_TBL_FAILED:
        if (h->tbl.recheck && now - h->tbl.last_try_us >= MS(h->cfg.table_retry_gap_ms)) {
            h->tbl.recheck = false;
            h->tbl.restarts = 0;
            h->tbl.state = R45H_TBL_CHECK;
        }
        return false;
    case R45H_TBL_CHECK: {
        h->tbl.recheck = false;
        if (!h->sens.have_status || !h->pc.verify_status) {
            return false;                                          /* wait for STATUS or GET_STATUS */
        }
        if (h->sens.table_crc == h->tbl.image_crc) {
            h->tbl.state = R45H_TBL_OK;
            h->st.tbl_up_to_date++;
            hlog(h, "TBL OK id=%08lx crc=%08lx (already held)", (unsigned long)h->tbl.image_id, (unsigned long)h->tbl.image_crc);
            return false;
        }
        if (h->cfg.table_id_is_seq && !h->sens.table_id_valid) {
            return false;                                          /* the convention needs the table_id: it comes in the 10 s STATUS packet */
        }
        if (h->cfg.table_id_is_seq && h->sens.table_id < 0x40000000u && h->sens.table_id >= h->tbl.image_seq) {
            h->tbl.state = R45H_TBL_STALE;
            h->st.tbl_refused++;
            hlog(h, "TBL STALE active_id=%lu image_seq=%lu", (unsigned long)h->sens.table_id, (unsigned long)h->tbl.image_seq);
            return false;
        }
        if (!tbl_rate_ok(h, now)) {
            return false;
        }
        h->tbl.n_hour++;
        h->tbl.last_try_us = now;
        h->tbl.state = R45H_TBL_UPLOAD;
        h->tbl.off = 0;
        h->st.tbl_uploads++;
        hlog(h, "TBL UPLOAD id=%08lx seq=%lu", (unsigned long)h->tbl.image_id, (unsigned long)h->tbl.image_seq);
    }
    /* fall through */
    case R45H_TBL_UPLOAD: {
        uint32_t n = R45H_TBL_BYTES - h->tbl.off;
        if (n > R45H_PAYLOAD_MAX) {
            n = R45H_PAYLOAD_MAX;
        }
        memset(c, 0, sizeof *c);
        c->cmd = R45H_CMD_TABLE_LOAD;
        c->arg0 = h->tbl.off;
        c->plen = (uint8_t)(n + 1u);
        c->pl[0] = (uint8_t)n;
        memcpy(c->pl + 1, h->tbl.image + h->tbl.off, n);
        c->src = SRC_TBL;
        return true;
    }
    case R45H_TBL_COMMIT:
        memset(c, 0, sizeof *c);
        c->cmd = R45H_CMD_TABLE_COMMIT;
        c->src = SRC_TBL;
        return true;
    case R45H_TBL_VERIFY:
        memset(c, 0, sizeof *c);
        c->cmd = R45H_CMD_GET_STATUS;
        c->src = SRC_TBL;
        return true;
    default:
        return false;
    }
}

static void tbl_restart_or_fail(r45h_t *h, const char *why)
{
    if (h->tbl.restarts < 3u) {
        h->tbl.restarts++;
        h->tbl.off = 0;
        h->tbl.state = R45H_TBL_UPLOAD;
        h->st.tbl_uploads++;
        hlog(h, "TBL RESTART (%s) n=%u", why, (unsigned)h->tbl.restarts);
    } else {
        h->tbl.state = R45H_TBL_FAILED;
        h->st.tbl_failed++;
        hlog(h, "TBL FAILED (%s)", why);
    }
}

static void tbl_cmd_done(r45h_t *h, uint64_t now, uint8_t res)
{
    (void)now;
    switch (h->cmd.c.cmd) {
    case R45H_CMD_TABLE_LOAD:
        if (res == R45H_ACK_OK) {
            h->tbl.off += h->cmd.c.pl[0];
            if (h->tbl.off >= R45H_TBL_BYTES) {
                h->tbl.state = R45H_TBL_COMMIT;
            }
        } else {
            tbl_restart_or_fail(h, res == R45H_ACK_NONE ? "load timeout" : "load nack");
        }
        break;
    case R45H_CMD_TABLE_COMMIT:
        if (res == R45H_ACK_OK) {
            h->tbl.state = R45H_TBL_VERIFY;
        } else if (res == R45H_ACK_REFUSED) {
            h->tbl.state = R45H_TBL_STALE;
            h->st.tbl_refused++;
            hlog(h, "TBL STALE (sensor refused: seq not newer)");
        } else {
            tbl_restart_or_fail(h, res == R45H_ACK_NONE ? "commit timeout" : "commit nack");
        }
        break;
    case R45H_CMD_GET_STATUS:
        if (res == R45H_ACK_OK && h->sens.table_crc == h->tbl.image_crc) {
            h->tbl.state = R45H_TBL_OK;
            h->st.tbl_commits++;
            hlog(h, "TBL OK id=%08lx crc=%08lx committed", (unsigned long)h->tbl.image_id, (unsigned long)h->tbl.image_crc);
        } else {
            tbl_restart_or_fail(h, "verify mismatch");
        }
        break;
    default:
        break;
    }
}

/* ================================================================================================ image job */
/* v4.6: the bootrom's view of an image (mirror of core/src/r45_image.c r45_img_scan_def(), which mirrors s_varm_crit_next_block() of the open bootrom): a picobin block
 * loop in the first 4 KB, links inside the image, IMAGE_TYPE first = Arm-S RP2350 EXE with the TBYB flag SET (an update that is not try-before-you-buy would have no way
 * back), VERSION item == the header's version, plausible vector table. Returns 0 or a reason: 1 no block, 2 bad loop, 3 wrong type, 4 not TBYB, 5 version, 6 vectors. */
typedef struct { uint32_t bytes; int32_t link; uint16_t type; bool has_type, has_version, misplaced; uint32_t version; } img_blk_t;
static bool img_blk_parse(const uint8_t *img, uint32_t total, uint32_t off, img_blk_t *b)
{
    if ((off & 3u) != 0u || off + 16u > total) {
        return false;
    }
    uint32_t n = total - off;
    if (n > 0x280u) {
        n = 0x280u;
    }
    n &= ~3u;
    const uint8_t *p = img + off;
    const uint32_t nw = n / 4u;
    if (get32(p) != 0xFFFFDED3u) {
        return false;
    }
    memset(b, 0, sizeof *b);
    uint32_t pos = 1;
    while (pos < nw) {
        const uint32_t w = get32(p + pos * 4u);
        const uint8_t t = (uint8_t)w;
        const uint32_t size = (t & 0x80u) ? ((w >> 8) & 0xFFFFu) : ((w >> 8) & 0xFFu);
        if (size == 0u) {
            return false;
        }
        if (t == 0xFFu) {
            if (pos - 1u != size || pos + 2u >= nw || get32(p + (pos + 2u) * 4u) != 0xAB123579u) {
                return false;
            }
            b->link = (int32_t)get32(p + (pos + 1u) * 4u);
            b->bytes = (pos + 3u) * 4u;
            return true;
        }
        if (t == 0x42u && size == 1u) {
            b->has_type = true;
            b->type = (uint16_t)(w >> 16);
            b->misplaced = pos != 1u;
        } else if (t == 0x48u && size >= 2u && pos + 2u <= nw) {
            b->has_version = true;
            b->version = get32(p + (pos + 1u) * 4u);
        }
        pos += size;
    }
    return false;
}

static uint8_t img_def_check(const uint8_t *img, uint32_t total, uint32_t want_version)
{
    img_blk_t first;
    uint32_t first_off = 0;
    bool found = false;
    const uint32_t win = total < 4096u ? total : 4096u;
    for (uint32_t off = 0; off + 16u <= win; off += 4u) {
        if (get32(img + off) == 0xFFFFDED3u && img_blk_parse(img, total, off, &first)) {
            first_off = off;
            found = true;
            break;
        }
    }
    if (!found) {
        return 1;
    }
    uint32_t cur = first_off;
    int32_t link = first.link;
    for (uint32_t hop = 0;; hop++) {
        if (link == 0) {
            if (hop != 0u) {
                return 2;
            }
            break;
        }
        const int64_t nx = (int64_t)cur + (int64_t)link;
        if ((link & 3) != 0 || nx < (int64_t)first_off || nx >= (int64_t)total || hop >= 6u) {
            return 2;
        }
        if ((uint32_t)nx == first_off) {
            break;
        }
        img_blk_t nb;
        if (!img_blk_parse(img, total, (uint32_t)nx, &nb)) {
            return 2;
        }
        cur = (uint32_t)nx;
        link = nb.link;
    }
    if (!first.has_type || first.misplaced || (first.type & 0x773Fu) != 0x1021u) {
        return 3;
    }
    if ((first.type & 0x8000u) == 0u) {
        return 4;
    }
    if (!first.has_version || first.version != want_version) {
        return 5;
    }
    const uint32_t sp = get32(img), rv = get32(img + 4);
    if (sp < 0x20000000u || sp > 0x20082000u || (sp & 3u) != 0u || (rv & 1u) == 0u || rv < 0x10000000u || rv >= 0x10000000u + total) {
        return 6;
    }
    return 0;
}

static bool img_hdr_check(const uint8_t *b, size_t len, uint32_t *version, uint32_t *plen, uint32_t *pcrc)
{
    if (b == NULL || len < R45H_IMG_HDR_BYTES + 1u) {
        return false;
    }
    if (get32(b) != R45H_IMG_MAGIC || get32(b + 4) != 1u) {
        return false;
    }
    if (r45h_crc32_once(b, 36) != get32(b + 36)) {
        return false;
    }
    *version = get32(b + 8);
    *plen = get32(b + 12);
    *pcrc = get32(b + 16);
    return *plen != 0u && *plen <= R45H_IMG_SLOT_PAYLOAD_MAX && len == (size_t)(R45H_IMG_HDR_BYTES + *plen);
}

int r45h_image_arm(r45h_t *h, const uint8_t *blob, size_t len, uint8_t target_slot)
{
    uint32_t ver, plen, pcrc;
    if (h->img.state != R45H_IMG_NONE && h->img.state != R45H_IMG_DONE && h->img.state != R45H_IMG_FAILED) {
        return R45H_IMGREG_BUSY;
    }
    if (blob == NULL || len < R45H_IMG_HDR_BYTES + 1u || len > R45H_IMG_HDR_BYTES + R45H_IMG_SLOT_PAYLOAD_MAX) {
        h->st.img_refused++;
        return R45H_IMGREG_SIZE;
    }
    if (!img_hdr_check(blob, len, &ver, &plen, &pcrc)) {
        h->st.img_refused++;
        hlog(h, "IMG REFUSED header");
        return R45H_IMGREG_HDR;
    }
    if (target_slot > 1u) {
        h->st.img_refused++;
        return R45H_IMGREG_SLOT;
    }
    if ((plen & 3u) != 0u) {
        h->st.img_refused++;
        hlog(h, "IMG REFUSED length");
        return R45H_IMGREG_SIZE;
    }
    const uint8_t why = img_def_check(blob + R45H_IMG_HDR_BYTES, plen, ver);
    if (why != 0u) {
        h->st.img_refused++;
        hlog(h, "IMG REFUSED image def=%u", (unsigned)why);
        return R45H_IMGREG_DEF;
    }
    if (h->sens.have_status && ver <= h->sens.image_version) {
        h->st.img_refused++;
        hlog(h, "IMG REFUSED stale v=%08lx running=%08lx", (unsigned long)ver, (unsigned long)h->sens.image_version);
        return R45H_IMGREG_STALE;
    }
    if (h->cfg.image_slot_reliable && h->sens.have_status && h->sens.image_slot <= 1u && target_slot == (uint8_t)h->sens.image_slot) {
        h->st.img_refused++;
        hlog(h, "IMG REFUSED slot %u is the booted slot", (unsigned)target_slot);
        return R45H_IMGREG_SLOT;
    }
    memset(&h->img, 0, sizeof h->img);
    h->img.blob = blob;
    h->img.len = (uint32_t)len;
    h->img.version = ver;
    h->img.payload_crc = pcrc;
    h->img.slot = target_slot;
    h->img.crc_state = 0xFFFFFFFFu;
    h->img.state = R45H_IMG_HASH;
    hlog(h, "IMG ARMED v=%08lx slot=%u len=%lu", (unsigned long)ver, (unsigned)target_slot, (unsigned long)plen);
    return R45H_IMGREG_OK;
}

void r45h_image_abort(r45h_t *h)
{
    if (h->img.state != R45H_IMG_NONE && h->img.state != R45H_IMG_DONE && h->img.state != R45H_IMG_FAILED) {
        h->img.state = R45H_IMG_FAILED;
        h->st.img_failed++;
        hlog(h, "IMG ABORTED by operator");
    }
}

static void img_fail(r45h_t *h, const char *why)
{
    h->img.state = R45H_IMG_FAILED;
    h->st.img_failed++;
    hlog(h, "IMG FAILED (%s)", why);
}

static void img_hash_step(r45h_t *h)
{
    if (h->img.state != R45H_IMG_HASH) {
        return;
    }
    const uint32_t total = h->img.len - R45H_IMG_HDR_BYTES;
    uint32_t n = total - h->img.hash_off;
    if (n > 4096u) {
        n = 4096u;                                              /* bounded CPU per poll */
    }
    h->img.crc_state = r45h_crc32(h->img.crc_state, h->img.blob + R45H_IMG_HDR_BYTES + h->img.hash_off, n);
    h->img.hash_off += n;
    if (h->img.hash_off >= total) {
        if ((h->img.crc_state ^ 0xFFFFFFFFu) != h->img.payload_crc) {
            h->st.img_refused++;
            img_fail(h, "payload CRC-32 does not match the header");
        } else {
            h->img.state = R45H_IMG_WAIT;
        }
    }
}

static bool img_next(r45h_t *h, uint64_t now, r45h_cmdspec_t *c)
{
    memset(c, 0, sizeof *c);
    c->src = SRC_IMG;
    switch (h->img.state) {
    case R45H_IMG_WAIT: {
        const r45h_sensor_t *s = &h->sens;
        if (!s->have_status || !s->mode_valid || s->mode != R45H_MODE_SCIENCE || s->uptime_s < h->cfg.image_min_uptime_s ||
            h->pc.state != R45H_PC_IDLE || !h->hb_seen_since_guard) {
            return false;
        }
        if (h->tbl.state == R45H_TBL_UPLOAD || h->tbl.state == R45H_TBL_COMMIT || h->tbl.state == R45H_TBL_VERIFY) {
            return false;
        }
        if (h->img.version <= s->image_version) {
            h->st.img_refused++;
            img_fail(h, "version not newer than the running image");
            return false;
        }
        h->img.boot_at_start = s->boot_count;
        h->img.state = R45H_IMG_BEGIN;
    }
    /* fall through */
    case R45H_IMG_BEGIN:
        c->cmd = R45H_CMD_FLASH_BEGIN;
        c->arg0 = 0u;                                          /* never allow a downgrade from the host */
        c->arg1 = h->img.slot;
        c->plen = R45H_IMG_HDR_BYTES + 1u;
        c->pl[0] = R45H_IMG_HDR_BYTES;                          /* payload[0] = data length, as for every command that carries data */
        memcpy(c->pl + 1, h->img.blob, R45H_IMG_HDR_BYTES);
        return true;
    case R45H_IMG_DATA: {
        const uint32_t total = h->img.len - R45H_IMG_HDR_BYTES;
        uint32_t n = total - h->img.off;
        if (n > R45H_PAYLOAD_MAX) {
            n = R45H_PAYLOAD_MAX;
        }
        c->cmd = R45H_CMD_FLASH_DATA;
        c->arg0 = h->img.seq;
        c->arg1 = h->img.off;
        c->plen = (uint8_t)(n + 1u);
        c->pl[0] = (uint8_t)n;
        memcpy(c->pl + 1, h->img.blob + R45H_IMG_HDR_BYTES + h->img.off, n);
        return true;
    }
    case R45H_IMG_COMMIT:
        c->cmd = R45H_CMD_FLASH_COMMIT;
        return true;
    case R45H_IMG_RESET:
        c->cmd = R45H_CMD_LOCAL_RESET;
        return true;
    case R45H_IMG_VERIFY: {
        if (h->sens.boot_count != h->img.boot_at_start && h->sens.have_status && h->pc.verify_status) {
            if (h->sens.image_version == h->img.version) {
                /* the new image runs, but only as a try-before-you-buy image: it keeps its place only if it confirms itself (60 s of healthy science) */
                h->img.state = R45H_IMG_SETTLE;
                h->img.boot_new = h->sens.boot_count;
                h->img.status_at_settle = h->sens.status_count;
                h->img.settle_deadline_us = now + MS(180000u);
                h->need_status = true;
                hlog(h, "IMG RUNNING v=%08lx try-before-you-buy", (unsigned long)h->img.version);
            } else {
                img_fail(h, "rebooted into the old image (rollback or no switch)");
            }
            return false;
        }
        if (now >= h->img.verify_deadline_us) {
            img_fail(h, "no reboot into the new image in time");
        } else if (!h->need_status && (int64_t)(now - h->status_asked_us) > (int64_t)MS(3000)) {
            h->need_status = true;
        }
        return false;
    }
    case R45H_IMG_SETTLE: {
        if (h->sens.have_status) {
            if (h->sens.boot_count != h->img.boot_new || h->sens.image_version != h->img.version) {
                img_fail(h, "the new image did not survive its try-before-you-buy window (rebooted or rolled back)");
                return false;
            }
            if (h->sens.status_count != h->img.status_at_settle && h->sens.uptime_s >= h->cfg.image_buy_wait_s) {
                h->img.state = R45H_IMG_DONE;
                h->st.img_ok++;
                hlog(h, "IMG OK v=%08lx booted and confirmed", (unsigned long)h->img.version);
                return false;
            }
        }
        if (now >= h->img.settle_deadline_us) {
            img_fail(h, "the new image never reached its confirmation uptime");
        } else if (!h->need_status && (int64_t)(now - h->status_asked_us) > (int64_t)MS(3000)) {
            h->need_status = true;
        }
        return false;
    }
    default:
        return false;
    }
}

static void img_cmd_done(r45h_t *h, uint64_t now, uint8_t res)
{
    switch (h->cmd.c.cmd) {
    case R45H_CMD_FLASH_BEGIN:
        if (res == R45H_ACK_OK) {
            h->img.state = R45H_IMG_DATA;
            h->img.off = 0;
            h->img.seq = 0;
        } else if (res == R45H_ACK_REFUSED) {
            h->st.img_refused++;
            img_fail(h, "sensor refused FLASH_BEGIN (downgrade/stale)");
        } else if (res == R45H_ACK_BUSY && h->img.restarts < 2u) {
            h->img.restarts++;
            h->img.state = R45H_IMG_BEGIN;                    /* a session was open: BEGIN again is BUSY; abort first */
            r45h_command(h, R45H_CMD_FLASH_ABORT, 0, 0, NULL, 0);
        } else {
            img_fail(h, "FLASH_BEGIN failed");
        }
        break;
    case R45H_CMD_FLASH_DATA:
        if (res == R45H_ACK_OK) {
            h->img.off += h->cmd.c.pl[0];
            h->img.seq++;
            if (h->img.off >= h->img.len - R45H_IMG_HDR_BYTES) {
                h->img.state = R45H_IMG_COMMIT;
            }
        } else if (h->img.restarts < 2u) {
            h->img.restarts++;
            h->img.state = R45H_IMG_BEGIN;
            hlog(h, "IMG RESTART data res=%u n=%u", (unsigned)res, (unsigned)h->img.restarts);
            r45h_command(h, R45H_CMD_FLASH_ABORT, 0, 0, NULL, 0);
        } else {
            img_fail(h, "FLASH_DATA failed");
        }
        break;
    case R45H_CMD_FLASH_COMMIT:
        if (res == R45H_ACK_OK) {
            h->img.state = R45H_IMG_RESET;
        } else {
            img_fail(h, res == R45H_ACK_BAD_CRC ? "sensor rejected the payload CRC" : "FLASH_COMMIT failed");
        }
        break;
    case R45H_CMD_LOCAL_RESET:
        h->img.state = R45H_IMG_VERIFY;                       /* the sensor reboots; a lost RESP is expected */
        h->img.verify_deadline_us = now + MS(120000u);
        h->guard_us = now;
        h->pc.verify_status = false;
        h->need_status = true;
        break;
    default:
        break;
    }
}

/* ================================================================================================ power cycle (B11) */
static void pc_log_start(r45h_t *h, uint64_t now, uint8_t reason)
{
    static const char *const names[] = {"NONE", "HB_MISSING", "HB_STALLED", "LINK_DEAD", "MODE_STUCK", "GROUND", "FAILED_BOOT", "LATCHUP"};
    hlog(h, "PC START reason=%s hb_age_ms=%lu mode=%u boots=%lu frames=%lu fails=%lu", names[reason < 8u ? reason : 0u],
         (unsigned long)((now - h->hb_last_us) / 1000u), (unsigned)h->sens.mode, (unsigned long)h->sens.boot_count,
         (unsigned long)h->sens.frames_total, (unsigned long)h->pc.fails);
    if (reason == R45H_PC_LATCHUP) {          /* the evidence goes to the dashboard before the power is cut */
        hlog(h, "LATCHUP load_ma=%lu.%lu rise_ma=%lu.%lu", (unsigned long)(h->sens.load_ma10 / 10u), (unsigned long)(h->sens.load_ma10 % 10u),
             (unsigned long)(h->sens.latch_rise_ma10 / 10u), (unsigned long)(h->sens.latch_rise_ma10 % 10u));
    }
}

static bool pc_allowed(r45h_t *h, uint64_t now)
{
    const uint32_t f = h->pc.fails < 3u ? h->pc.fails : 3u;
    if (h->pc.starts[0] != 0u || h->pc.starts[1] != 0u || h->pc.starts[2] != 0u) {
        uint64_t last = h->pc.starts[0];
        for (int i = 1; i < 3; i++) {
            if (h->pc.starts[i] > last) {
                last = h->pc.starts[i];
            }
        }
        if (now < last + MS(h->cfg.pc_gap_ms[f])) {
            return false;
        }
    }
    uint32_t used = 0;
    for (int i = 0; i < 3; i++) {
        if (h->pc.starts[i] != 0u && now - h->pc.starts[i] < MS(3600000u)) {
            used++;
        }
    }
    return used < h->cfg.pc_max_per_hour && used < 3u;
}

static void pc_start(r45h_t *h, uint64_t now, uint8_t reason)
{
    pc_log_start(h, now, reason);
    now = h->port.mono_us(h->port.ctx);              /* the hold is timed from the instant the pin goes high, not from the start of this poll */
    h->pc.reason = reason;
    h->pc.pending_reason = R45H_PC_REASON_NONE;
    h->pc.state = R45H_PC_HOLD;
    h->pc.start_us = now;
    h->pc.hold_end_us = now + MS(h->cfg.pc_hold_ms);
    h->pc.pre_boot_count = h->sens.boot_count;
    h->pc.pre_boot_valid = h->sens.have_status;
    h->pc.hb_gap_us = now - h->hb_last_us;
    /* cancel anything in flight: the sensor is about to lose power */
    h->cmd.active = false;
    h->cmd.sent = false;
    for (int i = 0; i < 3; i++) {
        if (h->pc.starts[i] == 0u) {
            h->pc.starts[i] = now;
            goto stored;
        }
    }
    {
        int oldest = 0;
        for (int i = 1; i < 3; i++) {
            if (h->pc.starts[i] < h->pc.starts[oldest]) {
                oldest = i;
            }
        }
        h->pc.starts[oldest] = now;
    }
stored:
    h->st.pc_cycles++;
    if (h->port.bus_idle != NULL) {
        h->port.bus_idle(h->port.ctx, true);
    }
    h->bus_idle = true;
    h->port.rst_level(h->port.ctx, true);
}

static void pc_request(r45h_t *h, uint64_t now, uint8_t reason)
{
    if (h->pc.state != R45H_PC_IDLE) {
        return;
    }
    if (pc_allowed(h, now)) {
        pc_start(h, now, reason);
    } else {
        h->pc.pending_reason = reason;
        if (h->pc.held_log_us == 0u || now - h->pc.held_log_us >= MS(h->pc.held_log_gap_ms)) {
            h->pc.held_log_us = now;
            h->pc.held_log_gap_ms = h->pc.held_log_gap_ms == 0u ? 60000u : (h->pc.held_log_gap_ms < 21600000u ? h->pc.held_log_gap_ms * 2u : 21600000u);   /* 1 min, doubling to 6 h */
            h->st.pc_held_off++;
            hlog(h, "PC HELD_OFF reason=%u fails=%lu (cap %u/h, back-off)", (unsigned)reason, (unsigned long)h->pc.fails, (unsigned)h->cfg.pc_max_per_hour);
        }
    }
}

bool r45h_request_power_cycle(r45h_t *h)
{
    h->pc.pending_reason = R45H_PC_GROUND;
    return true;
}

static void pc_service(r45h_t *h, uint64_t now)
{
    switch (h->pc.state) {
    case R45H_PC_HOLD:
        if (now >= h->pc.hold_end_us) {
            h->port.rst_level(h->port.ctx, false);           /* released actively; the eFuse restarts the board 21-83 ms later */
            if (h->port.bus_idle != NULL) {
                h->port.bus_idle(h->port.ctx, false);
            }
            h->bus_idle = false;
            h->pc.state = R45H_PC_BOOTWAIT;
            h->pc.bootwait_end_us = now + MS(h->cfg.pc_boot_wait_ms);
            h->guard_us = now;
            h->hb_seen_since_guard = false;
            h->hb_frames_valid = false;
            h->hb_last_us = now;
            link_reset(h, true);
            h->ack_valid = false;
            r45h_seq_flush(h);
            h->seq_have = false;
            h->sens.mode_valid = false;
            h->pc.verify_status = false;
            h->sens.table_id_valid = false;
            h->last_valid_us = 0;
            h->next_txn_us = now + MS(100);
        }
        break;
    case R45H_PC_BOOTWAIT:
        if (h->hb_seen_since_guard && !h->need_status && h->pc.verify_status) {
            const bool por = h->sens.reset_cause == R45H_RC_POR || h->sens.reset_cause == R45H_RC_BROWNOUT;
            const bool newboot = !h->pc.pre_boot_valid || h->sens.boot_count != h->pc.pre_boot_count;
            h->pc.state = R45H_PC_IDLE;
            h->pc.fails = 0;
            h->st.pc_ok++;
            if (!por || !newboot) {
                h->st.pc_no_por++;
                hlog(h, "PC NO_POR cause=%u boots=%lu->%lu (recovered, but the power was not cut?)", (unsigned)h->sens.reset_cause,
                     (unsigned long)h->pc.pre_boot_count, (unsigned long)h->sens.boot_count);
            } else {
                hlog(h, "PC OK cause=%u boots=%lu->%lu rec_ms=%lu hold_ms=%lu", (unsigned)h->sens.reset_cause, (unsigned long)h->pc.pre_boot_count,
                     (unsigned long)h->sens.boot_count, (unsigned long)((now - h->pc.start_us) / 1000u), (unsigned long)h->cfg.pc_hold_ms);
            }
            h->ts.burst_left = h->cfg.sync_burst_n;
            h->ts.next_us = now;
            h->tbl.recheck = true;
        } else if (h->hb_seen_since_guard && !h->need_status && !h->pc.verify_status) {
            h->need_status = true;
        } else if (now >= h->pc.bootwait_end_us) {
            h->pc.state = R45H_PC_IDLE;
            h->pc.fails++;
            h->st.pc_fail++;
            hlog(h, "PC FAIL n=%lu: no heartbeat %lu ms after the release", (unsigned long)h->pc.fails, (unsigned long)h->cfg.pc_boot_wait_ms);
            h->guard_us = now;
        }
        break;
    default:
        break;
    }
}

static void liveness(r45h_t *h, uint64_t now)
{
    if (h->pc.state != R45H_PC_IDLE) {
        return;
    }
    if (h->pc.pending_reason != R45H_PC_REASON_NONE) {
        pc_request(h, now, h->pc.pending_reason);
        if (h->pc.state != R45H_PC_IDLE) {
            return;
        }
    }
    const uint64_t ref = h->hb_last_us > h->guard_us ? h->hb_last_us : h->guard_us;
    if (now - ref >= MS(h->cfg.hb_timeout_ms)) {
        uint8_t reason = R45H_PC_HB_MISSING;
        if (h->last_valid_us == 0u || now - h->last_valid_us >= h->cfg.quiet_after_us) {
            reason = R45H_PC_LINK_DEAD;               /* no CRC-valid frame for 2 s: the sensor (or the wiring) is dead, not just quiet */
        } else if (h->hb_stall_count > 0u) {
            reason = R45H_PC_HB_STALLED;
        }
        pc_request(h, now, reason);
        return;
    }
    /* alive heartbeat but the sensor is not in SCIENCE for a long time */
    if (h->sens.mode_valid && h->sens.mode != R45H_MODE_SCIENCE && h->img.state != R45H_IMG_VERIFY) {
        const uint64_t el = now - h->mode_since_us;
        if (el >= MS(h->cfg.mode_stuck_ms)) {
            pc_request(h, now, R45H_PC_MODE_STUCK);
        }
    }
}

/* ================================================================================================ command selection and transactions */
static bool opq_pop(r45h_t *h, r45h_cmdspec_t *c)
{
    if (h->opq_n == 0u) {
        return false;
    }
    *c = h->opq[0];
    for (uint8_t i = 1; i < h->opq_n; i++) {
        h->opq[i - 1u] = h->opq[i];
    }
    h->opq_n--;
    return true;
}

bool r45h_command(r45h_t *h, uint8_t cmd, uint32_t arg0, uint32_t arg1, const uint8_t *payload, size_t n)
{
    if (h->opq_n >= R45H_OPQ || n > R45H_PAYLOAD_MAX) {
        return false;
    }
    if (cmd == R45H_CMD_NOP || cmd == R45H_CMD_TIME_SYNC || cmd == R45H_CMD_TABLE_LOAD || cmd == R45H_CMD_TABLE_COMMIT || cmd == R45H_CMD_FLASH_BEGIN ||
        cmd == R45H_CMD_FLASH_DATA || cmd == R45H_CMD_FLASH_COMMIT) {
        return false;                                        /* owned by the time-sync / table / image jobs */
    }
    r45h_cmdspec_t *c = &h->opq[h->opq_n++];
    memset(c, 0, sizeof *c);
    c->cmd = cmd;
    c->arg0 = arg0;
    c->arg1 = arg1;
    c->src = SRC_OP;
    if (n != 0u && payload != NULL) {
        c->pl[0] = (uint8_t)n;
        memcpy(c->pl + 1, payload, n);
        c->plen = (uint8_t)(n + 1u);
    }
    return true;
}

static bool sensor_healthy(const r45h_t *h)
{
    return h->hb_seen_since_guard && h->pc.state != R45H_PC_HOLD;
}

static bool pick_command(r45h_t *h, uint64_t now, r45h_cmdspec_t *c)
{
    memset(c, 0, sizeof *c);
    if (h->pc.state == R45H_PC_HOLD) {
        return false;
    }
    if (h->need_status && sensor_healthy(h) && (int64_t)(now - h->status_asked_us) >= (int64_t)MS(200)) {
        h->need_status = false;
        h->status_asked_us = now;
        c->cmd = R45H_CMD_GET_STATUS;
        c->src = SRC_STATUS;
        return true;
    }
    if (!sensor_healthy(h)) {
        return false;
    }
    if (opq_pop(h, c)) {
        return true;
    }
    if (now >= h->ts.next_us) {
        c->cmd = R45H_CMD_TIME_SYNC;
        c->src = SRC_SYNC;
        return true;
    }
    /* sensor not in SCIENCE for a minute: clear faults / leave SAFE once per two minutes (the escalation to a power cycle is in liveness()) */
    if (h->sens.mode_valid && h->sens.mode != R45H_MODE_SCIENCE && h->img.state != R45H_IMG_VERIFY && now - h->mode_since_us >= MS(60000) &&
        (h->mode_action_us == 0u || now - h->mode_action_us >= MS(120000))) {
        h->mode_action_us = now;
        hlog(h, "MODE stuck mode=%u: CLEAR_FAULTS%s", (unsigned)h->sens.mode, h->sens.mode == R45H_MODE_SAFE ? " + SET_MODE 4" : "");
        if (h->sens.mode == R45H_MODE_SAFE) {
            r45h_command(h, R45H_CMD_SET_MODE, 4, 0, NULL, 0);
        }
        c->cmd = R45H_CMD_CLEAR_FAULTS;
        c->src = SRC_AUTO;
        return true;
    }
    if (tbl_next(h, now, c)) {
        return true;
    }
    if (img_next(h, now, c)) {
        return true;
    }
    return false;
}

static void transact(r45h_t *h, uint64_t now)
{
    /* A command's RESP frame has priority over telemetry in the sensor's arming logic, so back-to-back commands would starve the telemetry (and the
     * heartbeat) completely: a stream of 200 FLASH_DATA left no RATE packet for 4.5 s and tripped the 5 s rule. After every command the host lets
     * cmd_idle_txns plain transactions pass (they carry the ACKs and let one telemetry frame through). */
    if (!h->cmd.active && h->idle_txns >= h->cfg.cmd_idle_txns && now >= h->cmd_gap_until_us) {
        r45h_cmdspec_t c;
        if (pick_command(h, now, &c)) {
            cmd_begin(h, &c);
        }
    }
    bool send_cmd = false;
    if (h->cmd.active) {
        if (!h->cmd.sent) {
            send_cmd = true;
        } else if (now - h->cmd.last_us >= MS(h->cmd.timeout_ms) && h->cmd.txn_since >= 3u) {
            if (h->cmd.tries >= h->cfg.cmd_tries) {
                if (h->to_log_us == 0u || h->to_log_op != h->cmd.c.cmd || now - h->to_log_us >= MS(60000)) {    /* a sensor that answers no command must not flood the log */
                    h->to_log_us = now;
                    h->to_log_op = h->cmd.c.cmd;
                    hlog(h, "CMD op=%02x TIMEOUT after %u tries (further timeouts suppressed for 60 s)", (unsigned)h->cmd.c.cmd, (unsigned)h->cmd.tries);
                }
                cmd_finish(h, now, R45H_ACK_NONE, NULL, 0);
            } else {
                send_cmd = true;
                h->st.cmd_resends++;
                if (h->cmd.tries >= 2u && is_idempotent(h->cmd.c.cmd)) {
                    /* the sensor's last HSEQ may equal ours after a host restart (it would answer a duplicate silently): a harmless command takes a fresh one */
                    h->hseq_next = (uint8_t)(h->hseq_next + 1u);
                    h->cmd.hseq = h->hseq_next;
                }
            }
        }
    }
    uint8_t mosi[R45H_LINK_BYTES], miso[R45H_LINK_BYTES];
    if (!h->cmd.active && h->idle_txns < 255u) {
        h->idle_txns++;
    }
    if (send_cmd) {
        r45h_mosi_build_f(mosi, h->cmd.hseq, h->cmd.c.cmd, h->ack_valid, h->pipe, h->ack_lseq, h->cmd.c.arg0, h->cmd.c.arg1, h->cmd.c.pl, h->cmd.c.plen);
        h->cmd.sent = true;
        h->cmd.last_us = now;
        h->cmd.tries++;
        h->cmd.txn_since = 0;
        h->st.cmds_sent++;
        h->align_next = (h->cmd.c.cmd == R45H_CMD_TIME_SYNC);     /* the stamp of a time-sync frame is placed on a millisecond edge by the port (r45h_align_us) */
    } else {
        r45h_mosi_build_f(mosi, h->cmd.active ? h->cmd.hseq : h->hseq_last, R45H_CMD_NOP, h->ack_valid, h->pipe, h->ack_lseq, 0, 0, NULL, 0);
        if (h->cmd.active) {
            h->cmd.txn_since++;
        }
    }
    if (!send_cmd) {
        h->align_next = false;
    }
    memset(miso, 0, sizeof miso);
    const uint64_t silent = h->last_valid_us != 0u ? now - h->last_valid_us : now - h->t0_us;
    const bool deep = silent >= h->cfg.dead_after_us;
    if (deep && h->port.bus_idle != NULL) {
        h->port.bus_idle(h->port.ctx, false);
    }
    const bool okx = h->port.xfer(h->port.ctx, h, mosi, miso);
    if (deep && h->port.bus_idle != NULL) {
        h->port.bus_idle(h->port.ctx, true);
    }
    h->st.txns++;
    if (!okx) {
        h->st.bus_errors++;
    } else {
        uint8_t a, b, c2, d, e, f, g;
        const uint8_t *pl;
        const int r = r45h_miso_parse(miso, &a, &b, &c2, &d, &e, &f, &pl, &g);
        if (r == 0) {
            h->st.rx_valid++;
            h->consec_bad = 0;
            h->last_valid_us = now;
            rx_valid_frame(h, now, miso);
        } else {
            if (r == 1) {
                bool blank = true;
                for (int i = 0; i < 16 && blank; i++) {
                    blank = (miso[i] == 0xFFu) || (miso[i] == 0x00u);
                }
                if (blank) {
                    h->st.rx_blank++;
                }
            } else if (r == 2) {
                h->st.rx_bad_crc++;
            } else {
                h->st.rx_bad_ver++;
            }
            if (h->consec_bad < 255u) {
                h->consec_bad++;
            }
            h->need_fast = h->need_fast && (h->consec_bad < 8u);
        }
    }
    /* next transaction */
    uint64_t gap = h->cfg.poll_idle_us;
    const uint64_t sil2 = h->last_valid_us != 0u ? now - h->last_valid_us : now - h->t0_us;
    if (sil2 >= h->cfg.dead_after_us) {
        gap = h->cfg.poll_dead_us;
    } else if (sil2 >= h->cfg.quiet_after_us) {
        gap = h->cfg.poll_quiet_us;
    } else if (h->need_fast || h->cmd.active || (h->port.drdy != NULL && h->port.drdy(h->port.ctx))) {
        gap = h->cfg.poll_fast_us;
    }
    if (gap < h->cfg.txn_min_gap_us) {
        gap = h->cfg.txn_min_gap_us;
    }
    h->next_txn_us = now + gap;
}

/* ================================================================================================ init and poll */
void r45h_init(r45h_t *h, const r45h_port_t *port, const r45h_cfg_t *cfg)
{
    memset(h, 0, sizeof(*h));
    h->port = *port;
    h->cfg = *cfg;
    if (h->cfg.sclk_hz > R45H_SCLK_MAX_HZ) {
        h->cfg.sclk_hz = R45H_SCLK_MAX_HZ;           /* v4.7: the input dividers set the limit, not the host */
    }
    if (h->cfg.stamp_comp_us == 0u) {
        h->cfg.stamp_comp_us = r45h_comp_us(h->cfg.sclk_hz);
    }
    const uint64_t now = h->port.mono_us(h->port.ctx);
    h->t0_us = now;
    h->last_poll_us = now;
    h->next_txn_us = now;
    h->guard_us = now;
    h->hb_last_us = now;
    h->dl_last_us = now;
    h->dl_tokens_x1000 = (int32_t)(h->cfg.dl_burst * 1000u);
    h->ref_off_us = (int64_t)h->port.host_us(h->port.ctx) - (int64_t)now;
    h->hseq_next = (uint8_t)((now / 1000u) ^ (now >> 17));
    h->hseq_last = h->hseq_next;
    link_reset(h, true);
    h->idle_txns = 255u;
    h->need_status = true;                        /* learn boot count, table CRC, image version as soon as the first heartbeat shows the sensor is up */
    h->ts.burst_left = h->cfg.sync_burst_n;       /* after a host (re)start the sensor's 8-pair window may hold another timeline: flush it */
    h->ts.next_us = now;
    if (h->port.rst_level != NULL) {
        h->port.rst_level(h->port.ctx, false);       /* HOST_RST low from host boot (H-4) */
    }
    hlog(h, "HOST START fw_layout=%u hb_timeout_ms=%lu host_ms=%lu", (unsigned)R45H_LAYOUT, (unsigned long)h->cfg.hb_timeout_ms,
         (unsigned long)(h->port.host_us(h->port.ctx) / 1000u));
}

void r45h_poll(r45h_t *h)
{
    const uint64_t now = h->port.mono_us(h->port.ctx);
    if (now - h->last_poll_us > h->cfg.host_pause_us) {
        /* this host did not run for a while (long block elsewhere in the sketch, MicroLab pause): the silence is OUR doing, not the sensor's */
        h->st.host_pauses++;
        h->guard_us = now;
        h->hb_last_us = now;
        hlog(h, "HOST PAUSE %lu ms: silence clocks restarted", (unsigned long)((now - h->last_poll_us) / 1000u));
    } else if (now - h->last_poll_us > 200000u) {
        h->st.poll_late++;
    }
    h->last_poll_us = now;
    jump_detect(h, now);
    if (now - h->tm_last_us >= MS(600000u)) {
        h->tm_last_us = now;           /* time-mapping line for the ground: absolute (host) time = continuous time sent to the sensor + step_ms */
        hlog(h, "TM host_ms=%lu step_ms=%ld", (unsigned long)(h->port.host_us(h->port.ctx) / 1000u), (long)(h->step_total_us / 1000));
    }
    pc_service(h, now);
    img_hash_step(h);
    if (h->bp_active && now - h->bp_since_us < MS(h->cfg.bp_shed_after_ms)) {
        h->guard_us = now;                           /* our own buffer is refusing the sensor's frames: no heartbeat can arrive, not the sensor's fault */
        h->hb_last_us = now;
    }
    if (h->port.resend_req != NULL && h->rx.slot != NULL) {
        uint32_t rf, rt;
        if (h->port.resend_req(h->port.ctx, &rf, &rt)) {
            (void)r45h_request_resend(h, rf, rt);
        }
    }
    dl_service(h, now);
    seq_age(h, now);
    if (h->pc.state != R45H_PC_HOLD && now >= h->next_txn_us) {
        transact(h, now);
    }
    liveness(h, now);
    if (h->ring_n > h->st.ring_hwm) {
        h->st.ring_hwm = h->ring_n;
    }
}

const r45h_stats_t *r45h_stats(const r45h_t *h) { return &h->st; }
