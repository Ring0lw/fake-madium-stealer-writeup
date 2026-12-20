# stringReport.py
# Made by Ring0 at 2026-12-20
# Updated at 2026-12-20

import json, sys, collections
src, dst = sys.argv[1], sys.argv[2]
esc = lambda s: s.encode('unicode_escape').decode()
tot = fail = 0; allstr = collections.Counter(); per = []
for l in open(src):
    o = json.loads(l); tot += len(o['sites']); fail += len(o['fail'])
    per.append(o)
    for s in o['sites']: allstr[s[3]] += 1
    for v in o['statics'].values(): allstr[v] += 0
per.sort(key=lambda o: o['cls'])
with open(dst, 'w') as f:
    for o in per:
        if not o['sites'] and not o['fail']: continue
        f.write('=== %s  sites=%d fail=%d partial=%s\n' % (esc(o['cls']), len(o['sites']), len(o['fail']), o.get('partial')))
        bym = collections.OrderedDict()
        for mn, md, pc, s in sorted(o['sites'], key=lambda x: (x[0], x[1], x[2])): bym.setdefault((mn, md), []).append((pc, s))
        for (mn, md), ss in bym.items():
            f.write('  -- %s %s\n' % (esc(mn), md[:90]))
            for pc, s in ss: f.write('     %6d  %s\n' % (pc, json.dumps(s, ensure_ascii=False)))
print('sites ok', tot, 'fail', fail, 'unique', len(allstr))
with open(dst + '.uniq', 'w') as f:
    for s, c in sorted(allstr.items()): f.write('%4d  %s\n' % (c, json.dumps(s, ensure_ascii=False)))
