"""Recover V6 recordings from the retrieved media. Inputs are opened only for reading."""
import argparse
import csv
import hashlib
import json
import os
import tempfile
from pathlib import Path
import sqlite3
import sys
import time
import zlib

import replay as fmt
from recovery import reader, reconcile


def inputs(host, card):
    paths = {}
    for medium, names in [('host', host), ('card', card)]:
        for name in names:
            if not name.exists():
                raise ValueError(f'input does not exist: {name}')
            candidates = sorted(name.rglob('*')) if name.is_dir() else [name]
            matched = False
            for path in candidates:
                if not path.is_file():
                    continue
                ext = path.suffix.lower()
                if medium == 'host' and (ext == '.csv' or not name.is_dir()):
                    kind = 'host'
                elif medium == 'card' and ext in ('.bin','.idx'):
                    kind = 'index' if ext == '.idx' else 'card'
                elif medium=='card' and not name.is_dir():
                    with path.open('rb') as source:
                        magic=source.read(4)
                    if magic not in (fmt.MAGIC,b'V6IX'):
                        raise ValueError(f'unrecognized card file: {path}')
                    kind='index' if magic==b'V6IX' else 'card'
                else:
                    continue
                path = path.resolve()
                if path in paths and paths[path] != kind:
                    raise ValueError(f'input assigned to two formats: {path}')
                paths[path] = kind
                matched = True
            if not matched:
                raise ValueError(f'no matching {medium} exports in {name}')
    if not paths:
        raise ValueError('supply at least one host export or card path')
    return sorted(paths.items())


def index(args):
    if args.pair_frames < 0 or args.pair_frames > 32767 or (args.pair_frames and not args.calibration.strip()):
        raise ValueError('use 0..32767 frames and supply --calibration for a nonzero coincidence interval')
    target = args.out.resolve()
    for path in [*args.host,*args.card]:
        if path.is_dir() and target.is_relative_to(path.resolve()):
            raise ValueError(f'output must be outside input directory {path}')
    sources = inputs(args.host, args.card)
    if args.out.is_symlink() or target.exists():
        raise FileExistsError(f'output already exists: {args.out}')
    target.parent.mkdir(parents=True,exist_ok=True)
    published = []
    with tempfile.TemporaryDirectory(dir=target.parent,prefix='.v6-recover-') as scratch:
        stage = Path(scratch)
        old_tmp = os.environ.get('SQLITE_TMPDIR')
        os.environ['SQLITE_TMPDIR'] = str(stage)
        try:
            summary = build_index(args,sources,stage)
        finally:
            if old_tmp is None:
                del os.environ['SQLITE_TMPDIR']
            else:
                os.environ['SQLITE_TMPDIR'] = old_tmp
        # mkdir claims the name exclusively, including against another indexing process.
        target.mkdir()
        try:
            for name in ('evidence.sqlite','summary.json'):
                src, dst = stage/name, target/name
                # Exclusive placeholder plus same-volume rename also works on exFAT.
                with dst.open('xb') as placeholder:
                    published.append((dst,os.fstat(placeholder.fileno())))
                os.replace(src,dst)
                published[-1] = dst,dst.stat()
        except BaseException:
            for dst,stat in published:
                if dst.exists() and os.path.samestat(dst.stat(),stat):
                    dst.unlink()
            if not any(target.iterdir()):
                target.rmdir()
            raise
    manifest = target/'summary.json'
    runs = summary['runs']
    for r in runs:
        seconds = r['accepted_seconds']
        extent = f"{seconds:g} s counted" if seconds is not None else f"extent unresolved, observed through exclusive frame {r['observed_minimum_exclusive_frame']}"
        if not r['identity_qualified']:
            print(f"{r['scope']}   {r['unassigned_crossing_rows']} unassigned crossing rows, excluded from totals")
            continue
        print(f"{r['scope']}   {r['crossings']} resolved crossings   {r['control_only']} control IDs   "
              f"{r['waveform_ids']} retrieved windows   {extent}")
    print(f"{len(sources)} source files, {summary['issues']} import issues, "
          f"{summary['conflicting_fact_keys']} disputed fact keys. {manifest}")
    return summary


