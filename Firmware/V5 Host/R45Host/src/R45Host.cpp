// R45Host.cpp -- arduino-pico binding. API assumptions (arduino-pico 4.x on the RP2350): SPI.setRX/setTX/setSCK, SPI.begin(false) (software CS),
// SPI.beginTransaction(SPISettings(hz, MSBFIRST, SPI_MODE3)), SPI.transfer(tx, rx, n), pinMode INPUT_PULLDOWN, pico-sdk gpio_pull_up() and time_us_64().
// Compile-checked against tests/arduino_mock only (the ISS300 core is not available here; MICROLAB-RULES-AUDIT G1).
#include "R45Host.h"

#include <SPI.h>

uint64_t R45Host::cbMono(void *) { return time_us_64(); }

uint64_t R45Host::cbHost(void *)
{
    const uint64_t a = quest_absolute_time_us();
    return a != 0u ? a : time_us_64();
}

bool R45Host::cbXfer(void *ctx, r45h_t *h, uint8_t *mosi, uint8_t *miso)
{
    R45Host *s = static_cast<R45Host *>(ctx);
    SPI.beginTransaction(SPISettings(s->hz_, MSBFIRST, SPI_MODE3));
    const uint32_t wait = r45h_align_us(h, cbHost(s));       // TIME_SYNC frames only: land the 1 ms-resolution stamp on a millisecond edge (<= 1 ms busy wait)
    if (wait != 0u) {
        delayMicroseconds(wait);
    }
    noInterrupts();
    r45h_stamp(h, mosi, cbHost(s));                          // sampled immediately before CS falls; also re-computes the frame CRC (table driven, ~20 us)
    digitalWrite(s->pins_.cs, LOW);
    interrupts();
    delayMicroseconds(2);                                    // CS lead >= 2 us
    SPI.transfer(mosi, miso, R45H_LINK_BYTES);
    delayMicroseconds(1);                                    // CS lag >= 1 us
    digitalWrite(s->pins_.cs, HIGH);
    SPI.endTransaction();
    delayMicroseconds(50);                                   // CS idle >= 50 us
    return true;
}

bool R45Host::cbDrdy(void *ctx) { return digitalRead(static_cast<R45Host *>(ctx)->pins_.drdy) == HIGH; }

// HOST_RST: driven actively both ways (a floating release would let the eFuse gate discharge only through R8056 and delay the restart by seconds).
void R45Host::cbRst(void *ctx, bool high)
{
    R45Host *s = static_cast<R45Host *>(ctx);
    digitalWrite(s->pins_.rst, high ? HIGH : LOW);
    pinMode(s->pins_.rst, OUTPUT);
}

void R45Host::cbIdle(void *ctx, bool idle)
{
    R45Host *s = static_cast<R45Host *>(ctx);
    if (idle) {                                              // the sensor is unpowered or silent: do not drive its pads
        SPI.end();
        pinMode(s->pins_.sclk, INPUT_PULLDOWN);
        pinMode(s->pins_.mosi, INPUT_PULLDOWN);
        pinMode(s->pins_.cs, INPUT_PULLDOWN);
    } else {
        digitalWrite(s->pins_.cs, HIGH);
        pinMode(s->pins_.cs, OUTPUT);
        SPI.setRX(s->pins_.miso);
        SPI.setTX(s->pins_.mosi);
        SPI.setSCK(s->pins_.sclk);
        SPI.begin(false);
        gpio_pull_up(s->pins_.miso);
    }
}

r45h_retx_slot_t R45Host::retx_[R45HOST_RETX_SLOTS > 0u ? R45HOST_RETX_SLOTS : 1u];

bool R45Host::cbResend(void *, uint32_t *from, uint32_t *to) { return quest_resend_request(from, to) != 0; }

bool R45Host::cbEmit(void *, char topic, const char *text, size_t len) { return quest_dashboard_line(topic, text, len) != 0; }

void R45Host::cbStore(void *, char topic, const char *text, size_t len)
{
    if (quest_sd_available() != 0) {
        quest_sd_line(topic, text, len);
    }
}

void R45Host::begin(const r45h_cfg_t *cfg) { begin(cfg, Pins()); }

// v4.7 (W349 / coordinator item 3): the power-up state of Quest's GPIO13 is unknown. If it comes up HIGH, HOST_RST holds the eFuse off (Q9180) and the sensor never starts
// until this sketch drives the pin LOW. So the pin is the FIRST thing the sketch touches: value latched LOW before the direction changes (no HIGH glitch), and
// earlyInit() can be called as the first statement of setup() (before Serial, before any Quest call) by a sketch that does slow work in front of host.begin().
void R45Host::earlyInit(uint8_t rstPin)
{
    digitalWrite(rstPin, LOW);
    pinMode(rstPin, OUTPUT);
    digitalWrite(rstPin, LOW);
}

// v4.9: the whole Quest start in the right order for a sketch that wants to do it explicitly at the top of setup(): GPIO13 LOW first (the sensor must not wait for
// Quest's 1 s begin()), then MicroLab.begin(), then setCameraLED("off") once. begin() below does the same by itself; calling this first changes nothing but the moment.
void R45Host::questStart(uint8_t rstPin)
{
    earlyInit(rstPin);
    quest_start();
    quest_camera_led_off();
}

void R45Host::begin(const r45h_cfg_t *cfg, const Pins &pins)
{
    earlyInit(pins.rst);                                     // before anything else, including Quest's begin() (blocks ~1 s) and the camera call (up to 2 s)
    pins_ = pins;
    quest_start();                                           // v4.9: MicroLab.begin() once, then setCameraLED("off") once (idempotent: a sketch may already have called questStart())
    quest_camera_led_off();                                  // idempotent; for a sketch that overrides only this hook
    r45h_cfg_t c;
    if (cfg != nullptr) {
        c = *cfg;
    } else {
        r45h_cfg_defaults(&c);
    }
    if (c.sclk_hz > R45H_SCLK_MAX_HZ) {
        c.sclk_hz = R45H_SCLK_MAX_HZ;                        // v4.7: input dividers into the 1.8 V pads (tools/divider_rc.py)
    }
    hz_ = c.sclk_hz;
    c.stamp_comp_us = r45h_comp_us(hz_);
    earlyInit(pins_.rst);                                    // HOST_RST LOW from host boot (again: begin() has run Quest calls since the first time)
    pinMode(pins_.drdy, INPUT_PULLDOWN);
    pinMode(6, INPUT);                                       // GPIO6: high-Z (ML-42). GPIO0/1 (Quest's optional debug UART) and GPIO20/21 (Quest's coprocessor UART) are NEVER touched (v4.9)
    cbIdle(this, false);
    r45h_port_t p = {};
    p.ctx = this;
    p.xfer = cbXfer;
    p.drdy = cbDrdy;
    p.rst_level = cbRst;
    p.bus_idle = cbIdle;
    p.mono_us = cbMono;
    p.host_us = cbHost;
    p.emit = cbEmit;
    p.store = cbStore;
    p.resend_req = cbResend;
    r45h_init(&h_, &p, &c);
    if (R45HOST_RETX_SLOTS > 0u) {
        r45h_retx_attach(&h_, retx_, R45HOST_RETX_SLOTS);      // v4.9: ground-commanded resend of the last packets
    }
}

void R45Host::poll() { r45h_poll(&h_); }
