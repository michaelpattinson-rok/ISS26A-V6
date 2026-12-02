/* r45h.h -- MicroLab-side host program for the R45 sensor (fw_v4p5 / v4.4+ pipelined link by default, v4.2 legacy fallback; stream layout 5, link protocol 2).
 *
 * What this is: the code that runs on the Quest MicroLab Experiment Processor (RP2354A, Arduino ISS300 core) and talks to the sensor
 * board over J5001 (SPI mode 3, 128-byte frames, DRDY, HOST_RST). Portable C11, no malloc, no libc beyond string.h/stdio.h
 * (vsnprintf), no blocking: r45h_poll() does at most ONE 128-byte transaction (about 1.1 ms at 1 MHz) per call plus bounded work
 * (<= 4 KB of CRC, <= 4 downlink lines). Everything platform specific is behind r45h_port_t.
 *
 * Link facts this code is built on (read from fw_v4p2 core/src/r45_pkt.c, r45_app.c, r45_sys.c; tests/test_host.c checks them against
 * the unmodified firmware core):
 *  - The board is a stop-and-wait SPI slave. The frame clocked out in transaction k was armed at the CS rise of transaction k-1.
 *    A telemetry/RESP frame (FTYPE 1 / 0x10) is repeated until MOSI carries HFLAG_ACK with its LSEQ. The board compares the ACK
 *    with the frame clocked out in THE SAME transaction, so a host that acknowledges only frames it has already received
 *    (the only safe thing) sees every frame twice: the second copy is a duplicate to be dropped (same LSEQ, same packet CRC).
 *    This costs two transactions per packet: 16 lines/s need >= 32 transactions/s, the cap is 100/s (CS idle >= 50 us, host
 *    spacing >= 10 ms). See RESULT.md change request CR-1.
 *  - host_v4p4 (lane W346): firmware v4.4+ offers a PIPELINED ACK (MOSI HFLAGS bit 2 = "my ack_lseq belongs to the frame I received in the
 *    PREVIOUS transaction"): one transaction per packet. It is the DEFAULT here (cfg.link_mode = R45H_LINK_AUTO). The price: a frame that
 *    was lost is resent AFTER its successor, so (a) duplicates are recognised by a 16-entry (lseq, CRC) window, copies are acknowledged too,
 *    and (b) packets reach the dashboard slightly out of order; the host's sequence tracker and the ground decoder (ground/r45_lines.py)
 *    are order tolerant. AUTO falls back to the v4.2 legacy rule (bit 2 not set) when STATUS reports firmware < 4.4.0, or when the sensor
 *    does not honour the bit (copies make up >= 40 % of the frames over a window of 32).
 *  - A command executes once per HSEQ. Its result is carried ONLY by the RESP frame with the same HSEQ (the ACK_RESULT byte of
 *    idle/telemetry frames is OK by construction). The host therefore keeps ONE command outstanding, sends it once, waits for the
 *    RESP, and re-sends the SAME MOSI (same HSEQ) on a timeout: never a new HSEQ for a retry (FLASH_DATA / TABLE_LOAD are not
 *    idempotent under a new HSEQ).
 *  - The heartbeat (B11) is the RATE packet (type 3), one per second, whose frames_total advances only while the acquisition runs.
 *    It is produced only when the host transacts (the packet scheduler runs at CS rise), so the host must poll >= 1/s; it polls at
 *    50 Hz.
 */
#ifndef R45H_H
#define R45H_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "r45h_tbl.h"

