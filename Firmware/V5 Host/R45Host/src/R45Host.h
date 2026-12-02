// R45Host.h -- Arduino (arduino-pico / ISS300) binding of the portable host library r45h for the R45 sensor on J5001.
// Pins (HOST-INTERFACE, MICROLAB-RULES-AUDIT ML-25..ML-28): SPI0 SCLK GPIO2, MOSI GPIO3, MISO GPIO4, CS GPIO5 (software), DRDY GPIO11 (input, pull-down),
// HOST_RST GPIO13 (output, LOW from boot). GPIO6 is left high-Z; GPIO0/1 (Quest debug UART) and GPIO20/21 (Quest coprocessor UART) are never touched (v4.9). No interrupts are used; no malloc; nothing blocks longer than one 128-byte transaction
// (about 1.1 ms at 1 MHz) plus, for a TIME_SYNC frame once every 10 s, an alignment wait of at most 1 ms.
#ifndef R45_HOST_ARDUINO_H
#define R45_HOST_ARDUINO_H

#include <stddef.h>
#include <stdint.h>

#include "quest_iface.h"
#include "r45h/r45h.h"

// v4.9: retransmit ring size (packets of up to 93 bytes, 95 bytes per slot). 2,048 = 194,560 bytes = 37 % of the 512 KB RAM = 2 minutes of the SAA-peak stream, 6 minutes of the orbit average (RAM map in RESULT.md). 0 = off.
#ifndef R45HOST_RETX_SLOTS
#define R45HOST_RETX_SLOTS 2048u
#endif

class R45Host {
public:
    struct Pins {
        uint8_t sclk = 2, mosi = 3, miso = 4, cs = 5, drdy = 11, rst = 13;
    };
    // cfg == nullptr: defaults (1 MHz SPI, 5 s heartbeat rule, 1.5 s power-cycle hold, 3 cycles/hour).
    void begin(const r45h_cfg_t *cfg = nullptr);
    void begin(const r45h_cfg_t *cfg, const Pins &pins);
    // v4.7: drive HOST_RST (Quest GPIO13) LOW at once. begin() does it first thing; call it yourself as the FIRST statement of setup() if the sketch does slow work before begin().
    static void earlyInit(uint8_t rstPin = 13);
    // v4.9: earlyInit(), then MicroLab.begin() (about 1 s), then setCameraLED("off") once. begin() does this itself; a sketch that wants it earlier calls it first in setup().
    static void questStart(uint8_t rstPin = 13);
    void poll();                                                             // call from loop(), after quest_background_tasks()
    int tableRegister(const uint8_t *image, size_t len) { return r45h_table_register(&h_, image, len); }   // R45H_TBLREG_*
    int imageArm(const uint8_t *blob, size_t len, uint8_t slot) { return r45h_image_arm(&h_, blob, len, slot); }
    bool powerCycle() { return r45h_request_power_cycle(&h_); }
    bool command(uint8_t op, uint32_t a0 = 0, uint32_t a1 = 0, const uint8_t *p = nullptr, size_t n = 0) { return r45h_command(&h_, op, a0, a1, p, n); }
    const r45h_stats_t &stats() const { return h_.st; }
    const r45h_sensor_t &sensor() const { return h_.sens; }
    r45h_t &raw() { return h_; }

private:
    static bool cbXfer(void *ctx, r45h_t *h, uint8_t *mosi, uint8_t *miso);
    static bool cbDrdy(void *ctx);
    static void cbRst(void *ctx, bool high);
    static void cbIdle(void *ctx, bool idle);
    static uint64_t cbMono(void *ctx);
    static uint64_t cbHost(void *ctx);
    static bool cbEmit(void *ctx, char topic, const char *text, size_t len);
    static bool cbResend(void *ctx, uint32_t *from, uint32_t *to);
    static r45h_retx_slot_t retx_[R45HOST_RETX_SLOTS > 0u ? R45HOST_RETX_SLOTS : 1u];
    static void cbStore(void *ctx, char topic, const char *text, size_t len);
    r45h_t h_;
    Pins pins_;
    uint32_t hz_ = 1000000u;
};

#endif
