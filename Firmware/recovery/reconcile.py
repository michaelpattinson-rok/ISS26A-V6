"""Deterministic reduction of source-located evidence. SQLite holds the month, RAM holds one event."""
from collections import Counter
from itertools import groupby
import json

import replay as fmt
from .reader import CLOCK, CONFIG, WINDOW, WAVE, U32

SCHEMA = """
CREATE INDEX fact_alias ON facts(alias,identity);
CREATE TABLE bindings AS SELECT alias, count(DISTINCT nullif(identity,'')) AS identities,
    CASE count(DISTINCT nullif(identity,'')) WHEN 1 THEN max(identity)
    WHEN 0 THEN printf('legacy.%08X',alias) ELSE printf('ambiguous.%08X',alias) END AS fallback
    FROM facts GROUP BY alias;
CREATE UNIQUE INDEX binding_alias ON bindings(alias);
CREATE INDEX binding_scope ON bindings(fallback);
UPDATE facts SET scope=CASE WHEN identity!='' THEN identity
    ELSE (SELECT fallback FROM bindings WHERE bindings.alias=facts.alias) END;
CREATE INDEX packet_key ON packets(alias,seq,digest);
CREATE TABLE packet_conflicts AS SELECT alias,seq,count(DISTINCT digest) AS variants
    FROM packets GROUP BY alias,seq HAVING count(DISTINCT digest)>1;
CREATE UNIQUE INDEX bad_packet ON packet_conflicts(alias,seq);
UPDATE facts SET suspect=1 WHERE seq IS NOT NULL AND EXISTS
    (SELECT 1 FROM packet_conflicts p WHERE p.alias=facts.alias AND p.seq=facts.seq);
CREATE INDEX source_key ON facts(scope,kind,k);
CREATE TABLE versions(scope TEXT, kind TEXT, k INTEGER, frame INTEGER, data BLOB,
                      copies INTEGER, suspect INTEGER, host INTEGER, card INTEGER,
                      PRIMARY KEY(scope,kind,k,frame,data)) WITHOUT ROWID;
INSERT INTO versions SELECT scope,kind,k,frame,data,count(*),min(suspect),
    max(files.medium='host'),max(files.medium!='host') FROM facts JOIN files ON facts.file=files.id
    GROUP BY scope,kind,k,frame,data;
CREATE INDEX snapshot_order ON versions(scope,k DESC,kind) WHERE kind IN ('0','1','2','3','4');
CREATE VIEW conflicts AS SELECT scope,kind,k,count(*) AS variants,max(suspect) AS disputed_packet
    FROM versions GROUP BY scope,kind,k HAVING count(*)>1 OR max(suspect)>0;
CREATE VIEW duplicates AS SELECT scope,kind,k,frame,copies FROM versions WHERE copies>1;
CREATE TABLE events(scope TEXT,id INTEGER,frame INTEGER,channel_mask INTEGER,flags INTEGER,sample INTEGER,
    frame_crossings INTEGER,station INTEGER,side INTEGER,host INTEGER,wave INTEGER,companion INTEGER,
    digest BLOB,gap_reason INTEGER,status TEXT,quality TEXT, PRIMARY KEY(scope,id)) WITHOUT ROWID;
CREATE TABLE missing(scope TEXT, population TEXT, first INTEGER, last INTEGER);
CREATE TABLE stations(scope TEXT,station INTEGER,upper_id INTEGER,lower_id INTEGER,frame INTEGER,kind TEXT);
CREATE TABLE temperatures(scope TEXT,frame INTEGER,near_centi_c INTEGER,far_centi_c INTEGER,up_centi_c INTEGER,
    quality TEXT,copies INTEGER);
CREATE TABLE gaps(scope TEXT,event INTEGER,first_frame INTEGER,reason INTEGER,quality TEXT,copies INTEGER);
CREATE TABLE boundaries(scope TEXT,kind TEXT,utc_us INTEGER,rate_hz INTEGER,event_count INTEGER,stop INTEGER,
    host INTEGER,card INTEGER,quality TEXT);
CREATE TABLE anchors(scope TEXT,frame INTEGER,accepted INTEGER,mono_us INTEGER,utc_us INTEGER,
    read_bound_us INTEGER,event_count INTEGER,config_crc TEXT,host INTEGER,card INTEGER,quality TEXT);
CREATE TABLE uncertain(scope TEXT,lo INTEGER,hi INTEGER,PRIMARY KEY(scope,lo)) WITHOUT ROWID;
CREATE VIEW provenance AS SELECT scope,kind,k AS record_key,frame,files.path,off AS byte_offset,slot,
    seq,hex(data) AS value_hex,suspect FROM facts JOIN files ON facts.file=files.id;
CREATE TABLE time_issues(scope TEXT,frame INTEGER,issue TEXT);
CREATE TABLE runs(scope TEXT PRIMARY KEY, summary TEXT);
"""


