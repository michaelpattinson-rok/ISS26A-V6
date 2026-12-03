#define V6_NATIVE_CARD_TEST
#include "../../MicroLab/V6Acquisition/WaveCard.cpp"
#include "window_queue.h"
#include "acquisition.h"
static FILE *provider_file;
static bool host(char tag, const char *data) {
    return fprintf(provider_file, "1800000000000,0,%c,%s\n", tag, data) > 0;
}
static void host_context(const V6Context &r) {
    char b[126];
    r.encode(b);
    assert(fprintf(provider_file, "1800000000000,0,V6ctx,%s\n", b)>0);
}

static void reserve(uint32_t id, WaveReservation expectation) {
    wave_prepare(id);
    assert(wave_reservation() == WaveReservation::pending);
    loop1();
    assert(wave_reservation() == expectation);
}
static void enqueue(uint32_t run, uint32_t id) {
    uint8_t *p = v6_window_reserve();
    assert(p);
    memset(p + V6_HEADER, 0, V6_RAW);
    assert(v6_window_publish(v6_block(p, V6_RAW_KIND, run, id, id + 40, V6_RAW)));
}
int main(int argc, char **argv) {
    setup1();
    loop1();
    assert(!media::power);
    reserve(101, WaveReservation::reserved);
    wave_start(101, 1700000000000000, 32000);
    loop1();
    enqueue(101, 1);
    media::block_ms = 5000;
    loop1();
    assert(wave_stats().stalls == 1 && wave_stats().stall_ms == 5000 && wave_stats().longest_ms == 5000);
    enqueue(101, 2);
    media::tear = true;
    loop1();
    assert(wave_stats().errors == 1);
    delay(500);
    loop1();
    assert(wave_stats().written == 2);
    wave_close(2, 84);
    loop1();
    assert(wave_done() && wave_stats().footer && !media::power);
    auto saved = media::files;
    reserve(101, WaveReservation::collision);
    assert(saved == media::files);
    media::present = false;
    reserve(102, WaveReservation::absent);
    wave_start(102, 1700000001000000, 32000);
    enqueue(102, 1);
    loop1();
    wave_close(1, 90);
    loop1();
    delay(5100);
    loop1();
    loop1();
    assert(wave_done() && !wave_stats().footer && saved == media::files);
    uint32_t id;
    uint64_t frame;
    uint8_t why;
    assert(wave_loss(id, frame, why) && id == 1 && frame == 9 && why == V6_CAPACITY);
    assert(!wave_loss(id, frame, why));
    media::present = true;
    reserve(103, WaveReservation::reserved);
    wave_start(103, 1700000002000000, 32000);
    loop1();
    enqueue(103, 1);
    media::tear = true;
    loop1();
    auto partial = media::files;
    media::cid++;
    delay(510);
    loop1();
    assert(wave_conflict());
    wave_close(1, 90);
    loop1();
    loop1();
    assert(wave_done() && partial == media::files);
    assert(wave_loss(id, frame, why) && id == 1 && frame == 9 && why == V6_UNCONFIRMED);
    // A slow reservation finishes after core 0 started its provider stream.
    wave_prepare(101);
    wave_start(101, 1700000003000000, 32000);
    loop1();
    assert(wave_conflict() && partial == media::files);
    wave_close(0, 10);
    loop1();
    assert(wave_done() && partial == media::files);
    media::present = false;
    reserve(104, WaveReservation::absent);
    wave_start(104, 1700000004000000, 32000);
    enqueue(104, 1);
    loop1();
    media::present = true;
    delay(510);
    loop1();
    loop1();
    assert(wave_stats().written == 1 && !wave_conflict());
    wave_close(1, 90);
    loop1();
    assert(wave_done() && wave_stats().footer);
    reserve(0, WaveReservation::parked);
    assert(!media::power && !wave_loss(id, frame, why));
    assert(argc == 2);
    std::string directory = argv[1];
    provider_file = fopen((directory + "/native.csv").c_str(), "wb");
    assert(provider_file);
    static V6Acquisition producer;
    uint8_t boot[16] = {7};
    int32_t thresholds[8] = {1000,0,0,1000,0,0,0,0};
    V6Context cfg, clock;
    cfg.config(boot,2,105,24,1,4000,8000000,9,thresholds);
    reserve(105, WaveReservation::reserved);
    producer.start(105,0,4000,thresholds);
    wave_start(105,0,4000,&cfg);
    host_context(cfg);
    loop1(); // initial config flushed
    for (unsigned i=0; i<150; ++i) {
        int32_t values[8] = {-32000,-123456,-7,26,-3,4,5,-6};
        if (i==80) { values[0] += 3000; values[3] += 5000; }
        assert(producer.sample(i,values,i==45));
        producer.service(host);
        loop1();
    }
    clock.clock(cfg,149,150,200000,0,1000,producer.count());
    wave_context(clock);
    host_context(clock);
    loop1();
    media::tear = true; // Tear only the buffered IDX. Keep the committed BIN.
    delay(1000);
    loop1();
    assert(wave_stats().context_errors == 1);
    delay(1000);
    loop1();
    producer.close(0);
    wave_close(producer.count(),producer.next_frame());
    loop1();
    assert(wave_done() && wave_stats().context_lost==0 && wave_stats().written==3);
    producer.footer();
    while (producer.service(host)) {}
    fclose(provider_file);
    for (const char *name : {"000000.BIN","CONTEXT.IDX"}) {
        const auto &bytes=media::files.at(std::string("V6/00000069/")+name);
        FILE *f=fopen((directory+"/"+(name[0]=='0' ? "C00000.BIN" : name)).c_str(),"wb");
        assert(f && fwrite(bytes.data(),1,bytes.size(),f)==bytes.size());
        fclose(f);
    }
    puts("Actual SPI1 worker exercised exclusive runs, stall metrics, partial retry, absent card and a CID "
         "swap.");
}