def build_index(args, sources, stage):
    start = time.monotonic()
    manifest = stage/'summary.json'
    with sqlite3.connect(stage/'evidence.sqlite') as db:
        db.execute('PRAGMA user_version=1')
        db.execute('PRAGMA temp_store=FILE')
        db.execute('PRAGMA cache_size=-32768')
        db.executescript(reader.SCHEMA)
        for path, medium in sources:
            reader.read_source(db,path,medium)
            db.commit()
        reconcile.reduce(db,args.pair_frames,bool(args.calibration.strip()),args.pair_rate)
        db.commit()
        runs = [json.loads(j) for (j,) in db.execute('SELECT summary FROM runs ORDER BY scope')]
        files = [dict(zip(('path','medium','bytes','sha256'), row)) for row in
                 db.execute('SELECT path,medium,bytes,sha256 FROM files ORDER BY path')]
        n = lambda sql: db.execute(sql).fetchone()[0]
        sources_dir = Path(__file__).resolve().parent
        software = {p: hashlib.sha256((sources_dir/p).read_bytes()).hexdigest()
                    for p in ('recover.py','replay.py','recovery/reader.py','recovery/reconcile.py')}
        summary = {'format':1,'software_sha256':software,'files':files,'runs':runs,'pair_radius_frames':args.pair_frames,
                   'calibration':args.calibration or None,'pair_rate_hz':args.pair_rate,'issues':n('SELECT count(*) FROM issues'),
                   'conflicting_fact_keys':n('SELECT count(*) FROM conflicts'),
                   'conflicting_packet_sequences':n('SELECT count(*) FROM packet_conflicts'),
                   'matching_extra_fact_copies':n('SELECT coalesce(sum(copies-1),0) FROM duplicates'),
                   'elapsed_seconds':round(time.monotonic()-start,3)}
    summary['status'] = ('no usable records' if not runs else 'recovered with qualifications' if
                         summary['issues'] or summary['conflicting_fact_keys'] or
                         any(r['problems'] or r['event_quality_disputes'] or r['final_interval']=='unknown'
                             or not r['identity_qualified'] for r in runs) else 'recovered')
    manifest.write_text(json.dumps(summary,indent=2)+'\n')
    return summary


def extract(args, dest):
    # Open the evidence DB read-only. Recover directly from any matching original block.
    with sqlite3.connect(args.db.resolve().as_uri()+'?mode=ro',uri=True) as db:
        sql = "SELECT frame,substr(data,1,32) FROM versions WHERE scope=? AND kind='L' AND k=?"
        params = [args.run,args.event]
        if args.sha256:
            sql += ' AND substr(data,1,32)=?'
            params.append(bytes.fromhex(args.sha256))
        if args.frame is not None:
            sql += ' AND frame=?'
            params.append(args.frame)
        versions = db.execute(sql+' LIMIT 2',params).fetchall()
        if len(versions)!=1:
            raise ValueError('waveform missing or disputed; select a recorded SHA256 and trigger frame')
        frame,digest = versions[0]
        for name, offset, alias in db.execute("""SELECT path,off,alias FROM facts JOIN files ON files.id=facts.file
                WHERE scope=? AND k=? AND kind='L' ORDER BY path,off""",(args.run,args.event)):
            try:
                with Path(name).open('rb') as f:
                    f.seek(offset)
                    header = f.read(fmt.HEADER.size)
                    if len(header) != fmt.HEADER.size:
                        continue
                    magic,kind,r,e,t,size,crc = fmt.HEADER.unpack(header)
                    if (magic,r,e,t) != (fmt.MAGIC,alias,args.event,frame) or kind not in (1,2) or size>fmt.RAW_SIZE:
                        continue
                    payload = f.read(size)
                    if len(payload)!=size or zlib.crc32(header[:23]+payload)!=crc:
                        continue
                    raw = fmt.decode_wave(kind,payload)
                    if hashlib.sha256(raw).digest()!=digest:
                        continue
            except (OSError,ValueError,zlib.error):
                continue
            out = csv.writer(dest)
            out.writerow(['frame',*[f'CH{i}' for i in range(8)]])
            for i in range(64):
                out.writerow([frame-32+i,*[int.from_bytes(raw[p:p+3],'little',signed=True)
                                            for p in range(i*24,i*24+24,3)]])
            return
    raise ValueError('source block unavailable or changed since indexing')