def last_snapshot(db, scope, medium):
    """Require all checksummed parts on this medium with the same boundary and configuration."""
    rows = db.execute(f"""SELECT k,kind,data,suspect FROM versions WHERE scope=? AND {medium}=1
                        AND kind IN ('0','1','2','3','4') ORDER BY k DESC,kind""", (scope,))
    for key, group in groupby(rows, key=lambda row: row[0]):
        parts = list(group)
        first = parts[0][2]
        total = first[13]
        if (len(parts) != total or any(kind != str(i) or data[:14] != first[:14] or suspect
                                       for i, (_, kind, data, suspect) in enumerate(parts))):
            continue
        values, value, shift = [], 0, 0
        for digit in b''.join(p[2][14:] for p in parts):
            value |= (digit & 127) << shift
            if digit & 128:
                shift += 7
                if shift > 63: break
            else:
                values.append(value)
                value = shift = 0
        if shift or len(values) != 26 or max(values) >= 2**64:
            continue
        buckets = ('marked', 'timed', 'upper', 'lower')
        if sum(values[18:22]) != values[8] or sum(values[22:26]) != values[13]:
            continue
        return dict(requested_by_cause=dict(zip(buckets, values[18:22])),
                    refused_by_cause=dict(zip(buckets, values[22:26])), exclusive_frame=key//3, stage=('running','capture closed','writer closed')[key%3],
                    channel_crossings=values[:8], requested_windows=values[8],
                    suppressed_event_rows=values[9], suppressed_gap_rows=values[10],
                    losses=dict(zip(('boundary','bad_adc','queue','unwritten','unconfirmed'),values[11:16])),
                    first_suppressed_frame=values[16] if values[9] else None,
                    last_suppressed_frame=values[17] if values[9] else None)
    return None


def event_rows(db, scope):
    # Merge four ordered index scans without retaining other events. Each key usually has 1..3 facts.
    import heapq
    queries = [db.execute('SELECT k,kind,frame,data,suspect FROM versions '
                          'WHERE scope=? AND kind=? AND k>0 ORDER BY k', (scope, kind))
               for kind in ('E','L','W','G')]
    for eid, records in groupby(heapq.merge(*queries, key=lambda r:r[0]), key=lambda r:r[0]):
        evidence, problems = {}, set()
        for _, kind, frame, data, suspect in records:
            if kind in evidence or suspect:
                problems.add(kind + ' conflict')
            evidence[kind] = (frame, data)
        yield combine_event(scope, eid, evidence, problems)


def combine_event(scope, eid, ev, problems):
    frame = chan = flags = sample = crossings = station = side = digest = gap = None
    host, wave, companion = (int(k in ev) for k in ('E', 'L', 'W'))
    if 'G' in ev and 'G conflict' not in problems:
        gap = fmt.GAP.unpack(ev['G'][1])[2]
    frames = {ev[k][0] for k in ('E','L','W') if k in ev}
    if len(frames) > 1:
        problems.add('trigger frame disagreement')
    elif frames:
        frame = frames.pop()
    if host and 'E conflict' not in problems:
        _, _, sample, chan, flags = fmt.EVENT.unpack(ev['E'][1])
    if wave and 'L conflict' not in problems:
        digest, crc, *signed = WAVE.unpack(ev['L'][1])
    if companion and 'W conflict' not in problems:
        _, _, wchan, crossings, wflags, wcrc = WINDOW.unpack(ev['W'][1][4:])
        if host and (chan, flags) != (wchan, wflags):
            problems.add('host and companion trigger disagree')
        if wave and digest and crc != wcrc:
            problems.add('companion and waveform CRC disagree')
        if not host:
            chan, flags = wchan, wflags
    if wave and digest and chan:
        value = signed[chan.bit_length()-1]
        if sample is None:
            sample = value
        elif sample != value:
            problems.add('host and waveform signed sample disagree')
    if wave and gap is not None and gap != 5:
        problems.add('reported lost waveform present')
    if flags is not None and chan:
        cause = flags & 0xf0
        if cause & 0x30:
            ch = chan.bit_length()-1
            if not cause & (32 if ch % 2 else 16):
                problems.add('channel and family disagree')
            station, side = ch//2+1, ch%2
        elif cause and chan != 1:
            problems.add('invalid representative channel')
    if not flags or not flags & 0xf0:
        status = 'unknown cause'
    elif flags & 0x30:
        status = 'crossing'
    else:
        status = 'control'
    if not (host or wave or companion):
        status = 'gap only'
    quality = '; '.join(sorted(problems)) or 'consistent'
    # A disagreement about whether a window was written does not erase a valid electronic crossing.
    if problems - {'G conflict', 'reported lost waveform present'}:
        # All conflicting candidates remain accessible in facts. Publish no arbitrary representative.
        status = '; '.join(sorted(problems))
        frame = chan = flags = sample = crossings = station = side = digest = None
    return (scope,eid,frame,chan,flags,sample,crossings,station,side,host,wave,companion,digest,gap,status,quality)


