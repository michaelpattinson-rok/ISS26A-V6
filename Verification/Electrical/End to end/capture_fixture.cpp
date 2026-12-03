// Feed independently encoded ADC wire bytes to the production recorders.
// Only transport, card media, clocks and GPIO are desktop fixtures.
#define V6_NATIVE_CARD_TEST
#include "WaveCard.cpp"
#include "acquisition.h"
#include "frame.h"
#include <filesystem>

static FILE *csv;
static constexpr uint64_t utc = 1800000000000000ULL;
static bool host(char tag, const char *data) {
    return fprintf(csv, "%llu,%u,%c,%s\n", (unsigned long long)(utc/1000+millis()), millis(), tag, data)>0;
}
static void context(const V6Context &c) {
    char data[126];
    c.encode(data);
    assert(fprintf(csv, "%llu,%u,V6ctx,%s\n", (unsigned long long)(utc/1000+millis()),millis(),data)>0);
}

int main(int argc, char **argv) {
    assert(argc==8);
    FILE *wire=fopen(argv[1],"rb");
    std::filesystem::path out=argv[2];
    unsigned rate=std::stoul(argv[3]), bits=std::stoul(argv[4]), alias=std::stoul(argv[5]);
    int rear_level=std::stoi(argv[6]), temp=std::stoi(argv[7]);
    assert(wire && (bits==16 || bits==24));
    csv=fopen((out/"host.csv").c_str(),"wb");
    assert(csv);
    static V6Acquisition capture;
    int32_t levels[8]={131072,rear_level,131072,131072,131072,131072,131072,131072};
    uint8_t boot[16]={0xee,0x26,0x12,0x02};
    memcpy(boot+12,&alias,sizeof alias);
    V6Context cfg,anchor;
    cfg.config(boot,1,alias,bits,1,rate,8000000,9,levels);
    setup1();
    wave_prepare(alias);
    loop1();
    assert(wave_reservation()==WaveReservation::reserved);
    capture.start(alias,utc,rate,levels);
    wave_start(alias,utc,rate,&cfg);
    context(cfg);
    loop1();
    const uint64_t start=media::us;
    unsigned next_host=millis(), last_host=next_host;
    uint8_t stop=0, packet[31];
    int16_t temps[3]={(int16_t)(temp*100),(int16_t)(temp*100+25),(int16_t)(temp*100-25)};
    size_t size=1+10*bits/8, bytes=0;
    // Observe CH1 without feeding back into capture. Check against recorded upcrossings.
    uint64_t high_frames=0, longest_high=0, upcrossings=0;
    auto clock_row=[&](uint64_t i) {
        uint64_t t=i*1000000/rate;
        anchor.clock(cfg,i,capture.next_frame(),start+t,utc+t,1000,capture.count());
        wave_context(anchor);
        context(anchor);
    };
    while ((bytes=fread(packet,1,size,wire))==size) {
        uint64_t i=capture.next_frame(), now=start+i*1000000/rate;
        int32_t vals[8];
        if (!v6_decode_frame(packet+1,size-1,vals)) {
            stop=V6_BAD_ADC;
            break;
        }
        if (!capture.sample(i,vals,packet[0]!=0)) {
            stop=V6_MISSING;
            break;
        }
        if (capture.trigger_levels() & 2) {
            if (!high_frames) ++upcrossings;
            longest_high=std::max(longest_high,++high_frames);
        } else {
            high_frames=0;
        }
        if (i%(rate*60)==0) {
            capture.temperature(i,temps);
            clock_row(i);
        }
        if (media::us<=now) {
            media::us=now;
            loop1();
        }
        unsigned elapsed=(unsigned)(now/1000);
        if (elapsed>=next_host) {
            if (capture.service(host,elapsed-last_host>=1000)) last_host=elapsed;
            next_host=elapsed+2;
        }
    }
    assert(!ferror(wire) && (bytes==0 || bytes==size));
    fclose(wire);
    if (capture.next_frame()) clock_row(capture.next_frame()-1);
    capture.close(stop);
    wave_close(capture.count(),capture.next_frame());
    unsigned polls=0;
    while (!wave_done() && ++polls<200000) {
        loop1();
        uint32_t id;
        uint64_t frame;
        uint8_t why;
        while (wave_loss(id,frame,why)) capture.gap(id,frame,why);
    }
    assert(wave_done() && wave_stats().footer);
    capture.footer();
    while (capture.service(host)) {}
    assert(fclose(csv)==0);
    for (const auto &[name,bytes_on_card]:media::files) {
        auto path=out/"card"/name;
        std::filesystem::create_directories(path.parent_path());
        FILE *f=fopen(path.c_str(),"wb");
        assert(f && fwrite(bytes_on_card.data(),1,bytes_on_card.size(),f)==bytes_on_card.size() && fclose(f)==0);
    }
    printf("{\"CH1_observer\":{\"asserted_tail_frames\":%llu,\"longest_asserted_frames\":%llu,\"crossings\":%llu},",
           (unsigned long long)high_frames,(unsigned long long)longest_high,
           (unsigned long long)upcrossings);
    printf("\"stop_reason\":%u,\"stop\":%llu,\"events\":%u,\"windows\":%u,"
           "\"refused\":%u,\"host_peak\":%u,\"context_lost\":%u}\n",stop,
           (unsigned long long)capture.next_frame(), capture.count(), wave_stats().written,
           capture.refused_windows(), capture.host_peak(), wave_stats().context_lost);
}
