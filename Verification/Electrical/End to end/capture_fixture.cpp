// Feed independently encoded ADC wire bytes to the production recorders.
// Only transport, card media, clocks and GPIO are desktop fixtures.
#define V6_NATIVE_CARD_TEST
#include "WaveCard.cpp"
#include "acquisition.h"
#include "frame.h"
#include <filesystem>

#ifdef BURST_REPLAY
#include "outbound_data_cache.h"
#include "burst.h"
static outbound_data_cache cache;
static unsigned host_ms, last_flush;
static bool limited, outage;
static V6Context metadata[6];
static unsigned metadata_head, metadata_count;
#endif
static FILE *csv;
static constexpr uint64_t utc = 1800000000000000ULL;
static bool host(char tag, const char *data) {
#ifdef BURST_REPLAY
    if (limited) {
        char suffix[128];
        int n=snprintf(suffix,sizeof suffix,"%c,%s",tag,data);
        assert(n>0 && n<(int)sizeof suffix);
        return cache.add_line(suffix,host_ms,host_ms,host_ms,true,true);
    }
#endif
    return fprintf(csv, "%llu,%u,%c,%s\n", (unsigned long long)(utc/1000+millis()), millis(), tag, data)>0;
}
#ifdef BURST_REPLAY
static void flush_cache() {
    if (outage && host_ms>=3000 && host_ms<13000) return;
    for (unsigned j=0;j<cache.count();++j) fprintf(csv,"%s\n",cache.get_line(j));
    cache.clear();
    last_flush=host_ms;
}
#endif
static void print_context(const V6Context &c) {
    char data[126];
    c.encode(data);
    assert(fprintf(csv, "%llu,%u,V6ctx,%s\n", (unsigned long long)(utc/1000+millis()),millis(),data)>0);
}

static void context(const V6Context &c) {
#ifdef BURST_REPLAY
    if (limited) {
        assert(metadata_count<6);
        metadata[(metadata_head+metadata_count++)%6]=c;
        return;
    }
#endif
    print_context(c);
}
int main(int argc, char **argv) {
#ifdef BURST_REPLAY
    assert(argc==11);
    limited=atoi(argv[8]); outage=atoi(argv[10])==1; cache.init();
    const bool interrupt=atoi(argv[10])==2;
    bool interrupted=false;
    unsigned stall_ms=atoi(argv[9]);
#else
    assert(argc==8);
#endif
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
#ifdef BURST_REPLAY
    BurstSender summary;
    auto snapshot = [&](unsigned stage) {
        BurstSnapshot cut;
        cut.take(capture,cfg,stage);
        summary.offer(cut);
        if (stage!=2) for (unsigned j=0;j<cut.size;j++) wave_context(cut.parts[j]);
    };
    auto service = [&](bool flush) {
        const auto *part=summary.front();
        bool pending_summary=part!=nullptr;
        if (!part && metadata_count) part=&metadata[metadata_head];
        if (part) {
            char coded[126], suffix[128];
            part->encode(coded);
            int len=snprintf(suffix,sizeof suffix,"V6ctx,%s",coded);
            assert(len>0 && len<(int)sizeof suffix);
            if (limited && !cache.add_line(suffix,host_ms,host_ms,host_ms,true,true)) return false;
            if (!limited) print_context(*part);
            if (pending_summary) summary.retire();
            else { metadata_head=(metadata_head+1)%6; --metadata_count; }
            return true;
        }
        return capture.service(host,flush);
    };
#endif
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
#ifdef BURST_REPLAY
        host_ms=i*1000/rate;
        if (interrupt && i>=320005) media::tear=true;
        if (capture.next_frame()%rate==0) snapshot(0);
        if (host_ms-last_flush>=1000) flush_cache();
        if (host_ms<3000 || host_ms>=3000+stall_ms)
#endif
        if (media::us<=now) {
            media::us=now;
            loop1();
        }
#ifdef BURST_REPLAY
        if (interrupt && i>=320005 && !media::tear) { interrupted=true; break; }
#endif
        unsigned elapsed=(unsigned)(now/1000);
        if (elapsed>=next_host) {
#ifdef BURST_REPLAY
            if (service(elapsed-last_host>=1000)) last_host=elapsed;
#else
            if (capture.service(host,elapsed-last_host>=1000)) last_host=elapsed;
#endif
            next_host=elapsed+2;
        }
    }
    assert(!ferror(wire) && (bytes==0 || bytes==size));
    fclose(wire);
#ifdef BURST_REPLAY
    if (!interrupted) {
#endif
    if (capture.next_frame()) clock_row(capture.next_frame()-1);
    capture.close(stop);
#ifdef BURST_REPLAY
    snapshot(1);
#endif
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
#ifdef BURST_REPLAY
    outage=false;
    snapshot(2);
    while (capture.pending() || summary.front() || metadata_count) {
        host_ms+=2;
        if (host_ms-last_flush>=1000) flush_cache();
        service(true);
    }
    flush_cache();
    }
#else
    while (capture.service(host)) {}
#endif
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