def missing_ranges(db, scope, population, ids, final=None):
    last = 0
    for (i,) in ids:
        if i > last+1:
            db.execute('INSERT INTO missing VALUES(?,?,?,?)', (scope,population,last+1,i-1))
        last = i
    if final is not None and final > last:
        db.execute('INSERT INTO missing VALUES(?,?,?,?)', (scope,population,last+1,final))


def coverage_intervals(db, scope, end_count, stop, anchor_count, anchor_stop):
    # A complete event-ID sequence establishes the absence of an intervening crossing.
    # A waveform's posttrigger samples alone cannot exclude a later crossing.
    last_id = last_frame = 0
    pending = None
    backwards = False
    def hole(lo, hi):
        nonlocal pending
        if hi <= lo:
            return
        if pending and lo <= pending[1]:
            pending = min(lo,pending[0]),max(hi,pending[1])
        else:
            if pending:
                db.execute('INSERT INTO uncertain VALUES(?,?,?)',(scope,*pending))
            pending = lo,hi
    for eid,frame,status in db.execute('SELECT id,frame,status FROM events WHERE scope=? ORDER BY id',(scope,)):
        if frame is None:
            continue
        if eid>last_id+1:
            hole(last_frame,frame+1)
        if frame<last_frame:
            backwards = True
            break
        if status not in ('crossing','control'):
            hole(frame,frame+1)
        last_id,last_frame = eid,frame
    limit = max(last_frame,stop or 0,anchor_stop)
    if max(end_count or 0,anchor_count)>last_id:
        hole(last_frame,limit)
    if pending:
        db.execute('INSERT INTO uncertain VALUES(?,?,?)',(scope,*pending))
    return limit,backwards


def group_stations(db, scope, radius, calibrated, valid, search_stop):
    # Retrieve the first and last candidate using the station/frame index. This also detects pileup
    # without constructing a quadratic table of candidate pairs.
    db.execute('DROP TABLE IF EXISTS temp.neighbors')
    db.execute('''CREATE TEMP TABLE neighbors(id INTEGER PRIMARY KEY, station INTEGER,side INTEGER,
                 frame INTEGER,first_id INTEGER,last_id INTEGER,complete INTEGER)''')
    sub = '''SELECT b.id FROM events b WHERE b.scope=a.scope AND b.station=a.station
             AND b.side=(1-a.side) AND b.frame BETWEEN a.frame-? AND a.frame+?
             ORDER BY b.frame {order},b.id {order} LIMIT 1'''
    complete = '''a.frame>=? AND a.frame+?<? AND a.frame-?>=coalesce((SELECT hi FROM uncertain u
                  WHERE u.scope=a.scope AND u.lo<=a.frame+? ORDER BY lo DESC LIMIT 1),0)'''
    db.execute('INSERT INTO neighbors SELECT a.id,a.station,a.side,a.frame,(' + sub.format(order='ASC')
               + '),(' + sub.format(order='DESC') + '),' + complete
               + ' FROM events a WHERE a.scope=? AND a.station IS NOT NULL',
               (radius,radius,radius,radius,radius,radius,search_stop,radius,radius,scope))
    matched = '''b.id=a.first_id AND a.first_id=a.last_id AND b.first_id=a.id AND b.last_id=a.id
                 AND a.complete AND b.complete'''
    if calibrated and valid:
        db.execute("INSERT INTO stations SELECT ?,a.station,a.id,b.id,min(a.frame,b.frame),'pair' "
                   'FROM neighbors a JOIN neighbors b ON '+matched+' WHERE a.side=0',(scope,))
    db.execute('''INSERT INTO stations SELECT ?,a.station,CASE a.side WHEN 0 THEN a.id END,
        CASE a.side WHEN 1 THEN a.id END,a.frame,CASE
        WHEN ?=0 THEN 'unresolved run'
        WHEN ?=0 THEN CASE WHEN a.first_id IS NULL THEN 'observed single' ELSE 'uncalibrated candidate' END
        WHEN NOT a.complete OR (a.first_id=a.last_id AND b.complete=0) THEN 'incomplete interval'
        WHEN a.first_id IS NULL THEN 'observed single' ELSE 'ambiguous coincidence' END
        FROM neighbors a LEFT JOIN neighbors b ON b.id=a.first_id
        WHERE NOT coalesce((''' + matched + ') AND ? AND ?,0)',(scope,int(valid),int(calibrated),
                                                               int(valid),int(calibrated)))


