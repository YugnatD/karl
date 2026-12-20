"""Precision des programmes, jugee sur leur EFFET dans le simulateur : formulations reservees au test (par famille) et phrases ecrites a la main."""
import random, sys, collections
from pathlib import Path
import torch
import commands
from isa import ID, NAMES, asm, same
from encode_corpus import prompt, SP
from tokenizer import Tokenizer, encode_with, NSPECIAL
TK = Tokenizer(); GOT = ID["GOT"]
def enc(b): return encode_with(TK.pieces, b).tolist()
@torch.no_grad()
def generate(m, ids, stop, G, bs=256):
    """Complete chaque prompt en greedy ; stop(token) termine la ligne."""
    res = [None] * len(ids); order = sorted(range(len(ids)), key=lambda i: len(ids[i]))
    for a in range(0, len(ids), bs):
        b = order[a:a + bs]; P = torch.tensor([len(ids[i]) for i in b]).cuda(); x = torch.zeros(len(b), int(P.max()) + G, dtype=torch.long, device="cuda"); r = torch.arange(len(b)).cuda(); end = torch.zeros(len(b), dtype=torch.bool, device="cuda")
        for j, i in enumerate(b): x[j, :len(ids[i])] = torch.tensor(ids[i])
        for s in range(G):
            t = m(x[:, :int(P.max()) + s])[r, P + s - 1].argmax(-1); x[r, P + s] = t; end |= stop(t)
            if end.all(): break
        for j, i in enumerate(b): res[i] = x[j, len(ids[i]):len(ids[i]) + s + 1].tolist()
    return res
def program(o):
    k = []
    for t in o:
        if not 2 < t < NSPECIAL or t == GOT: break
        k.append(t)
        if len(k) > 1 and k[-2] == ID["READ"] and t not in (ID["SW"], ID["LED"], ID["BTN"]) or len(k) > 2 and k[-3] == ID["READ"]: break      # la suite vient de la carte
    return k
def programs(m, ids): return [program(o) for o in generate(m, ids, lambda t: (t < 3) | (t >= NSPECIAL) | (t == GOT), 66)]
def text(k): return " ".join(NAMES[i] for i in k) or "-"
def command_accuracy(m, n=1000, seed=5, show=0):
    r = random.Random(seed); ex = [commands.make(r, True) for _ in range(n)]; out = programs(m, [[0] + enc(prompt(e)) for _, e in ex]); fam = collections.defaultdict(list); bad = []
    for (f, e), o in zip(ex, out):
        w = asm(e[-1][1]); fam[f].append(same(w, o))
        if not fam[f][-1]: bad.append((e[-1][0], e[-1][1] or "-", text(o)))
    rd = [e for _, e in (commands.make(r, True, f) for f in ("read", "math") * (n // 8)) if e[0][2] is not None]                  # reponse apres lecture : exacte ou equivalente en nombres
    ans = generate(m, [[0] + enc(prompt(e, True)) for e in rd], lambda t: t < 3, 60); hit = []
    for e, o in zip(rd, ans):
        s = TK.decode(o).split("<end>")[0]; N = lambda s: "".join(c if c.isdigit() or c == "-" else " " for c in s).split(); w = e[0][3]
        hit.append(s == w or (N(s) == N(w) and e[0][1].startswith("SET")))
        if not hit[-1]: bad.append((e[0][0] + " [" + e[0][2] + "]", w, s))
    for b in bad[:show]: print("  ERREUR", *b, sep=" | ")
    return {"tout": round(sum(map(sum, fam.values())) / n, 4), **{k: round(sum(v) / len(v), 3) for k, v in sorted(fam.items())}, "reponse": round(sum(hit) / len(hit), 4)}
def story(n=110):
    """Fin d'histoire a mettre avant une demande : la carte garde le contexte."""
    import numpy as np
    d = np.fromfile(Path(__file__).parent.parent / "data/v21/valid.bin", np.uint16)[:5000]; e = int(np.flatnonzero(d[200:] == 0)[0]) + 200; return d[e - n:e].tolist()
def hand(m, show=False, f="handtest.txt", pre=()):
    T = [l.strip().rsplit(" = ", 1) for l in open(Path(__file__).parent / f) if l.strip() and l[0] != "#"]
    out = programs(m, [list(pre) + [0] + enc(prompt([(q, "", None, "")])) for q, _ in T]); ok = 0
    for (q, w), o in zip(T, out):
        h = any(same([] if v == "-" else asm(v), o) for v in w.split(" || ")); ok += h
        if show and not h: print("  ", q, "|", w, "|", text(o))
    return f"{ok}/{len(T)}"
if __name__ == "__main__":                # evalcmd.py <ckpt> [final] ; un checkpoint affine (--qat) est juge en arithmetique entiere, comme sur la carte
    from model import Karl, Config
    k = torch.load(sys.argv[1], map_location="cpu")
    if k.get("scales"):
        from export import load, export, IntKarl
        q, _ = load(sys.argv[1], "cuda"); m = IntKarl(export(q, k["scales"])); n = 600
    else: m = Karl(Config(**k["cfg"])).cuda(); m.load_state_dict(k["model"]); n = 2000
    print(command_accuracy(m, n, show=25)); print("phrases ecrites a la main :", hand(m, True)); print("les memes juste apres une histoire :", hand(m, pre=story()))
    if "final" in sys.argv: print("second jeu, jamais utilise pour corriger :", hand(m, True, "handtest2.txt")); print("troisieme jeu, idem :", hand(m, f="handtest3.txt"))
