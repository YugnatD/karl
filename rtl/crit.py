"""Chemin critique avec les noms VHDL : crit.py <top>"""
import json, re, sys
t = sys.argv[1]; m = next(v for k, v in json.load(open(f"rtl/build/{t}.json"))["modules"].items() if k == t)
best = {}
for n, d in m["netnames"].items():
    for i, b in enumerate(d["bits"]):
        if "$" not in n and (b not in best or len(n) > len(best[b])): best[b] = f"{n}[{i}]"
log = open(f"rtl/build/{t}.pnr.log").read(); i = log.rindex("Critical path report for clock"); seen = 0
for l in log[i:].splitlines()[:140]:
    if l.startswith("Info: Critical") and seen: break
    seen = 1; g = re.search(r"(Source|Sink) (\S+?)\.(\w+(?:\[\d+\])?)$", l)
    if not g: continue
    c = m["cells"].get(g[2].split("$PACKED")[0]) or m["cells"].get(g[2])
    nets = sorted({best[b] for v in (c["connections"].values() if c else []) for b in v if b in best}) if c else []
    print(" ".join(l.split()[1:4])[:24].ljust(24), g[1], (c["type"] if c else g[2][-50:]), nets[:5])
