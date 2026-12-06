// Execute the application entry point with controlled time, pins, card
// reservation, DMA ownership and provider admission. The wire decoder is real.
#define V6_NATIVE_CAPTURE_TEST
#include "../../MicroLab/V6Acquisition/V6Acquisition.ino"
#include <algorithm>

namespace {
using namespace fixture;
WaveReservation reservation = WaveReservation::parked;
uint32_t reserved_id = 0, card_run = 0;
bool dma = false, available = true, buffered = false, card_closed = true, collision = false;
unsigned ready_count = 0, fault = 0;
bool captured_mark = false;
unsigned seen_marks = 0;
uint64_t first_time = 0, last_time = 0;
std::array<uint8_t, 30> conversion;
void step(unsigned ms = 1) {
    clock_us += ms * 1000;
    loop();
}
void advance_to(Phase wanted, unsigned limit = 2200) {
    for (unsigned i = 0; phase != wanted && i < limit; i++)
        step();
    assert(phase == wanted);
}
unsigned rows_for(const char *topic) {
    return std::count_if(rows.begin(), rows.end(), [&](const Row &r) { return r.topic == topic; });
}
void emit(bool corrupt = false, bool rising = false) {
    assert(dma && !buffered);
    clock_us += 1000000 / hz;
    last_time = clock_us;
    if (!ready_count)
        first_time = clock_us;
    ++ready_count;
    conversion.fill(0);
    conversion[0] = width - 2;
    conversion[1] = 255;
    for (unsigned ch = 0; ch < 8; ch++)
        conversion[(ch + 1) * width] = 0xe0 + ch;
    uint16_t crc = 0xffff;
    for (unsigned i = 0; i < 9 * width; i++) {
        crc ^= uint16_t(conversion[i]) << 8;
        for (int b = 0; b < 8; b++)
            crc = crc & 0x8000 ? (crc << 1) ^ 0x1021 : crc << 1;
    }
    conversion[9 * width] = crc >> 8;
    conversion[9 * width + 1] = uint8_t(crc) ^ corrupt;
    captured_mark = rising;
    seen_marks += rising;
    buffered = true;
    loop();
}
void ready(WaveReservation result) {
    assert(phase == Reserve && reservation == WaveReservation::pending);
    reservation = result;
    step();
    assert(phase == Warm);
    for (unsigned i = 0; i < 8; i++) {
        emit();
        assert(phase == Warm);
    }
    emit();
    assert(phase == Sampling && acquisition.next_frame() == 1 && first_ordinal == 9);
    for (unsigned i = 0; i < 15; i++)
        step();
    assert(config_line == 2);
}
void finish(const char *why) {
    assert(phase == Closing && !strcmp(reason, why) && !dma);
    // A blocked writer cannot release the shared power rail.
    step(20);
    assert(phase == Closing && pins[8]);
    card_closed = true;
    step();
    assert(phase == Flush && !pins[8] && !adc_spi);
    fixture::rejects = 2;
    advance_to(Idle, 100);
    assert(MicroLab.getAbsoluteTime());
}
} // namespace
bool v6_spi0_transfer(const uint8_t *, uint8_t *, size_t) {
    return false;
}
bool v6_adc_setup(v6_adc_transfer tx, unsigned w, unsigned rate) {
    assert(tx == v6_spi0_transfer && gpio_get(7) && gpio_get(8) && gpio_get(15) && fixture::adc_spi);
    assert(w == width && rate == hz);
    return true;
}
bool v6_capture_begin_synced(uint8_t *, uint64_t *, unsigned n, unsigned w, unsigned rate) {
    assert(!dma && n == 4096 && w == width && rate == hz);
    ready_count = fault = seen_marks = 0;
    first_time = last_time = fixture::clock_us;
    return dma = available;
}
void v6_capture_stop() {
    dma = buffered = false;
}
bool v6_capture_begin_marked(uint8_t *wire, uint64_t *ord, uint8_t *tags, unsigned n, unsigned w,
                             unsigned rate) {
    assert(use_strobe && tags);
    return v6_capture_begin_synced(wire, ord, n, w, rate);
}
uint64_t v6_capture_mark_count() {
    return seen_marks;
}
uint64_t v6_capture_first_us() {
    return first_time;
}
void v6_capture_clock(uint64_t *edge, uint64_t *mono) {
    *edge = ready_count;
    *mono = last_time;
}
uint32_t v6_capture_last_us() {
    return last_time;
}
unsigned v6_capture_high_water() {
    return ready_count ? 1 : 0;
}
uint64_t v6_capture_edges() {
    return ready_count;
}
uint64_t v6_capture_completions() {
    return ready_count;
}
unsigned v6_capture_fault() {
    return fault;
}
bool v6_capture_lost_sync() {
    return fault != 0;
}
const uint8_t *v6_capture_front(uint64_t *edge) {
    *edge = ready_count;
    return buffered ? conversion.data() : nullptr;
}
const uint8_t *v6_capture_front_marked(uint64_t *edge, bool *rising) {
    *rising = captured_mark;
    return v6_capture_front(edge);
}
bool v6_capture_retire() {
    assert(buffered);
    buffered = false;
    return true;
}
void wave_prepare(uint32_t run) {
    reserved_id = run;
    reservation = WaveReservation::pending;
}
WaveReservation wave_reservation() {
    return reservation;
}
void wave_context(const V6Context &row) { assert(row.size && (row.data[5] == 'A' || row.data[5] == 'C' ||
    (row.data[5] >= '0' && row.data[5] <= '4' && row.data[6] >= 11 &&
     v6_crc32(row.data,row.size-4)==v6_get(row.data+row.size-4,4)))); }
