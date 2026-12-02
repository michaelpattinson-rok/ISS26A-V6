"""Independent re-check of the P1 order files against the KiCad source boards (20 Nov 2026).
Recomputes every CPL row from the source footprints; checks BOM/CPL parity, side, position, rotation consistency per LCSC,
missing placements, and lists pad-1 locations for the polarity checklist."""
import csv, json, math, re, sys, collections

def sexpr_footprints(path):
    txt = open(path, encoding='utf-8').read()
    out = []
    for m in re.finditer(r'\n\t\(footprint "([^"]+)"', txt):
        i = m.start() + 2; depth = 0; j = i
        while True:
            c = txt[j]
            if c == '(':
                depth += 1
            elif c == ')':
                depth -= 1
                if depth == 0: break
            elif c == '"':
                j += 1
                while txt[j] != '"':
                    if txt[j] == '\\': j += 1
                    j += 1
            j += 1
        blk = txt[i:j + 1]
        fp = m.group(1)
        layer = re.search(r'^\t\t\(layer "([^"]+)"\)', blk, re.M).group(1)
        at = re.search(r'^\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', blk, re.M)
        x, y, r = float(at.group(1)), float(at.group(2)), float(at.group(3) or 0)
        ref = re.search(r'\(property "Reference" "([^"]*)"', blk).group(1)
        val = re.search(r'\(property "Value" "([^"]*)"', blk).group(1)
        attr = re.search(r'^\t\t\(attr ([^)]*)\)', blk, re.M)
        attrs = attr.group(1).split() if attr else []
        dnp = bool(re.search(r'^\t\t\(dnp yes\)', blk, re.M)) or 'dnp' in attrs
        pads = []
        for pm in re.finditer(r'\(pad "([^"]*)" (\w+) (\w+)\s*\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', blk):
            px, py = float(pm.group(4)), float(pm.group(5))
            t = math.radians(r)
            ax = x + px * math.cos(t) + py * math.sin(t)
            ay = y - px * math.sin(t) + py * math.cos(t)
            pads.append((pm.group(1), pm.group(2), ax, ay))
        out.append(dict(fp=fp.split(':')[-1], layer=layer, x=x, y=y, rot=r, ref=ref, val=val, attrs=attrs, dnp=dnp, pads=pads))
    return out

def read_bom(path):
    rows = list(csv.DictReader(open(path, encoding='utf-8-sig')))
    m = {}
    for r in rows:
        for d in r['Designator'].split(','):
            d = d.strip()
            if d: m.setdefault(d, []).append((r['JLCPCB Part #'].strip(), r['Comment'], r['Footprint']))
    return rows, m

def read_cpl(path):
    rows = list(csv.DictReader(open(path, encoding='utf-8-sig')))
    return {r['Designator']: dict(x=float(r['Mid X'].replace('mm', '')), y=float(r['Mid Y'].replace('mm', '')),
                                  side=r['Layer'], rot=float(r['Rotation'])) for r in rows}, rows

