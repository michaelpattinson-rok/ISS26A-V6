// Long runs may need more than one provider row per count snapshot.
#include "burst.h"
#include <cassert>
#include <cstdio>
#include <cstring>

int main(int argc, char **argv) {
    assert(argc == 2);
    V6Acquisition acquisition;
    int32_t thresholds[8]{};
    acquisition.start(19,0,32000,thresholds);
    uint8_t boot[16]{1};
    V6Context cfg;
    cfg.config(boot,1,19,16,0,32000,8000000,1,thresholds);
    // Exercise the encoder across byte boundaries independently of the 20 s data replay.
    for (unsigned i=0;i<8;++i) acquisition.crossings[i] = (1ull << (7*i)) + i;
    BurstSnapshot cut;
    cut.take(acquisition,cfg,0);
    assert(cut.size >= 2);
    BurstSender sender;
    sender.offer(cut);
    FILE *f = fopen(argv[1], "wb");
    assert(f);
    unsigned i=0;
    while (sender.front()) {
        auto &row=*sender.front();
        assert(row.data[5]=='0'+i && !row.capture_closed_fragment());
        assert(fwrite(row.data,1,row.size,f)==row.size);
        sender.retire();
        ++i;
        if (i==cut.size) break;
        // Replace a pending successor while the current multipart delivery is in progress.
        cut.take(acquisition,cfg,1);
        sender.offer(cut);
        cut.take(acquisition,cfg,2);
        sender.offer(cut);
    }
    assert(i==cut.size);
    for (unsigned j=0;j<cut.size;++j) {
        assert(sender.front() && !memcmp(sender.front()->data,cut.parts[j].data,cut.parts[j].size));
        sender.retire();
    }
    assert(!sender.front() && !fclose(f));
}
