// quest_iface.cpp -- see quest_iface.h. Two implementations in ONE translation unit (a weak default in another file could shadow a strong one when the linker
// takes objects from an archive): with Quest's <MicroLab.h> the real calls, without it the safe no-ops.
#include "quest_iface.h"

#include <string.h>

#include <Arduino.h>

#if !defined(R45_NO_MICROLAB) && defined(__has_include)
#if __has_include(<MicroLab.h>)
#define R45_HAVE_MICROLAB 1
#include <MicroLab.h>
#endif
#endif

extern "C" {

#ifdef R45_HAVE_MICROLAB
// ------------------------------------------------------------------------------------------------ real MicroLab calls
static quest_adapter_stats_t g_st;                  // zero (static); `active` is set in quest_start()
static bool g_begun = false;
static int g_rs_from = -1, g_rs_to = -1, g_rs_seen = -1;   // control topics linked to Quest's dashboard values (linkToTopic updates them in doBackgroundTasks)
static uint32_t g_wt[20];   // ms stamps of the last 20 accepted writes (pacing)
static uint8_t g_wi = 0, g_wn = 0;
static char g_topics[20];   // distinct topics used so far (one-char topics): Quest allows 20 for the life of the sketch
static uint8_t g_ntopics = 0;

__attribute__((weak)) void quest_start(void)
{
    if (!g_begun) {
        g_begun = true;
        g_st.begun = 1u;
        MicroLab.begin();                                   // blocks about 1 s (delay(1000) before the RTC request); GPIO13 is already LOW (R45Host::earlyInit)
        MicroLab.linkToTopic("r45_resend", g_rs_from);      // ground-commanded resend (v4.9): "from seq N" and optional "to seq M"
        MicroLab.linkToTopic("r45_resend_to", g_rs_to);
    }
    quest_camera_led_off();
}

__attribute__((weak)) void quest_camera_led_off(void)
{
    if (!g_begun) {
        quest_start();                                      // begin() first: the coprocessor link is opened there; quest_start() calls back here once
        return;
    }
    if (g_st.led_off_attempted == 0u) {
        g_st.led_off_attempted = 1u;
        g_st.led_off_ok = MicroLab.setCameraLED("off") ? 1u : 0u;   // once: blocks up to 2 s, 1 s cooldown; never turnOnCamera / takePicture / takeBurst
    }
}

// Absolute time: getAbsoluteTime() is Unix ms. Unsynced RTC (0 or a small number) -> 0 = the host falls back to uptime. The library is read ONCE per background call,
// not inside the SPI critical section; between reads the time is extrapolated with micros(), and the millisecond quantisation (error up to 1 ms) is filtered:
// the offset to micros() is re-anchored only on a step (> 3 ms), otherwise it follows with a gain of 1/32 around the middle of the millisecond.
static const uint64_t MIN_SYNCED_MS = 1600000000000ull;   // 2020-09-13: anything earlier is an unsynced RTC
static int64_t g_off_us = 0;
static bool g_off_valid = false;
static void time_refresh(void)
{
    const uint64_t ms = MicroLab.getAbsoluteTime();
    if (ms < MIN_SYNCED_MS) {
        g_off_valid = false;
        g_st.time_valid = 0u;
        return;
    }
    const int64_t off_new = (int64_t)(ms * 1000u + 500u) - (int64_t)time_us_64();
    const int64_t d = off_new - g_off_us;
    if (!g_off_valid || d > 3000 || d < -3000) {
        if (g_off_valid) {
            g_st.time_steps++;
        }
        g_off_us = off_new;
        g_off_valid = true;
        g_st.time_valid = 1u;
    } else {
        g_off_us += d / 32;
    }
}

__attribute__((weak)) void quest_background_tasks(void)
{
    if (!g_begun) {
        quest_start();
    }
    MicroLab.doBackgroundTasks();
    time_refresh();
}

__attribute__((weak)) uint64_t quest_absolute_time_us(void) { return g_off_valid ? (uint64_t)((int64_t)time_us_64() + g_off_us) : 0u; }
__attribute__((weak)) uint64_t quest_mission_time_ms(void) { return g_begun ? MicroLab.getMissionTime() : 0u; }

__attribute__((weak)) int quest_dashboard_line(char topic, const char *text, size_t len)
{
    if (!g_begun) {
        quest_start();
    }
    char t[2];
    t[0] = ((topic >= 'A' && topic <= 'Z') || (topic >= 'a' && topic <= 'z')) ? topic : 'X';   // topic charset: first char not a digit, then [A-Za-z0-9_-]
    t[1] = 0;
    bool known = false;
    for (uint8_t i = 0; i < g_ntopics; i++) {
        known = known || g_topics[i] == t[0];
    }
    if (!known) {
        if (g_ntopics >= sizeof g_topics) {                 // Quest: 20 distinct topics for the life of the sketch
            g_st.topics_refused++;
            g_st.lines_refused++;
            return 0;
        }
        g_topics[g_ntopics++] = t[0];
        g_st.topics_used = g_ntopics;
    }
    char d[128];
    size_t n = len;
    if (text == nullptr) {
        n = 0;
    }
    if (n > 125u) {                                         // strlen(topic)+strlen(data)+1 < 128 with a one-char topic
        n = 125u;
        g_st.lines_truncated++;
    }
    bool changed = false;
    size_t o = 0;
    for (size_t i = 0; i < n && text[i] != 0; i++) {
        char c = text[i];
        if (c == ',') {                                     // ',' '\n' '\r' are forbidden in the data
            c = ';';
            changed = true;
        } else if (c == '\n' || c == '\r') {
            c = ' ';
            changed = true;
        }
        d[o++] = c;
    }
    d[o] = 0;
    if (changed) {
        g_st.lines_sanitized++;
    }
    const uint32_t now_ms = (uint32_t)(time_us_64() / 1000u);
    if (g_wn >= 20u && (uint32_t)(now_ms - g_wt[g_wi]) < 1060u) {   // 20 lines already went in during the last 1060 ms (flush gap 1000 ms + one 40 ms loop + margin): a 21st could meet a full queue (write() would return false)
        g_st.lines_paced++;
        g_st.lines_refused++;
        return 0;                                           // the host keeps the packet and retries after the next flush
    }
    if (MicroLab.write(t, d)) {
        g_wt[g_wi] = now_ms;
        g_wi = (uint8_t)((g_wi + 1u) % 20u);
        if (g_wn < 20u) {
            g_wn++;
        }
        g_st.lines_ok++;
        return 1;
    }
    g_st.lines_refused++;                                   // queue full (or refused): the host keeps the packet and does not acknowledge the sensor
    return 0;
}
__attribute__((weak)) int quest_resend_request(uint32_t *from, uint32_t *to)
{
    if (g_rs_from < 0) {
        g_rs_seen = -1;                                     // idle: the next value is a new request even if it equals the last one
        return 0;
    }
    if (g_rs_from == g_rs_seen) {
        return 0;
    }
    g_rs_seen = g_rs_from;
    *from = (uint32_t)g_rs_from;
    *to = g_rs_to >= 0 ? (uint32_t)g_rs_to : 0xFFFFFFFFu;
    return 1;
}
__attribute__((weak)) int quest_sd_available(void) { return 0; }
__attribute__((weak)) void quest_sd_line(char topic, const char *text, size_t len)
{
    (void)topic;
    (void)text;
    (void)len;
}
const quest_adapter_stats_t *quest_adapter_stats(void)
{
    g_st.active = 1u;
    return &g_st;
}

#ifdef R45_TEST_HOOKS
// tests only: a new sketch run (the mock is reset by the test)
void quest_adapter_reset_for_test(void)
{
    memset(&g_st, 0, sizeof g_st);
    g_wn = 0;
    g_wi = 0;
    g_begun = false;
    g_rs_from = g_rs_to = g_rs_seen = -1;
    g_ntopics = 0;
    g_off_us = 0;
    g_off_valid = false;
}
#endif

#else
// ------------------------------------------------------------------------------------------------ no Quest library: safe defaults
static quest_adapter_stats_t g_st;
__attribute__((weak)) void quest_start(void) {}
__attribute__((weak)) void quest_background_tasks(void) {}
__attribute__((weak)) int quest_dashboard_line(char topic, const char *text, size_t len)
{
    (void)topic;
    (void)text;
    (void)len;
    return 0;            // not accepted: the packet stays in the host buffer, the sensor is not acknowledged
}
__attribute__((weak)) uint64_t quest_absolute_time_us(void) { return 0; }
__attribute__((weak)) uint64_t quest_mission_time_ms(void) { return 0; }
__attribute__((weak)) int quest_resend_request(uint32_t *from, uint32_t *to)
{
    (void)from;
    (void)to;
    return 0;
}
__attribute__((weak)) int quest_sd_available(void) { return 0; }
__attribute__((weak)) void quest_sd_line(char topic, const char *text, size_t len)
{
    (void)topic;
    (void)text;
    (void)len;
}
__attribute__((weak)) void quest_camera_led_off(void) {}
const quest_adapter_stats_t *quest_adapter_stats(void) { return &g_st; }
#endif
}
