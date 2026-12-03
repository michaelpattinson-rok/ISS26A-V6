// SdFat and GPIO stand-ins for exercising the actual core 1 entry point.
#pragma once
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <map>
#include <set>
#include <string>
#include <vector>
namespace media {
inline uint64_t us = 0;
inline unsigned cid = 1, block_ms = 0;
inline bool present = true, power = false, power_good = true, tear = false;
inline std::set<std::string> dirs;
inline std::map<std::string, std::vector<uint8_t>> files;
} // namespace media
inline uint32_t millis() {
    return media::us / 1000;
}
inline void delay(unsigned ms) {
    media::us += ms * 1000;
}
inline void delayMicroseconds(unsigned us) {
    media::us += us;
}
inline bool gpio_get(unsigned p) {
    assert(p == 15);
    return media::power_good;
}
inline void gpio_put(unsigned p, bool on) {
    if (p == 14)
        media::power = on;
    else
        assert(p >= 10 && p <= 13 && on == (p == 13));
}
constexpr int GPIO_FUNC_SIO = 0, DEDICATED_SPI = 1, O_RDWR = 1, O_CREAT = 2, O_EXCL = 4;
inline void gpio_set_function(unsigned p, int fn) {
    assert(p >= 10 && p <= 13 && fn == GPIO_FUNC_SIO);
}
inline void gpio_set_dir(unsigned p, bool out) {
    assert((p != 12) == out);
}
inline unsigned SD_SCK_MHZ(unsigned n) {
    return n;
}
inline struct Spi {
    void setRX(int p) { assert(p == 12); }
    void setTX(int p) { assert(p == 11); }
    void setSCK(int p) { assert(p == 10); }
    void end() {}
} SPI1;
struct SdSpiConfig {
    SdSpiConfig(int cs, int mode, unsigned hz, Spi *bus) {
        assert(cs == 13 && mode == 1 && hz == 8 && bus == &SPI1);
    }
};
struct cid_t {
    unsigned value;
};
struct SdFs {
    bool begin(SdSpiConfig) {
        assert(media::power);
        return media::present;
    }
    void end() {}
    SdFs *card() { return this; }
    bool readCID(cid_t *c) {
        c->value = media::cid;
        return media::present;
    }
    bool exists(const char *p) { return media::dirs.count(p) || media::files.count(p); }
    bool mkdir(const char *p, bool) { return media::dirs.insert(p).second; }
};
struct FsFile {
    std::vector<uint8_t> *data = nullptr;
    unsigned pos = 0;
    explicit operator bool() const { return data != nullptr; }
    bool open(const char *p, int mode) {
        if (mode & O_CREAT) {
            assert(mode & O_EXCL);
            if (!media::files.emplace(p, std::vector<uint8_t>()).second)
                return false;
        }
        auto it = media::files.find(p);
        if (it == media::files.end())
            return false;
        data = &it->second;
        pos = 0;
        return true;
    }
    void close() { data = nullptr; }
    uint64_t fileSize() { return data->size(); }
    bool seekSet(unsigned pos_) {
        pos = pos_;
        return pos <= data->size();
    }
    int read(uint8_t *out, unsigned n) {
        assert(pos + n <= data->size());
        memcpy(out, data->data() + pos, n);
        pos += n;
        return n;
    }
    unsigned write(const uint8_t *in, unsigned n) {
        assert(data && media::power && media::present);
        delay(media::block_ms);
        media::block_ms = 0;
        if (media::tear) {
            n /= 2;
            media::tear = false;
        }
        data->resize(std::max(data->size(), size_t(pos + n)));
        memcpy(data->data() + pos, in, n);
        pos += n;
        return n;
    }
    bool sync() { return media::power && media::present; }
};
