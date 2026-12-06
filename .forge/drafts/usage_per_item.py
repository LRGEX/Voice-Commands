import json, glob, os, re, collections, sys
d = sys.argv[1]
per = collections.defaultdict(collections.Counter)
for f in glob.glob(os.path.join(d, "*.jsonl")):
    role = item = None
    cost = rs = out = calls = 0
    for line in open(f, encoding="utf-8", errors="replace"):
        if role is None:
            m = re.search(r"ROLE (?:\u2014|—) (Investigator|Builder|Auditor)", line)
            if m: role = m.group(1).lower()
        if item is None:
            m = re.search(r"items/([a-z0-9.-]+)/\d\d-", line)
            if m: item = m.group(1)
        if '"usage"' in line and '"cost"' in line:
            m = re.search(r'"usage":\{[^{}]*"cost":\{[^{}]*"total":([0-9.e-]+)', line)
            m2 = re.search(r'"output":(\d+)[^{}]*"reasoning":(\d+)', line)
            if m: cost += float(m.group(1)); calls += 1
            if m2: out += int(m2.group(1)); rs += int(m2.group(2))
    c = per[item or "?"]
    c[(role or "?") + "$"] += cost; c["$"] += cost; c["calls"] += calls; c["runs"] += 1
    c["reasoning"] += rs; c["out"] += out
rows = sorted(per.items(), key=lambda kv: kv[0])
for it, c in rows:
    print(f"{it:38s} ${c['$']:.3f}  runs={c['runs']:2d} calls={c['calls']:4d}  inv=${c['investigator$']:.2f} bld=${c['builder$']:.2f} aud=${c['auditor$']:.2f}  reas={100*c['reasoning']/max(1,c['out']):.0f}%")
print("TOTAL", round(sum(c["$"] for _, c in rows), 2))