def decoded_quality(db):
    sql = """SELECT scope,kind,k,frame,data,copies,host,card,suspect,count(*) OVER(PARTITION BY scope,kind,k)
             FROM versions WHERE kind IN ('S','T','G','Z','A') ORDER BY scope,kind,k"""
    for scope,kind,k,frame,data,copies,host,card,suspect,variants in db.execute(sql):
        quality = 'conflict' if variants>1 or suspect else 'consistent'
        if kind=='T':
            db.execute('INSERT INTO temperatures VALUES(?,?,?,?,?,?,?)',(scope,*fmt.TEMP.unpack(data),quality,copies))
        elif kind=='G':
            db.execute('INSERT INTO gaps VALUES(?,?,?,?,?,?)',(scope,*fmt.GAP.unpack(data),quality,copies))
        elif kind=='A':
            f,accepted,mono,utc,bound,n = CLOCK.unpack(data[4:])
            db.execute('INSERT INTO anchors VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                       (scope,f,accepted,mono,utc or None,bound,n,data[:4][::-1].hex(),host,card,quality))
        elif kind=='S':
            utc,rate,*_ = fmt.START.unpack(data)
            db.execute('INSERT INTO boundaries VALUES(?,?,?,?,?,?,?,?,?)',
                       (scope,kind,utc or None,rate,None,None,host,card,quality))
        else:
            count,stop = fmt.END.unpack(data)
            db.execute('INSERT INTO boundaries VALUES(?,?,?,?,?,?,?,?,?)',
                       (scope,kind,None,None,count,stop,host,card,quality))


def config_info(row):
    bits, mode, hz, spi, first, *levels = CONFIG.unpack(row[4:])
    return {'fingerprint': row[:4][::-1].hex(), 'bits':bits, 'rate_hz':hz, 'spi_hz':spi,
            'first_drdy':first,'thresholds':levels,'marker':'GP29' if mode & 1 else 'dashboard',
            'watchdog_reboot_indicated':bool(mode & 2)}


def evaluate(db, scope, radius, calibrated, pair_rate):
    query = lambda sql, *args: db.execute(sql, (scope, *args))
    problems = []
    # Only singleton, undisputed values can establish a boundary or a scale.
    def one(kind):
        vals = list(query('SELECT data,suspect FROM versions WHERE scope=? AND kind=? AND k=0 LIMIT 2', kind))
        if len(vals)>1 or any(v[1] for v in vals):
            problems.append(kind + ' conflict')
            return None
        return vals[0][0] if vals else None
    start, end, cfg, gap0 = one('S'), one('Z'), one('C'), one('G')
    c = config_info(cfg) if cfg else None
    rates = {fmt.START.unpack(start)[1]} if start else set()
    if c:
        rates.add(c['rate_hz'])
    if len(rates)>1:
        problems.append('rate disagreement')
    identity_qualified = not scope.startswith('ambiguous.')
    if not identity_qualified or query('SELECT count(DISTINCT alias) FROM facts WHERE scope=?').fetchone()[0] > 1:
        problems.append('run identity ambiguous')
    configs = query("SELECT count(DISTINCT substr(data,1,4)) FROM versions WHERE scope=? AND kind IN ('W','A','C','0','1','2','3','4')").fetchone()[0]
    if configs > 1:
        problems.append('configuration fingerprint disagreement')
    rate = next(iter(rates)) if len(rates)==1 and 'S conflict' not in problems and 'C conflict' not in problems else None
    counts = Counter(dict(query('SELECT status,count(*) FROM events WHERE scope=? GROUP BY status')))
    maxid, event_min = query('SELECT coalesce(max(id),0),coalesce(max(frame+CASE WHEN wave=1 THEN 32 ELSE 1 END),0) '
                             'FROM events WHERE scope=?').fetchone()
    counts_z, stop = fmt.END.unpack(end) if end else (None,None)
    gap_frame = fmt.GAP.unpack(gap0)[1] if gap0 else None
    processed_min = max(event_min, gap_frame or 0)
    previous = None
    clocks = anchor_stop = anchor_count = 0
    # Capture records a latest observed edge and independently accepted prefix. T is a sensor read, not a watermark.
    for frame, data, variants in query("""SELECT frame,data,count(*) OVER(PARTITION BY k) FROM versions
                                          WHERE scope=? AND kind='A' ORDER BY k"""):
        if variants > 1:
            if 'clock anchor conflict' not in problems:
                problems.append('clock anchor conflict')
            continue
        f, accepted, mono, utc, uncertainty, produced = CLOCK.unpack(data[4:])
        if produced < anchor_count:
            problems.append('event watermark went backwards')
        anchor_stop,anchor_count = accepted,produced
        processed_min = max(processed_min,accepted)
        clocks += 1
        if previous:
            pf, pa, pm, pu, pe = previous
            error = None
            if f < pf or accepted < pa:
                problems.append('frame or accepted prefix went backwards')
                error = 'ordinal rollback'
            elif utc and pu and utc + uncertainty < pu - pe:
                error = 'provider UTC rollback'
            elif utc and pu and abs((utc-pu)-(mono-pm)) > pe+uncertainty:
                error = 'provider UTC offset changed'
            if error:
                db.execute('INSERT INTO time_issues VALUES(?,?,?)',(scope,frame,error))
        previous = f,accepted,mono,utc,uncertainty
    if end and (stop < processed_min or counts_z < max(maxid,anchor_count) or (gap_frame is not None and gap_frame != stop)):
        problems.append('footer contradicts observed extent')
    if gap_frame is not None and event_min > gap_frame:
        problems.append('evidence beyond acquisition gap')
    search_stop, disorder = coverage_intervals(db,scope,counts_z,stop,anchor_count,anchor_stop)
    if disorder:
        problems.append('event order contradicts frame order')
    # Anchor watermarks sit between IDs n and n+1. Validate their relation without expanding the IDs.
    if query("""SELECT 1 FROM anchors a LEFT JOIN events p ON p.scope=a.scope AND p.id=a.event_count
                LEFT JOIN events n ON n.scope=a.scope AND n.id=a.event_count+1 WHERE a.scope=?
                AND (p.frame>=a.accepted OR n.frame<a.accepted) LIMIT 1""").fetchone():
        problems.append('anchor contradicts event order')
    ambiguous = bool(problems)
    accepted = stop if end and not ambiguous else None
    counts_final = counts_z if end and not ambiguous else None
    missing_ranges(db,scope,'event IDs',query('SELECT id FROM events WHERE scope=? ORDER BY id'),counts_final)
    missing_ranges(db,scope,'host event IDs',query('SELECT id FROM events WHERE scope=? AND host=1 ORDER BY id'),counts_final)
    missing_ranges(db,scope,'waveform IDs',query('SELECT id FROM events WHERE scope=? AND wave=1 ORDER BY id'),counts_final)
    seqs = query('SELECT DISTINCT p.seq FROM packets p JOIN bindings b ON p.alias=b.alias '
                 'WHERE b.fallback=? ORDER BY p.seq')
    missing_ranges(db,scope,'host packet sequence',seqs)
    calibrated_here = bool(calibrated and rate and (not pair_rate or rate==pair_rate))
    group_stations(db,scope,radius if calibrated_here else 0,calibrated_here,not ambiguous,search_stop)
    grouped = dict(query('SELECT kind,count(*) FROM stations WHERE scope=? GROUP BY kind'))
    host, waves, matched, marked, timed, no_wave, no_meta = query('''SELECT sum(host),sum(wave),sum(host AND wave),
        sum((flags & 128)!=0),sum((flags & 64)!=0),sum(host AND NOT wave),sum(wave AND NOT companion)
        FROM events WHERE scope=?''').fetchone()
    science_counts = {
        'crossings': counts['crossing'],
        'control_only': counts['control'],
        'marked_ids': marked or 0,
        'timed_ids': timed or 0,
    }
    if not identity_qualified:
        science_counts = dict.fromkeys(science_counts, None)
    conn = query("SELECT kind,sum(host),sum(card) FROM versions WHERE scope=? AND kind IN ('S','Z') GROUP BY kind")
    snapshots = {medium: last_snapshot(db,scope,medium) for medium in ('host','card')}
    closed = [s for s in snapshots.values() if s and s['stage'] != 'running' and
              s['exclusive_frame'] == accepted and s['requested_windows'] == counts_final]
    totals = {tuple(s['channel_crossings']) for s in closed}
    has_snapshot = any(snapshots.values())
    if any(s and s['exclusive_frame'] == accepted and s['stage'] != 'running'
           and s['requested_windows'] != counts_final for s in snapshots.values()):
        problems.append('snapshot and footer disagree on the number of requests')
    if len(totals) > 1:
        problems.append('disputed final crossing snapshots')
    science_counts['detailed_crossings'] = science_counts['crossings']
    science_counts['crossing_count_basis'] = 'retrieved detail'
    if has_snapshot:
        science_counts['crossings'] = None
        science_counts['crossing_count_basis'] = 'open or disputed interval'
    if identity_qualified and len(totals) == 1 and not problems:
        science_counts['crossing_count_basis'] = 'closed cumulative snapshot'
        science_counts['crossings'] = sum(next(iter(totals)))
    return {'cumulative_snapshots': snapshots, 'scope':scope,'pair_calibration_applicable':calibrated_here, 'pair_radius_frames_applied':radius if calibrated_here else 0,
            'configuration':c,'sample_rate_hz':rate,'start_utc_us':fmt.START.unpack(start)[0] or None if start else None,
            'boundary_evidence':{k:{'host_versions':h,'card_versions':w} for k,h,w in conn},
            'recorded_event_count':counts_final,'observed_highest_id':maxid,'accepted_frames':accepted,
            'accepted_seconds':accepted/rate if accepted is not None and rate else None,
            'observed_minimum_exclusive_frame':processed_min,'final_interval':'closed' if accepted is not None else 'unknown',
            'duration_basis':'firmware accepted conversion count, nominal sample rate',
            'identity_qualified':identity_qualified,
            'identity_basis':('unassigned alias' if not identity_qualified else
                              'legacy alias only' if scope.startswith('legacy.') else 'boot nonce and acquisition number'),
            'unassigned_crossing_rows':0 if identity_qualified else counts['crossing'],
            **science_counts, 'unknown_cause':counts['unknown cause'],
            'stations':grouped,'clock_anchors':clocks,'crossing_search_stop':search_stop,
            'time_discontinuities':query('SELECT count(*) FROM time_issues WHERE scope=?').fetchone()[0],
            'host_event_ids':host or 0,'waveform_ids':waves or 0,'both_media_ids':matched or 0,
            'host_ids_without_retrieved_waveform':no_wave or 0,'windows_without_companion':no_meta or 0,
            'event_quality_disputes':query("SELECT count(*) FROM events WHERE scope=? AND quality!='consistent'").fetchone()[0],
            'event_status_counts':dict(counts),'problems':sorted(set(problems))}


def reduce(db, radius, calibrated=False, pair_rate=None):
    db.executescript(SCHEMA)
    decoded_quality(db)
    scopes = [v[0] for v in db.execute('SELECT DISTINCT scope FROM bindings JOIN facts USING(alias) ORDER BY scope')]
    for scope in scopes:
        db.executemany('INSERT INTO events VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', event_rows(db,scope))
    db.execute('CREATE INDEX station_clock ON events(scope,station,side,frame,id)')
    rates = {r for (r,) in db.execute("SELECT DISTINCT rate_hz FROM boundaries WHERE kind='S' AND quality='consistent'")}
    rates.update(config_info(c)['rate_hz'] for (c,) in db.execute("SELECT DISTINCT data FROM versions WHERE kind='C'"))
    applicable = calibrated and (pair_rate is not None or len(rates)==1)
    for scope in scopes:
        row = evaluate(db,scope,radius,applicable,pair_rate)
        db.execute('INSERT INTO runs VALUES(?,?)', (scope,json.dumps(row,sort_keys=True)))
    db.execute('CREATE INDEX station_list ON stations(scope,station,frame)')
