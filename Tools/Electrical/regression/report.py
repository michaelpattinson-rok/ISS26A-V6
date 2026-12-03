"""Human-readable characterization from a completed or partial extended run."""
import json
from pathlib import Path

def write(run):
    lines=['# Extended electrical simulation','',
           'Values below describe the saved decks. Each analysis directory contains its assumptions, signed arrays or noise spectra, and results.json.','']
    def result(name):
        path=run/name/'results.json'
        if path.exists():return json.loads(path.read_text())
        lines.extend([f'{name} produced no completed result. See its run.log.',''])
        return {}
    def span(numbers,scale=1):
        values=[float(x)*scale for x in numbers]
        return f'{min(values):.3g} to {max(values):.3g}'
    power=result('power').get('cases',[])
    if power:
        lines+=['## Power at the 12 V input','', '| Event | Peak mA across corners | Minimum AVDD across corners, V |',
                '| --- | ---: | ---: |']
        for event in power[0]['events']:
            rows=[p['events'][event] for p in power]
            lines.append(f"| {event.replace('_',' ')} | {span([s['peak_input_A'] for s in rows],1000)} | {span([s['rail_min_V']['av'] for s in rows])} |")
        trips=[p['trip_delay_ms'] for p in power if p['trip_delay_ms'] is not None]
        lines+=['',f'{len(trips)} of {len(power)} scenarios latched, after {span(trips)} ms. Cold and restart minima include the disabled interval.','']
    if (run/'bias_filter').exists():
        bias=result('bias_filter').get('cases',[])
        if bias:
            lines+=['## Detector bias during card writes','',
                    '| R409 population | Cathode change, mV | Supply step to 1%, ms |',
                    '| --- | ---: | ---: |']
            for key in ('fitted','trial'):
                lines.append(f"| {key.title()} | {span([r[key]['cathode_min_mV'] for r in bias])} | "
                             f"{span([r[key]['step_to_1pct_ms'] for r in bias])} |")
            lines+=['','The trial uses the R415 resistor value. Each comparison replays the same buck output and assumes steady detector leakage.','']
    recovery=result('recovery').get('cases',[])
    if recovery:
        lines+=['## Witness recovery at station 1','','| ADC | Leakage, nA | Overload, fC | Shaper through 1.45 ms | First sampled gap staying within both bands, µs |',
                '| ---: | ---: | ---: | --- | ---: |']
        for row in recovery:
            gap=row['first_tested_gap_staying_in_band_us']
            lines.append(f"| {row['channel']} | {row['leak_nA']} | {row['overload_fC']} | {row['shaper_model']} | {gap if gap is not None else 'outside at last sample'} |")
        lines+=['','Bands are ±5% amplitude at every arrival phase and a baseline displacement below 5% of the nominal minimum peak. The 25 and 160 ms points use the bounded shaper and TI first stage. These bands are comparison settings.','']
    interference=result('interference')
    if interference:
        lines+=['## Pickup at the nominal detector corner','','| Injection | Channel | Equivalent signed fC across arrival phases |','| --- | ---: | ---: |']
        for key,ch in [('corner0-edge0.05',0),('corner0-edge0.3',0),('corner0-cathode',2),('corner0-return0.003',2),('rails-write-short_write',1)]:
            row=next(r for r in interference['cases'] if r['case']==key)
            lines.append(f"| {key} | {ch} | {span(row['phase_signed_equivalent_fC_min_max'][ch])} |")
        lines+=['',f"Fault detected at {interference['fault']['ref']}. The 2 MΩ substitution changed the measured DC feedback slope to {interference['fault']['fault_ohms']/1e6:.3f} MΩ.",'']
    noise=result('midpoint_noise').get('cases',[])
    if noise:
        lines+=['## Shared midpoint noise','','| ADC | Temperature, °C | Joined RMS, mV | U5A contribution, mV | Analytical RMS, mV |','| ---: | ---: | ---: | ---: | ---: |']
        for row in noise:
            analytic=row.get('analytical_mV_RMS')
            lines.append(f"| {row['channel']} | {row['temperature_C']} | {row['joined_mV_RMS']:.3f} | {row['U5A_mV_RMS']:.3f} | {format(analytic,'.3f') if analytic is not None else 'not compared'} |")
    (run/'extended.md').write_text('\n'.join(lines)+'\n')

if __name__=='__main__':
    import sys
    write(Path(sys.argv[1]))
