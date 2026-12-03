// Native stand-ins for the provider calls and pins used by the actual sketch.
#pragma once
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <map>
#include <string>
#include <vector>

struct rng_128_t { uint64_t r[2]; };
inline uint64_t fixture_nonce = 1;
inline void get_rand_128(rng_128_t *n) {
    *n = {{fixture_nonce, 0x123456}};
}
inline bool watchdog_caused_reboot() { return false; }
namespace fixture {
inline uint64_t clock_us = 0, utc_epoch = 0;
inline bool pins[30]{}, outputs[30]{}, adc_spi = false, began = false;
inline unsigned adc_input = 0, background = 0, flushes = 0, rejects = 0;
inline unsigned raw[3] = {2048, 0, 4095};
inline std::map<std::string, int *> controls;
struct Row {
    std::string topic, data;
    uint32_t ms;
};
inline std::vector<Row> rows;
} // namespace fixture
inline uint32_t millis() {
    return fixture::clock_us / 1000;
}
inline uint64_t time_us_64() {
    return fixture::clock_us;
}
inline uint32_t time_us_32() {
    return fixture::clock_us;
}
inline void busy_wait_us_32(unsigned t) {
    fixture::clock_us += t;
}
inline void gpio_init(unsigned p) {
    fixture::outputs[p] = false;
}
inline void gpio_put(unsigned p, bool v) {
    fixture::pins[p] = v;
}
inline void gpio_set_dir(unsigned p, bool v) {
    fixture::outputs[p] = v;
}
inline void gpio_disable_pulls(unsigned) {}
inline bool gpio_get(unsigned p) {
    return fixture::pins[p];
}
inline void gpio_set_function(unsigned, unsigned) {}
inline void adc_init() {}
inline void adc_gpio_init(unsigned) {}
inline void adc_select_input(unsigned ch) {
    assert(ch < 3);
    fixture::adc_input = ch;
}
inline unsigned adc_read() {
    return fixture::raw[fixture::adc_input];
}
constexpr int spi0 = 0, SPI_CPOL_0 = 0, SPI_CPHA_1 = 1, SPI_MSB_FIRST = 0, GPIO_FUNC_SPI = 1;
inline unsigned spi_init(int, unsigned hz) {
    assert(!fixture::adc_spi);
    fixture::adc_spi = true;
    return hz;
}
inline void spi_deinit(int) {
    assert(fixture::adc_spi);
    fixture::adc_spi = false;
}
inline void spi_set_format(int, unsigned data, int polarity, int phase, int) {
    assert(data == 8 && !polarity && phase == 1);
}
inline struct ProviderFixture {
    void begin() {
        using namespace fixture;
        assert(outputs[8] && !pins[8] && outputs[14] && !pins[14] && pins[5] && pins[13]);
        assert(outputs[7] && !pins[7] && outputs[9] && !pins[9] && !outputs[15]);
        began = true;
    }
    void setCameraLED(const char *s) { assert(fixture::began && !strcmp(s, "off")); }
    bool linkToTopic(const char *s, int &value) { return fixture::controls.emplace(s, &value).second; }
    void doBackgroundTasks() { fixture::background++; }
    uint64_t getAbsoluteTime() { return fixture::utc_epoch + millis(); }
    bool write(const char *topic, const char *data) {
        assert(strlen(topic) + strlen(data) + 1 < 128 && !strpbrk(data, ",\r\n"));
        if (fixture::rejects) {
            fixture::rejects--;
            return false;
        }
        if (!fixture::rows.empty())
            assert(fixture::rows.back().ms != millis());
        fixture::rows.push_back({topic, data, millis()});
        return true;
    }
    void flush() { fixture::flushes++; }
} MicroLab;
