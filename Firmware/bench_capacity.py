"""Project storage from one uninterrupted measured workload and its two recovered exports."""
import argparse
import csv
import json
import math
from pathlib import Path


def project(summary, seconds, conversions, host_growth, card_growth, host_available, card_available):
    if not math.isfinite(seconds) or seconds<=0 or min(conversions,host_growth,card_growth,host_available,card_available)<=0:
        raise ValueError('Provide positive measured duration, conversion count, growth and usable space')
    if len(summary['runs'])!=1:
        raise ValueError('Use separate exports for a single instrument run')
    run=summary['runs'][0]
    concerns=[]
    if summary['issues'] or summary['conflicting_fact_keys'] or run['problems']:
        concerns.append('Resolve retrieval or record discrepancies')
    if run['final_interval']!='closed' or conversions!=run['accepted_frames']:
        concerns.append('Independent conversion count or closed interval disagrees with recovery')
    if run['host_ids_without_retrieved_waveform'] or run['windows_without_companion'] or run['event_quality_disputes']:
        concerns.append('Resolve missing waveforms, identity or cause')
    if not run['identity_qualified'] or not run['both_media_ids']:
        concerns.append('Verify both exports and run identity')
    media={}
    for name,growth,free in [('host',host_growth,host_available),('card',card_growth,card_available)]:
        daily=growth*86400/seconds
        media[name]=dict(bytes_per_day=daily,bytes_30_days=math.ceil(30*daily),
                         margin_bytes=free-math.ceil(30*daily))
        if free<=30*daily: concerns.append(name+' has insufficient 30 day allowance')
    return dict(scope=run['scope'],elapsed_s=seconds,accepted_frames=run['accepted_frames'],
                events_per_elapsed_s=run['crossings']/seconds,media=media,unresolved=concerns)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('summary',type=Path)
    parser.add_argument('sheet',type=Path,help='Completed bench run CSV')
    parser.add_argument('run_id',help='Unique bench run ID in that sheet')
    args=parser.parse_args()
    with args.sheet.open(newline='') as stream:
        matches=[r for r in csv.DictReader(stream) if r['run_id']==args.run_id]
    if len(matches)!=1 or not args.run_id.strip():
        parser.error('Supply one unique, nonempty run ID')
    r=matches[0]
    summary=json.loads(args.summary.read_text())
    try:
        result=project(summary,float(r['elapsed_s']),int(r['independent_slots']),
                       int(r['host_growth_bytes']),int(r['card_growth_bytes']),
                       int(r['host_usable_bytes']),int(r['card_usable_bytes']))
        recovered=summary['runs'][0]
        checks=[('valid_frames',recovered['accepted_frames']),('drdy_edges',int(r['independent_slots'])),
                ('word_bits',recovered['configuration']['bits']),('capture_rate_Hz',recovered['sample_rate_hz'])]
        for field,expected in checks:
            if int(r[field])!=expected: result['unresolved'].append('Check '+field+' against capture and independent clock')
        if r['condition']=='interrupted_write': result['unresolved'].append('Use an uninterrupted workload for capacity')
    except (TypeError,ValueError,KeyError) as exc:
        parser.error(f'Incomplete or invalid measurement for {args.run_id}: {exc}')
    print(json.dumps(dict(run_id=args.run_id,condition=r['condition'],**result),indent=2))
