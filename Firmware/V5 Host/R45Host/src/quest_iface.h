// quest_iface.h -- the only places this library touches Quest's MicroLab library (MicroLabLibrary 1.0.0, commit 52a036f7, read 2026-11-04: MICROLAB-API-20261104.txt).
// quest_iface.cpp implements every function below with the real calls when <MicroLab.h> is available (Quest's library installed, or the test mock) and with safe
// weak no-ops otherwise. Every function is WEAK: a sketch may override any of them.
//
// MAPPING (real call <- our shim)
//   quest_start()               <- MicroLab.begin() (blocks ~1 s) once, then MicroLab.setCameraLED("off") once. Never turnOnCamera/takePicture/takeBurst.
//   quest_background_tasks()    <- MicroLab.doBackgroundTasks() (every loop(); spins up to 20 ms only when a packet is mid-flight; flushes telemetry once per 1000 ms)
//   quest_dashboard_line()      <- MicroLab.write(topic, data): queued (max 20 lines per flush, so about 20 lines/s), max 20 distinct topics, topic charset
//                                  [A-Za-z0-9_-] (first char not a digit), data without ',' '\n' '\r', strlen(topic)+strlen(data)+1 < 128. Returns true ONLY when write() did.
//                                  The adapter also PACES: never more than 20 accepted lines in any 1060 ms (18.9 lines/s), so Quest's queue (20 lines, flushed >= 1000 ms apart) can never be
//                                  overfilled and the library's behaviour on a full queue (not in the record) is never exercised.
//   quest_absolute_time_us()    <- MicroLab.getAbsoluteTime() (Unix ms; 0 or small until the RTC is synced) extrapolated with micros() between calls
//   quest_mission_time_ms()     <- MicroLab.getMissionTime() (ms)
//   quest_camera_led_off()      <- MicroLab.setCameraLED("off"), at most once per run (1 s cooldown, blocks up to 2 s)
//   quest_resend_request()      <- MicroLab.linkToTopic("r45_resend", int&) and ("r45_resend_to", int&): the dashboard's control values (max 20 links, topic <= 20 chars)
//   quest_sd_*                  <- none: the library has no user API for the microSD
// Pins: the library uses Serial2 on GPIO20/21 (coprocessor, 500 kBd) and Serial1 on GPIO0/1 only if beginDebugSerial() is called. This host uses GPIO2/3/4/5 (SPI0), 11,
// 13 and (high-Z) 6 only and never touches 0/1/20/21; it never calls beginDebugSerial().
#ifndef R45_QUEST_IFACE_H
#define R45_QUEST_IFACE_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif
// Start Quest's library: MicroLab.begin() (blocks about 1 s, so call R45Host::earlyInit() BEFORE it: R45Host::begin() does), then setCameraLED("off") once. Idempotent.
// A sketch must NOT call MicroLab.begin() itself (a second begin() is a bug).
void quest_start(void);
// MicroLab.doBackgroundTasks(). It may spin 20 ms; loop() must call this first.
void quest_background_tasks(void);
// One telemetry line to the dashboard: topic char + text (<= 125 chars, topic + text < 128). Return true ONLY if Quest accepted it. The default returns
// false: the host then keeps the packet and stops acknowledging the sensor, nothing is silently dropped.
int quest_dashboard_line(char topic, const char *text, size_t len);
// Host time source (microseconds) the sensor records are aligned to: Quest's getAbsoluteTime() once the RTC is synced. Return 0 to fall back to the uptime clock.
uint64_t quest_absolute_time_us(void);
// Quest's mission time in ms (getMissionTime()), 0 when unavailable. Not used by the library; for sketches that want to log it.
uint64_t quest_mission_time_ms(void);
// v4.9: ground-commanded resend. Two INT control topics linked with MicroLab.linkToTopic(): "r45_resend" (from seq N, -1 = idle) and "r45_resend_to" (to seq M, -1 = newest). The ground sends
// "r45_resend_to" first, then "r45_resend" = N; a NEW value of "r45_resend" is one request. To repeat the same N, send -1 first. Returns 1 once per new request.
int quest_resend_request(uint32_t *from, uint32_t *to);
// Optional second copy of every line (microSD) - the library has no user API for it: default none.
int quest_sd_available(void);
void quest_sd_line(char topic, const char *text, size_t len);
// H-1: keep the camera flash off: setCameraLED("off") once. Idempotent (a second call inside Quest's 1 s cooldown would be refused).
void quest_camera_led_off(void);

// counters of the MicroLab adapter (all zero without Quest's library)
typedef struct {
    uint32_t active;          // 1 = the real-call adapter is compiled in
    uint32_t begun;           // MicroLab.begin() was called by quest_start()
    uint32_t lines_ok, lines_refused, lines_sanitized, lines_truncated, topics_used, topics_refused;
    uint32_t led_off_attempted, led_off_ok;
    uint32_t time_valid, time_steps;
    uint32_t lines_paced;     // lines the adapter itself held back (more than 20 in 1060 ms would overfill Quest's queue); the host keeps them, nothing is lost
} quest_adapter_stats_t;
const quest_adapter_stats_t *quest_adapter_stats(void);
#ifdef __cplusplus
}
#endif
#endif