VIEWS = {
    'event-evidence': ('facts JOIN files ON files.id=facts.file',
                       'scope,k,kind,data,path,off,slot,seq,suspect','k,kind,path,off,slot'),
    'waveforms': ('versions',"scope,k AS event,frame,lower(hex(substr(data,1,32))) AS sha256,copies",'k,frame,data'),
    'events': ('events', "scope,id,frame,channel_mask,flags,sample,frame_crossings,station,side,host,wave,"
               "companion,gap_reason,status,quality,(scope NOT LIKE 'ambiguous.%') AS include_in_run_counts", 'id'),
    'stations': ('stations',"scope,station,upper_id,lower_id,frame,kind,(scope NOT LIKE 'ambiguous.%') AS include_in_run_counts",'frame,station,upper_id,lower_id'),
    'temperatures': ('temperatures','*','frame,near_centi_c,far_centi_c,up_centi_c'),
    'gaps': ('gaps','*','event,first_frame,reason'),
    'anchors': ('anchors','*','mono_us,frame,utc_us'),
    'boundaries': ('boundaries','*','kind,rate_hz,stop'),
    'missing': ('missing','*','population,first'),
    'conflicts': ('conflicts','*','kind,k'),
    'provenance': ('provenance','*','kind,record_key,path,byte_offset,slot'),
    'time-issues': ('time_issues','*','frame,issue'),
    'issues': ('issues JOIN files ON files.id=issues.file','path,off,length,issue','path,off'),
    'notes': ('notes JOIN files ON files.id=notes.file','path,off,absolute_ms,mission_ms,topic,content','path,off'),
}


def show(args):
    table, fields, order = VIEWS[args.table]
    where, params = [], []
    if args.table=='event-evidence':
        where.append("kind IN ('E','W')")
    elif args.table=='waveforms':
        where.append("kind='L'")
    if args.run:
        if args.table in ('issues','notes'):
            raise ValueError('file level issues and notes have no authenticated run identity')
        where.append('scope=?')
        params.append(args.run)
    if args.event is not None:
        if args.table=='events':
            where.append('id=?')
        elif args.table in ('event-evidence','waveforms'):
            where.append('k=?')
        elif args.table=='provenance':
            where.append("kind IN ('E','W','L','G') AND record_key=?")
        else:
            raise ValueError('--event is available for events, event-evidence, waveforms and provenance')
        params.append(args.event)
    sql = f'SELECT {fields} FROM {table}'
    if where:
        sql += ' WHERE '+' AND '.join(where)
    sql += ' ORDER BY '+('scope,' if not args.run and args.table not in ('issues','notes') else '')+order
    with sqlite3.connect(args.db.resolve().as_uri()+'?mode=ro',uri=True) as db:
        rows = db.execute(sql,params)
        out = csv.writer(sys.stdout)
        if args.table=='event-evidence':
            out.writerow(['scope','id','source_kind','frame','channel_mask','flags','signed_sample',
                          'frame_crossings','config_crc','raw_block_crc','path','byte_offset','batch_slot',
                          'packet_sequence','disputed_packet'])
            for scope,eid,kind,data,*origin in rows:
                if kind=='E':
                    _,frame,signed,chan,flags=fmt.EVENT.unpack(data)
                    out.writerow([scope,eid,kind,frame,chan,flags,signed,None,None,None,*origin])
                else:
                    _,frame,chan,crossings,flags,crc=reader.WINDOW.unpack(data[4:])
                    out.writerow([scope,eid,kind,frame,chan,flags,None,crossings,data[:4][::-1].hex(),
                                  f'{crc:08x}',*origin])
        else:
            out.writerow([c[0] for c in rows.description])
            out.writerows(rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='action',required=True)
    build=commands.add_parser('index',help='index all exports into a new directory')
    build.add_argument('--host',type=Path,action='append',default=[],help='provider CSV or directory; repeatable')
    build.add_argument('--card',type=Path,action='append',default=[],help='card directory, BIN or IDX; repeatable')
    build.add_argument('--out',type=Path,required=True,help='new output directory')
    build.add_argument('--pair-frames',type=int,default=0,help='symmetric station coincidence radius; default same frame')
    build.add_argument('--calibration',default='',help='measured interval identifier, required to confirm any pair')
    build.add_argument('--pair-rate',type=int,choices=(4000,16000,32000),help='apply the calibration only at this rate')
    listing=commands.add_parser('show',help='stream a decoded evidence table to CSV')
    listing.add_argument('db',type=Path)
    listing.add_argument('table',choices=sorted(VIEWS),metavar='TABLE',help=', '.join(sorted(VIEWS)))
    listing.add_argument('--run')
    listing.add_argument('--event',type=int)
    wave=commands.add_parser('extract',help='print one verified signed waveform as CSV')
    wave.add_argument('db',type=Path)
    wave.add_argument('--run',required=True)
    wave.add_argument('--event',type=int,required=True)
    wave.add_argument('--sha256',help='explicitly select one retrieved signed waveform variant')
    wave.add_argument('--frame',type=int,help='select its trigger frame when the same ID was reused')
    args=parser.parse_args()
    try:
        if args.action=='index':
            index(args)
        elif args.action=='show':
            show(args)
        else:
            extract(args,sys.stdout)
    except (ValueError,OSError,sqlite3.Error) as e:
        parser.exit(2,f'{parser.prog}: {e}\n')


if __name__=='__main__':
    main()