if __name__ == '__main__':
    bom_rows, bom = read_bom('PANEL_P1_BOM.csv')
    cpl, cpl_rows = read_cpl('PANEL_P1_CPL.csv')
    rules = json.load(open('rules.json'))['entries']
    src = {}
    for f in sexpr_footprints('main.kicad_pcb'):
        src[f['ref']] = dict(f, board='main', panel_ref=f['ref'], dx=0.0)
    for f in sexpr_footprints('half.kicad_pcb'):
        pr = re.sub(r'(\D+)(\d+)', lambda m: m.group(1) + str(int(m.group(2)) + 20000), f['ref'])
        src[pr] = dict(f, board='half', panel_ref=pr, dx=33.85)
    issues = collections.defaultdict(list)
    # parity
    dup_bom = [d for d, v in bom.items() if len(v) > 1]
    dup_cpl = len(cpl_rows) - len(cpl)
    if dup_bom: issues['BOM designator on more than one line'] += dup_bom
    if dup_cpl: issues['duplicate CPL rows'].append(dup_cpl)
    if set(bom) - set(cpl): issues['in BOM, not in CPL'] += sorted(set(bom) - set(cpl))
    if set(cpl) - set(bom): issues['in CPL, not in BOM'] += sorted(set(cpl) - set(bom))
    for d, v in bom.items():
        if not re.fullmatch(r'C\d+', v[0][0]): issues['bad LCSC code'].append((d, v[0][0]))
    # source coverage: every source footprint with pads that is not DNP / board-only should be placed
    for pr, f in src.items():
        smd_or_th = [p for p in f['pads'] if p[1] in ('smd', 'thru_hole')]
        placeable = smd_or_th and not f['dnp'] and 'board_only' not in f['attrs'] and 'exclude_from_bom' not in f['attrs']
        if placeable and pr not in cpl:
            issues['source part with pads, not DNP/board-only, but not placed'].append((pr, f['fp'], f['val'], f['attrs']))
        if f['dnp'] and pr in cpl:
            issues['DNP part is in CPL'].append(pr)
    # per row
    impl = collections.defaultdict(list)
    table = []
    for d, c in sorted(cpl.items()):
        f = src.get(d)
        if f is None:
            issues['CPL ref not in source boards'].append(d); continue
        side = 'Top' if f['layer'] == 'F.Cu' else 'Bottom'
        if side != c['side']: issues['side mismatch'].append((d, side, c['side']))
        ex, ey = f['x'] + f['dx'], -f['y']
        dist = math.hypot(ex - c['x'], ey - c['y'])
        if dist > 0.01: issues['position differs from source footprint origin > 0.01 mm'].append((d, round(dist, 4)))
        th = f['rot']
        corr = ((c['rot'] - th) if side == 'Top' else (c['rot'] - (180 - th))) % 360
        lcsc = bom.get(d, [('?', '', '')])[0][0]
        impl[lcsc].append((d, corr, f['fp'], side))
        # pad-1 location relative to centroid, in the JLC view (bottom viewed from below: mirror x)
        p1 = [p for p in f['pads'] if p[0] in ('1', 'A1', 'A')]
        if p1:
            dx = p1[0][2] - f['x']; dy = -(p1[0][3] - f['y'])
            if side == 'Bottom': dx = -dx
        else:
            dx = dy = float('nan')
        table.append(dict(ref=d, board=f['board'], side=side, lcsc=lcsc, value=bom.get(d, [('', '', '')])[0][1][:40], fp=f['fp'],
                          kicad_rot=th, cpl_rot=c['rot'], implied_corr=corr,
                          rule_corr=rules.get(lcsc, {}).get('correction'), rule_level=rules.get(lcsc, {}).get('level', 'NO ENTRY'),
                          pad1_dx=round(dx, 3), pad1_dy_up=round(dy, 3)))
    for lcsc, lst in impl.items():
        cs = sorted({round(x[1], 3) % 360 for x in lst})
        if len(cs) > 1: issues['same LCSC part placed with different corrections'].append((lcsc, [(x[0], x[1], x[3]) for x in lst]))
        rc = rules.get(lcsc, {}).get('correction')
        if rc is not None and len(cs) == 1 and abs(((cs[0] - rc) + 180) % 360 - 180) > 0.01:
            issues['CPL correction differs from rules.json (table stale or CPL edited)'].append((lcsc, rules[lcsc].get('value'), 'cpl', cs[0], 'rules', rc, rules[lcsc]['level'], [x[0] for x in lst]))
        if rc is None: issues['LCSC with no rules.json entry'].append((lcsc, [x[0] for x in lst]))
    with open('P1_placement_table.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(table[0])); w.writeheader(); w.writerows(table)
    print('BOM lines', len(bom_rows), 'BOM refs', len(bom), 'CPL rows', len(cpl_rows), 'source footprints', len(src))
    print('CPL top', sum(c['side'] == 'Top' for c in cpl.values()), 'bottom', sum(c['side'] == 'Bottom' for c in cpl.values()))
    for k, v in issues.items():
        print('\n##', k, len(v))
        for x in v[:60]: print('  ', x)
    if not issues: print('NO ISSUES')
