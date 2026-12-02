// LinkTest -- bench check of the J5001 link before anything else: polls the sensor, counts valid frames and heartbeats, never commands a power cycle
// (hb_timeout_ms is set to 1 hour). Read the counters through the dashboard 'Q' lines or a debugger.
#include <R45Host.h>

R45Host host;

void setup()
{
    r45h_cfg_t c;
    r45h_cfg_defaults(&c);
    c.hb_timeout_ms = 3600000u;
    host.begin(&c);
}

void loop()
{
    quest_background_tasks();
    host.poll();
}