void wave_start(uint32_t id, uint64_t utc, uint32_t rate, const V6Context *config) {
    assert(config && config->data[5] == 'C');
    assert(id == reserved_id && (!utc || utc / 1000000 >= 1600000000) && rate == hz);
    card_run = id;
    card_closed = false;
}
void wave_close(uint32_t, uint64_t) {
    assert(card_run == run_id);
}
bool wave_done() {
    return card_closed;
}
bool wave_conflict() {
    return collision;
}
bool wave_loss(uint32_t &, uint64_t &, uint8_t &) {
    return false;
}
WaveStats wave_stats() {
    return {};
}

int main(int argc, char **argv) {
    using namespace fixture;
    assert(argc == 2 || argc == 3);
    if (argc == 3)
        fixture_nonce = 2;
    setup();
    step(2000);
    assert(phase == Rails && pins[8] && controls.size() == 13);
    advance_to(Rails);
    assert(pins[8] && !pins[14]);
    pins[15] = true;
    step();
    step(80);
    pins[15] = false;
    step();
    pins[15] = true;
    step();
    step(80);
    assert(phase == Rails && !adc_spi);
    advance_to(Reserve);
    uint32_t first = reserved_id;
    reservation = WaveReservation::collision;
    step();
    assert(reserved_id == first + 1 && !rows_for("S"));
    ready(WaveReservation::reserved);
    assert(!utc_start && rows_for("V6ctx") == 2);
    utc_epoch = 1700000000000ULL;
    assert(rows_for("S") == 1 && rows_for("T") == 1 && rows_for("V6config") == 2);
    assert(thermometer(0) >= 2498 && thermometer(0) <= 2501 && thermometer(1) == INT16_MIN &&
           thermometer(2) == INT16_MIN);
    *controls.at("v6_bits") = 24;
    *controls.at("v6_mark") = 1;
    step();
    emit();
    assert(width == 2 && acquisition.count() == 1);
    // First 32 samples have insufficient prehistory. Preserve the event and identify its missing window.
    for (unsigned i = 0; i < 8; i++)
        step();
    assert(rows_for("E") == 1 && rows_for("G") == 1);
    *controls.at("v6_stop") = 1;
    step();
    finish("operator stop");
    assert(rows_for("Z") == 1 && flushes == 1);
    step(2500);
    assert(phase == Idle);
    utc_epoch -= 1000000; // Backwards provider wall time cannot reuse an epoch.
    if (argc == 3)
        utc_epoch = 0; // Cold boot with no provider UTC and no card.
    *controls.at("v6_strobe") = 1;
    *controls.at("v6_stop") = 0;
    advance_to(Reserve);
    ready(WaveReservation::absent);
    assert(width == 3 && run_id > first + 1 && (argc != 3 || utc_start == 0));
    *controls.at("v6_mark") = 2;
    emit();
    assert(acquisition.count() == 0);
    for (unsigned i = 0; i < 40; i++)
        emit();
    emit(false, true);
    assert(acquisition.count() == 1 && accepted_strobes == 1);
    for (unsigned i = 0; i < 32; i++)
        emit();
    unsigned length;
    const uint8_t *window = v6_window_front(&length);
    assert(window && v6_get(window + 13, 8) == 42 && v6_window_retire());
    emit(true);
    finish("ADC status or CRC");
    assert(rows_for("G") == 2 && rows_for("V6fault") == 1 && rows_for("Z") == 2);
    advance_to(Reserve);
    available = false;
    reservation = WaveReservation::reserved;
    step();
    assert(phase == Park && rows_for("S") == 2 && !reserved_id);
    reservation = WaveReservation::parked;
    step();
    assert(phase == Idle && !pins[8] && !adc_spi);
    available = true;
    advance_to(Reserve);
    ready(WaveReservation::reserved);
    step(101);
    finish("no DRDY");
    advance_to(Reserve);
    ready(WaveReservation::reserved);
    pins[15] = false;
    step();
    finish("power lost");
    pins[15] = true;
    advance_to(Reserve);
    ready(WaveReservation::reserved);
    fault = V6_DMA_BUSY;
    step();
    finish("overlapping DRDY");
    assert(rows_for("S") == 5 && rows_for("Z") == 5 && flushes == 5 && rows_for("G") == 5 &&
           background > 500);
    advance_to(Reserve);
    step(1800);
    assert(phase == Reserve);
    step(250);
    assert(phase == Warm);
    for (unsigned i = 0; i < 9; i++)
        emit();
    assert(phase == Sampling && initial_media == WaveReservation::pending);
    step();
    step();
    collision = true;
    step();
    finish("card identity conflict");
    assert(rows_for("S") == 6 && rows_for("Z") == 6);
    collision = false;
    *controls.at("v6_rate") = 4000;
    advance_to(Reserve);
    ready(WaveReservation::reserved);
    auto initial_contexts = rows_for("V6ctx");
    for (unsigned i = 0; i < 240120; ++i)
        emit();
    assert(rows_for("V6ctx") >= initial_contexts + 2);
    *controls.at("v6_stop") = 1;
    step();
    finish("operator stop");
    FILE *out = fopen(argv[1], "wb");
    assert(out);
    for (const auto &row : rows)
        fprintf(out, "%llu,%u,%s,%s\n", 1700000000000ULL + row.ms, row.ms, row.topic.c_str(),
                row.data.c_str());
    fclose(out);
    puts("Actual sketch exercised RTC, PGOOD, reservation, DMA ownership, both wire widths, warmup, power "
         "loss, bad CRC, overlap, timeout and restart.");
}