#ifdef __cplusplus
extern "C" {
#endif

/* ------------------------------------------------------------------------------------------------ protocol constants */
#define R45H_LINK_BYTES 128u
#define R45H_PKT_MAX 93u
#define R45H_PKT_HDR 11u
#define R45H_LAYOUT 5u
#define R45H_PROTO_VER 2u
#define R45H_PAYLOAD_MAX 100u            /* command data bytes per frame (payload[0] = length, 102 bytes in the frame) */

enum { R45H_PT_EVENT = 1, R45H_PT_HK = 2, R45H_PT_RATE = 3, R45H_PT_SYNC = 4, R45H_PT_STATUS = 5, R45H_PT_HIST = 6, R45H_PT_LIVE = 7 };   /* v4.20: LIVE-time packet (type 7) -> topic L */
enum { R45H_FT_IDLE = 0, R45H_FT_TLM = 1, R45H_FT_RESP = 0x10 };
enum { R45H_ACK_OK = 0, R45H_ACK_BAD_CRC = 1, R45H_ACK_BAD_CMD = 2, R45H_ACK_BAD_ARG = 3, R45H_ACK_BUSY = 4, R45H_ACK_REFUSED = 6,
       R45H_ACK_BAD_VERSION = 7, R45H_ACK_NONE = 0xFF /* host-side: no result (timeout/abort) */ };
enum {
    R45H_CMD_NOP = 0x00, R45H_CMD_GET_STATUS = 0x01, R45H_CMD_SET_MODE = 0x02, R45H_CMD_SET_PARAM = 0x04, R45H_CMD_CAL_NOW = 0x06,
    R45H_CMD_TABLE_LOAD = 0x09, R45H_CMD_TABLE_COMMIT = 0x0A, R45H_CMD_CLEAR_FAULTS = 0x0B, R45H_CMD_LOCAL_RESET = 0x0C,
    R45H_CMD_TIME_SYNC = 0x0E, R45H_CMD_TABLE_REVERT = 0x0F, R45H_CMD_FLASH_BEGIN = 0x12, R45H_CMD_FLASH_DATA = 0x13,
    R45H_CMD_FLASH_COMMIT = 0x14, R45H_CMD_FLASH_ABORT = 0x15
};
enum { R45H_MODE_BOOT = 0, R45H_MODE_ADC_INIT = 1, R45H_MODE_BIAS_WAIT = 2, R45H_MODE_SCIENCE = 4, R45H_MODE_SAFE = 5 };
enum { R45H_RC_UNKNOWN = 0, R45H_RC_POR = 1, R45H_RC_RUN_PIN = 2, R45H_RC_WATCHDOG = 3, R45H_RC_BROWNOUT = 4, R45H_RC_SOFT = 5, R45H_RC_DEBUG = 6 };
#define R45H_IMG_HDR_BYTES 40u
#define R45H_IMG_MAGIC 0x52344950u
#define R45H_IMG_SLOT_PAYLOAD_MAX (640u * 1024u)       /* container v2 (fw 4.6): the image starts at slot offset 0, the whole slot is available */

/* ------------------------------------------------------------------------------------------------ port (platform hooks) */
struct r45h_s;
typedef struct {
    void *ctx;
    /* One full-duplex 128-byte transaction (SPI mode 3, MSB first, CS software on GPIO5): sample the host clock, wait r45h_align_us()
     * microseconds (busy wait, <= 1 ms, only for TIME_SYNC frames: puts the 1 ms stamp resolution error at ~0), then with interrupts
     * masked re-sample and call r45h_stamp(h, mosi, host_us) (writes HOST_TIME_MS and recomputes the frame CRC), lower CS, wait >= 2 us, clock
     * 128 bytes, wait >= 1 us, raise CS, wait >= 50 us (CS idle). Returns false on a bus error. Bounded (<= 2 ms at 1 MHz). */
    bool (*xfer)(void *ctx, struct r45h_s *h, uint8_t *mosi, uint8_t *miso);
    bool (*drdy)(void *ctx);                      /* GPIO11 (advisory); NULL = not available */
    /* HOST_RST (GPIO13): high = hold the sensor in power-off through Q9180 -> eFuse EN; low = run. Driven actively both ways. */
    void (*rst_level)(void *ctx, bool high);
    void (*bus_idle)(void *ctx, bool idle);       /* optional: SCLK/MOSI/CS high-Z with pull-down while the sensor is unpowered */
    uint64_t (*mono_us)(void *ctx);               /* monotonic microseconds, never steps (millis()/micros()) */
    uint64_t (*host_us)(void *ctx);               /* the clock the records are aligned to (RTC/absolute if the platform has one); may step */
    /* One line to the Quest dashboard: topic char + text (<= 125 chars). false = no room (the host keeps the packet and stops
     * acknowledging the sensor when its own buffer is full, so nothing is lost until the bounded buffers fill). */
    bool (*emit)(void *ctx, char topic, const char *text, size_t len);
    void (*store)(void *ctx, char topic, const char *text, size_t len);   /* optional copy of every emitted line (microSD if the platform has it) */
    /* v4.9: optional ground-commanded resend (the dashboard's control topic): true = a NEW request "resend packets from..to" (to = 0xFFFFFFFF: up to the newest). Polled once per r45h_poll(). */
    bool (*resend_req)(void *ctx, uint32_t *from, uint32_t *to);
} r45h_port_t;

/* v4.7: R8026/R8063 and R8027/R8064 (4.7 k + 4.7 k) bring the 3.3-3.6 V host levels to 1.65-1.8 V at the sensor pads; with the pad and trace capacitance that is tau = 28 ns (12 pF) to 47 ns
 * (20 pF). tools/divider_rc.py: the SPI slave still sees a clean clock up to 3.2 MHz at 20 pF; 2 MHz keeps 1.6x on top. */
#define R45H_SCLK_MAX_HZ 2000000u

/* ------------------------------------------------------------------------------------------------ configuration */
typedef struct {
    uint32_t sclk_hz;                 /* 1,000,000; clamped to R45H_SCLK_MAX_HZ (2 MHz: the MOSI / SCLK dividers into the 1.8 V pads, tools/divider_rc.py) */
    uint32_t txn_min_gap_us;          /* 10,000: <= 100 transactions/s (HOST-INTERFACE H-3) */
    uint32_t poll_fast_us;            /* 10,000 while a frame needs its ACK / a command is outstanding */
    uint32_t poll_idle_us;            /* 20,000 in normal operation: the packet scheduler runs at CS rise, 2 transactions per packet at 16 lines/s need >= 32/s */
    uint32_t poll_quiet_us;           /* 250,000 when no valid frame for quiet_after_us */
    uint32_t poll_dead_us;            /* 1,000,000 after dead_after_us of silence (bus lines high-Z between polls) */
    uint32_t quiet_after_us, dead_after_us;
    /* B11 */
    uint32_t hb_timeout_ms;           /* 5000: no heartbeat (RATE with advancing frames_total) -> power cycle */
    uint32_t pc_hold_ms;              /* 1500: HOST_RST high (>= 1000 covers the 277 ms analytic trip bound + >= 1 s off time) */
    uint32_t pc_boot_wait_ms;         /* 8000 after release: first heartbeat is 1 s after boot, bias settle 4.2 s */
    uint32_t pc_max_per_hour;         /* 3 */
    uint32_t pc_gap_ms[4];            /* minimum spacing after 0,1,2,>=3 consecutive failed recoveries: 0 / 60 s / 300 s / 1200 s */
    uint8_t polymer_expect[4];        /* v4.7: coupon the operator expects on each head (1 OPEN, 2 PP, 3 HDPE, 4 Spectrum; all 0 = no expectation); a differing map in the housekeeping stream is logged `MAP MISMATCH` */
    uint32_t mode_stuck_ms;           /* 300,000 not in SCIENCE with a live heartbeat -> CLEAR_FAULTS/SET_MODE after 60 s, power cycle at this time */
    uint32_t host_pause_us;           /* 1,000,000 without poll() = the HOST was paused: restart the silence clocks (no power cycle on resume) */
    /* time */
    uint32_t sync_period_ms;          /* 10,000 */
    uint32_t sync_burst_n, sync_burst_gap_ms;   /* 8 syncs 1,100 ms apart after host start / sensor boot / time jump flush */
    uint32_t jump_thresh_us;          /* 20,000: host clock step detector (host_us - mono_us) */
    uint32_t stamp_comp_us;           /* added to the host stamp: 2 us CS lead + frame time + 1 us lag, default from sclk_hz */
    /* commands */
    uint32_t cmd_timeout_ms;          /* 400: RESP expected (same HSEQ re-sent on expiry) */
    uint32_t cmd_timeout_flash_ms;    /* 3000 for commands that erase/program */
    uint8_t cmd_tries;                /* 6 */
    uint32_t flash_cmd_gap_ms;        /* 8: pause after FLASH_DATA / TABLE_LOAD (flash window of the board) */
    uint32_t flash_commit_gap_ms;     /* 400 after COMMIT/BEGIN */
    uint32_t cmd_idle_txns;           /* 3: plain transactions between two commands so telemetry (heartbeat) is not starved by RESP frames */
    /* downlink */
    uint32_t dl_lines_per_10s;        /* 190 (v4.9; was 180): Quest's queue takes 20 lines per flush, flushes are >= 1000 ms apart (1040 ms at a 40 ms loop) = 19.2 lines/s at most; the adapter paces to 18.9 */
    uint32_t dl_burst;                /* 4 */
    uint32_t bp_shed_after_ms;        /* 20,000: dashboard refuses for this long -> drop the oldest event/hist packets so the heartbeat can flow */
    /* tables / images */
    bool table_id_is_seq;             /* ground convention: table_id == seq, so STATUS.table_id shows the active seq (staleness pre-check) */
    uint32_t table_min_seq;           /* image.seq must exceed this (compiled-in floor: the newest seq ever committed) */
    uint32_t table_retry_gap_ms;      /* 60,000 between automatic re-uploads (max 5 per hour) */
    bool image_slot_reliable;         /* STATUS.image_slot is real (CR-2 done): refuse a target equal to the booted slot */
    uint32_t image_min_uptime_s;      /* 120: the running image must have been bought (60 s healthy) before it is replaced */
    uint32_t image_buy_wait_s;        /* 75 (v4.6): a new image is reported OK only after this much uptime in the new life (it buys itself at 60 s); a reboot before that = rolled back */
    /* link (host_v4p4) */
    uint8_t link_mode;                /* R45H_LINK_AUTO (default): pipelined, automatic fallback to legacy; R45H_LINK_LEGACY: v4.2 rule only; R45H_LINK_PIPELINED: forced, no fallback */
    uint32_t seq_hole_ms;             /* 500: a missing packet sequence number is counted as LOST only after this long without a (re)send (pipelined resends come within tens of ms) */
} r45h_cfg_t;
enum { R45H_LINK_AUTO = 0, R45H_LINK_LEGACY = 1, R45H_LINK_PIPELINED = 2 };
#define R45H_RXW_TXNS 200u                   /* a window entry expires after this many transactions. The sensor gives every transaction one new LSEQ (8 bits), so within 200 transactions no NEW frame can carry the LSEQ of an entry: only a copy matches. Older entries could be hit by a new packet that reuses the LSEQ after 256 frames and, once in ~65,000, its 16-bit CRC too (found by the 900 s test: one heartbeat dropped). */
#define R45H_FW_PIPELINED_MIN 0x00040400u   /* firmware 4.4.0: first version that honours HFLAGS bit 2 */
void r45h_cfg_defaults(r45h_cfg_t *c);

/* ------------------------------------------------------------------------------------------------ stats and events */
typedef struct {
    uint32_t txns, bus_errors, rx_valid, rx_bad_crc, rx_blank, rx_bad_ver;
    uint32_t pkts_new, pkts_dup, pkts_bad, pkts_layout_bad, pkts_shed, pkts_refused_full;
    uint32_t seq_gaps, seq_lost, seq_dups, seq_restarts;
    uint32_t heartbeats, hb_stalled;
    uint32_t cmds_sent, cmds_ok, cmds_failed, cmd_resends, resp_stale;
    uint32_t emitted, emit_fail, log_lines, log_lost;
    uint32_t boots_seen, pc_cycles, pc_ok, pc_fail, pc_held_off, pc_no_por, latch_flags;
    uint32_t syncs_ok, time_jumps, host_pauses, poll_late;
    uint32_t tbl_uploads, tbl_commits, tbl_refused, tbl_failed, tbl_up_to_date;
    uint32_t img_ok, img_failed, img_refused;
    uint32_t bp_events;                   /* back-pressure episodes (ring full) */
    uint32_t ring_hwm;
    uint32_t pkts_late;                   /* host_v4p4: packets that arrived after a later sequence number (a resent frame); they fill a hole, they are not gaps */
    uint32_t link_fallbacks;              /* host_v4p4: automatic switches pipelined -> legacy (old firmware, or bit 2 not honoured) */
    uint32_t seq_lost_final;              /* host_v4p4: packets finally counted lost (hole not filled within seq_hole_ms); seq_lost = this + the holes still open */
    uint32_t retx_stored, retx_requests, retx_req_dropped, retx_resent, retx_missing;   /* v4.9: retransmit ring (packets kept, requests, requests refused (queue full), lines resent, requested numbers not retained any more) */
} r45h_stats_t;

/* what the sensor last reported (STATUS packets, GET_STATUS responses, MISO header) */
typedef struct {
    bool have_status;
    uint32_t boot_count, fw_version, image_version, image_slot, table_id, table_crc, fault_bits, uptime_s;
    uint8_t mode, reset_cause, bias_state;
    bool mode_valid, time_valid, table_id_valid;
    uint32_t frames_total;
    uint8_t lflags;
    uint32_t load_ma10, latch_rise_ma10;   /* v4.7: 12 V load current and the rise at the last latch-up trip, 0.1 mA (HK packet, firmware >= 4.7) */
    uint8_t polymer[4];               /* v4.7: coupon per head as the sensor reports it (HK bytes 34..37; 0 = not assigned / not reported) */
    bool latch_flag;                  /* v4.7: the sensor's heartbeat says it tripped its latch-up detector */
    uint32_t status_count;            /* STATUS packets received (v4.6: the settle check needs an uptime that was reported AFTER the new image started) */
} r45h_sensor_t;

enum { R45H_PC_REASON_NONE = 0, R45H_PC_HB_MISSING = 1, R45H_PC_HB_STALLED = 2, R45H_PC_LINK_DEAD = 3, R45H_PC_MODE_STUCK = 4, R45H_PC_GROUND = 5, R45H_PC_FAILED_BOOT = 6, R45H_PC_LATCHUP = 7 };
enum { R45H_PC_IDLE = 0, R45H_PC_HOLD = 1, R45H_PC_BOOTWAIT = 2 };

/* table job */
enum { R45H_TBL_NONE = 0, R45H_TBL_CHECK = 1, R45H_TBL_UPLOAD = 2, R45H_TBL_COMMIT = 3, R45H_TBL_VERIFY = 4, R45H_TBL_OK = 5, R45H_TBL_FAILED = 6, R45H_TBL_STALE = 7 };
enum { R45H_TBLREG_OK = 0, R45H_TBLREG_SIZE = 1, R45H_TBLREG_MAGIC = 2, R45H_TBLREG_CRC = 3, R45H_TBLREG_RANGE = 4, R45H_TBLREG_STALE = 5 };
/* image job */
enum { R45H_IMG_NONE = 0, R45H_IMG_HASH = 1, R45H_IMG_WAIT = 2, R45H_IMG_BEGIN = 3, R45H_IMG_DATA = 4, R45H_IMG_COMMIT = 5, R45H_IMG_RESET = 6, R45H_IMG_VERIFY = 7, R45H_IMG_DONE = 8, R45H_IMG_FAILED = 9, R45H_IMG_SETTLE = 10 };
/* IMG_SETTLE (v4.6): the new image is running; it is only reported OK once it has survived its try-before-you-buy window (it confirms itself after 60 s of healthy science) */
enum { R45H_IMGREG_OK = 0, R45H_IMGREG_SIZE = 1, R45H_IMGREG_HDR = 2, R45H_IMGREG_CRC = 3, R45H_IMGREG_STALE = 4, R45H_IMGREG_SLOT = 5, R45H_IMGREG_BUSY = 6,
       R45H_IMGREG_DEF = 7 /* v4.6: the image bytes are not what the bootrom would boot / not TBYB-flagged / VERSION item != header version */ };

/* ------------------------------------------------------------------------------------------------ state (static, ~14 KB) */
/* v4.9: retransmit ring. Quest clears its line queue after the UART write with no acknowledgement (a line write() accepted can still vanish), so the host keeps the last N packets
 * it was given by the sensor (caller-provided memory, 95 bytes each; 2,048 slots = 194,560 bytes = 37 % of the 512 KB RAM) and re-sends a range on the ground's command, as lines whose topic is the
 * LOWER-CASE letter of the original (e k r t s g): same text, so the ground recognises a recovery copy by its topic and never mistakes it for a sensor restart. */
#define R45H_RETX_RQ 32u                                /* requests queued at once (a request covered by a queued one is dropped as a duplicate) */
typedef struct { uint8_t len, life; uint8_t data[R45H_PKT_MAX]; } r45h_retx_slot_t;
#define R45H_RING 96u
#define R45H_OPQ 4u
typedef struct { uint8_t cls, len; uint8_t data[R45H_PKT_MAX]; } r45h_slot_t;
typedef struct {
    uint8_t cmd, plen, src;
    uint32_t arg0, arg1;
    uint8_t pl[R45H_PAYLOAD_MAX + 2u];
} r45h_cmdspec_t;

typedef struct r45h_s {
    r45h_port_t port;
    r45h_cfg_t cfg;
    r45h_stats_t st;
    r45h_sensor_t sens;
    /* clocks */
    uint64_t t0_us, last_poll_us, next_txn_us;
    bool align_next;                       /* the frame about to be sent is a TIME_SYNC: the port waits (<= 1 ms) so the stamp lands on a millisecond edge */
    int64_t ref_off_us, step_total_us;      /* host_us - mono_us reference; sum of removed host clock steps */
    /* link */
    bool ack_valid;  uint8_t ack_lseq;      /* newest accepted telemetry/RESP frame (acknowledged in every MOSI until a newer one arrives) */
    bool have_rx;    uint8_t last_rx_lseq;  uint16_t last_rx_crc;
    uint8_t rxw_lseq[16]; uint16_t rxw_crc[16]; uint32_t rxw_txn[16]; uint8_t rxw_n, rxw_head;   /* dedupe window: the last 16 accepted frames, each valid for R45H_RXW_TXNS transactions only (see rxw_has) */
    bool pipe;                              /* HFLAGS bit 2 is set in the MOSI frames we send */
    uint16_t lk_new, lk_dup;                /* window of telemetry frames since the last link-mode decision */
    uint32_t link_fw;                       /* firmware version last seen in STATUS (0 = not seen yet) */
    uint64_t last_valid_us, last_frame_us;  /* mono time of the last CRC-valid MISO frame */
    uint8_t consec_bad;
    bool bus_idle;
    bool need_fast;
    /* sequence tracker */
    bool seq_have;  uint32_t seq_last;      /* seq_last = highest sequence number seen */
    uint32_t seq_mask;                      /* bit i = packet seq_last - i has arrived (i = 0..31); a 0 bit is an open hole */
    uint32_t seq_gaps_final;
    uint64_t seq_hole_us;                   /* mono time the newest hole opened */
    /* heartbeat / liveness */
    uint64_t hb_last_us, guard_us;           /* last accepted heartbeat; silence clocks restart at guard_us */
    bool hb_seen_since_guard;
    uint32_t hb_frames;  bool hb_frames_valid;
    uint32_t hb_stall_count;
    uint64_t mode_since_us;  uint8_t mode_prev;  uint64_t mode_action_us;
    /* downlink ring */
    r45h_slot_t ring[R45H_RING];
    uint32_t ring_head, ring_n;
    int32_t dl_tokens_x1000;  uint64_t dl_last_us;
    uint64_t bp_since_us;  bool bp_active;
    uint64_t gap_log_us;
    /* command engine */
    struct {
        bool active, sent;
        uint8_t hseq, tries, txn_since;
        r45h_cmdspec_t c;
        uint64_t first_us, last_us;
        uint32_t timeout_ms;
    } cmd;
    uint8_t hseq_next;  uint8_t hseq_last;
    uint64_t cmd_gap_until_us;
    uint8_t idle_txns, fail_status, fail_sync;
    uint64_t to_log_us;
    uint8_t to_log_op;
    uint64_t tm_last_us;
    bool res_ready;  uint8_t res_code;  uint8_t res_len;  uint8_t res[R45H_PKT_MAX];  uint8_t res_src, res_cmd;
    r45h_cmdspec_t opq[R45H_OPQ];  uint8_t opq_n;
    bool need_status;  uint64_t status_asked_us;
    /* power cycle */
    struct {
        uint8_t state, reason, pending_reason;
        uint64_t start_us, hold_end_us, bootwait_end_us, allowed_at_us, held_log_us;
        uint32_t held_log_gap_ms;
        uint64_t starts[3];
        uint32_t fails;                       /* consecutive failed recoveries */
        uint32_t pre_boot_count;  bool pre_boot_valid;
        uint64_t hb_gap_us;
        uint32_t hold_ms_used;
        bool verify_status;
    } pc;
    /* time sync */
    struct { uint64_t next_us; uint32_t burst_left; uint64_t last_ok_us; bool first_done; } ts;
    /* tables */
    struct {
        const uint8_t *image;  uint32_t image_crc, image_seq, image_id;
        uint8_t state;  uint8_t restarts;  uint32_t off;
        uint64_t last_try_us;  uint32_t tries_hour[5];  uint64_t hour_start_us;  uint8_t n_hour;
        bool recheck;
    } tbl;
    /* retransmit ring (v4.9) */
    struct {
        r45h_retx_slot_t *slot;
        uint32_t n, head, count, newest;
        uint8_t newest_life;
        bool have_newest;
        uint32_t rq_from[R45H_RETX_RQ], rq_to[R45H_RETX_RQ];
        uint8_t rq_n;
        bool act;                             /* a request is being served */
        uint32_t act_from, act_to, cursor, act_sent;
    } rx;
    /* images */
    struct {
        const uint8_t *blob;  uint32_t len, payload_crc, version, hash_off, crc_state;
        uint8_t state, slot, restarts;  uint32_t off, seq;
        uint64_t verify_deadline_us;  uint64_t armed_us;
        uint32_t boot_at_start, boot_new, status_at_settle;
        uint64_t settle_deadline_us;
        uint8_t def_reason;
        bool allow;
    } img;
} r45h_t;

/* ------------------------------------------------------------------------------------------------ API */
void r45h_init(r45h_t *h, const r45h_port_t *port, const r45h_cfg_t *cfg);
void r45h_poll(r45h_t *h);                                                   /* call from loop(); never blocks (one transaction at most) */
uint32_t r45h_align_us(const r45h_t *h, uint64_t host_us);                   /* port.xfer: microseconds to wait (0..999) before stamping a TIME_SYNC frame */
void r45h_stamp(r45h_t *h, uint8_t *mosi, uint64_t host_us);                 /* for port.xfer: HOST_TIME_MS + CRC (continuous host time, rounded) */
uint32_t r45h_comp_us(uint32_t sclk_hz);

/* operator commands (queue of 4; result in the log). Refused (false) when the queue is full or the command is a host-managed one. */
bool r45h_command(r45h_t *h, uint8_t cmd, uint32_t arg0, uint32_t arg1, const uint8_t *payload, size_t n);
bool r45h_request_power_cycle(r45h_t *h);                                   /* ground command: honours the hourly cap and the back-off */

/* Register the table the sensor must hold (compiled into the sketch). Checked completely first: size, magic/version, CRC-32, every
 * range of the firmware, and seq > cfg.table_min_seq. The host uploads it when STATUS shows another table CRC (after boot, after an SEU repair
 * failure, after a torn commit) and verifies by STATUS. The image must stay valid. */
int r45h_table_register(r45h_t *h, const uint8_t *image, size_t len);
int r45h_table_check(const uint8_t *image, size_t len, uint32_t min_seq);   /* R45H_TBLREG_* ; no state */
/* Arm one firmware image session (header + payload as produced by the ground: 40-byte sealed header, then payload). Refused unless
 * the header, the payload CRC-32 and the version (strictly newer than the sensor's image_version) check out. target_slot: the INACTIVE
 * slot (0 = A, 1 = B). The upload starts when the preconditions hold (sensor in SCIENCE, uptime >= image_min_uptime_s, no power cycle running). */
int r45h_image_arm(r45h_t *h, const uint8_t *blob, size_t len, uint8_t target_slot);
void r45h_image_abort(r45h_t *h);

/* v4.9 retransmit ring: call right after r45h_init() with caller-owned memory (n slots; NULL / 0 = feature off). A request is served in order, at LOWER priority than live data and within the
 * normal line budget, from the retained packets of the sensor's CURRENT life: from..to inclusive (to = 0xFFFFFFFF: newest). Returns false when 32 requests are already queued. */
void r45h_retx_attach(r45h_t *h, r45h_retx_slot_t *mem, uint32_t n);
bool r45h_request_resend(r45h_t *h, uint32_t from, uint32_t to);

const r45h_stats_t *r45h_stats(const r45h_t *h);
bool r45h_link_pipelined(const r45h_t *h);                                  /* the MOSI frames currently carry HFLAGS bit 2 */
void r45h_seq_flush(r45h_t *h);                                             /* count every open hole as lost now (end of a run / test) */
uint32_t r45h_crc16(const uint8_t *d, size_t n);
uint32_t r45h_crc32_once(const uint8_t *d, size_t n);
uint32_t r45h_b64url(const uint8_t *in, size_t n, char *out);               /* unpadded base64url; returns chars */

/* frame helpers (also used by the tests against the firmware's own builders) */
void r45h_mosi_build(uint8_t buf[R45H_LINK_BYTES], uint8_t hseq, uint8_t cmd, bool ack, uint8_t ack_lseq, uint32_t arg0, uint32_t arg1, const uint8_t *payload, size_t plen);
void r45h_mosi_build_f(uint8_t buf[R45H_LINK_BYTES], uint8_t hseq, uint8_t cmd, bool ack, bool pipelined, uint8_t ack_lseq, uint32_t arg0, uint32_t arg1, const uint8_t *payload, size_t plen);
int r45h_miso_parse(const uint8_t buf[R45H_LINK_BYTES], uint8_t *lseq, uint8_t *ftype, uint8_t *ack_hseq, uint8_t *ack_result, uint8_t *mode, uint8_t *lflags,
                    const uint8_t **payload, uint8_t *plen);   /* 0 ok, 1 bad sync/blank, 2 bad CRC, 3 bad version/length */
int r45h_pkt_parse(const uint8_t *p, size_t n, uint8_t *type, uint8_t *layout, uint8_t *flags, uint32_t *seq, const uint8_t **body, uint8_t *body_len);   /* 0 ok, 1 length, 2 CRC */

#ifdef __cplusplus
}
#endif

#endif /* R45H_H */
