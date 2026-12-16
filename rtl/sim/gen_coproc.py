"""Donnees de tb_coproc : programmes du corpus et programmes abimes, avec les sorties attendues du simulateur (karl/isa.py).
Chaque etape : type (1 charge, 2 tour), donnees, puis attendu : led seg seg_on taches | commandes GPU | reponse."""
import os, random, sys
sys.path.insert(0, "karl"); import commands as c; from isa import *
D = "rtl/build/sim/"; os.makedirs(D, exist_ok=True); r = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 4); N = int(sys.argv[1]) if len(sys.argv) > 1 else 600
def split(p):
    """Coupe apres chaque READ complet, comme le chargement materiel."""
    out, k, s = [], [], 0
    for t in p:
        k.append(t); n = NAMES[t]
        if s == 2 or s == 1 and n not in ("LED", "SW", "BTN"): out.append(k); k, s = [], 0
        elif s == 1: s = 2
        elif n == "READ": s = 1
    return out + ([k] if k else [])
def word(v): return f"{len(v)} " + " ".join(map(str, v))
M = Machine(sw=0x1234, seed=1, cell=1, strict=False); steps = 0; bad = 0
with open(D + "coproc.txt", "w") as f:
    def expect():
        global steps
        steps += 1; f.write(f"{M.led} {M.seg & 65535} {int(M.seg_on)} {sum(1 << i for i in range(TASKS) if M.slot[i])}\n{word([x for g in M.gpu for x in g])}\n{word(M.ans)}\n"); M.gpu, M.ans = [], []
    for n in range(N):
        if r.random() < .75: p = [asm(e[1]) for e in c.make(r)[1]]
        else:                                                      # programme abime ou aleatoire
            bad += 1; p = asm(c.make(r, fam=r.choice(["anim", "react", "count", "math", "blink", "read"]))[1][0][1])
            for _ in range(r.randint(1, 4)):
                i = r.randrange(len(p) + 1); u = r.random()
                if u < .4: p[i:i] = [r.choice([r.randrange(3, 64), r.randrange(50, 54), r.randrange(59, 64)])]
                elif u < .7: del p[i:i + 1]
                else: p[i:i + 1] = [r.randrange(3, 64)]
            p = [p]
        for q in p:
            for s in split(q) or [[]]:
                if len(s) > MAXPROG + 1: s = s[:MAXPROG + 1]
                M.load(s); f.write(f"1 {word(s)}\n"); expect()
                for _ in range(r.choice([0, 1, 2, 5, 12, 30])):
                    if r.random() < .3: M.sw ^= 1 << r.randrange(16)
                    M.btn = r.randrange(32) if r.random() < .4 else 0
                    M.tick(); f.write(f"2 {M.sw} {M.btn}\n"); expect()
    f.write("0\n")
print(steps, "etapes,", bad, "programmes abimes")
