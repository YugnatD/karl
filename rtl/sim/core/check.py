"""check.py ckpt [nb tokens traces] [longueur] : circuit (Verilator) contre reference entiere, valeur par valeur."""
import subprocess, sys, numpy as np, torch
sys.path.insert(0, "karl"); from export import *
import os; B = os.environ.get("OUT", "rtl/build/core"); m, k = load(sys.argv[1], "cuda"); NT = int(sys.argv[2]); NL = int(sys.argv[3])
D = {n: torch.from_numpy(np.fromfile(f"data/v21/{n}.bin", np.uint16)[:400000].astype(np.int64)) for n in ("valid", "cmd_train")}
S = k.get("scales") or calibrate(m, [D["valid"][i * 12288:(i + 1) * 12288].view(48, 256).cuda() for i in range(4)] + [D["cmd_train"][i * 12288:(i + 1) * 12288].view(48, 256).cuda() for i in range(2)])
torch.manual_seed(0); P = export(m, S); I = IntKarl(P); open(f"{B}/karl.img", "wb").write(image(P))
def sim(tok, trace):
    open(f"{B}/tok.txt", "w").write("\n".join("%d %d %d" % t for t in tok)); r = subprocess.run([f"{B}/obj_dir/Vkarl_core", f"{B}/karl.img", f"{B}/tok.txt", str(int(trace))], capture_output=True, text=True); print(r.stderr.strip().splitlines()[-1]); return r.stdout.splitlines()
ids = D["cmd_train"][:NL].tolist(); ok = True; rnd = 0x2545F491
if NT:
    out = sim([(t, 1, i % 2) for i, t in enumerate(ids[:NT])], True); tr = {}; y = I.forward(torch.tensor([ids[:NT]]).cuda(), tr)[0]; L = P["c"].layers; blocks = "\n".join(out).split("T ")[1:]
    for t in range(NT):
        g = {}; o = None
        for l in blocks[t].splitlines()[1:]:
            q = l.split()
            if q[0] == "O": o = int(q[1])
            else: g.setdefault(int(q[0]), []).append((int(q[1]), int(q[2])))
        v = lambda n: tr[n][0, t].flatten().tolist(); hv = lambda n: tr[n][0, :, t].flatten().tolist(); best, z, rnd = I.pick(y[t], t % 2 == 1, rnd)
        E = {"emb": (0, v("emb")), "x": (1, sum((v(f"{i}.x1") + v(f"{i}.x2") for i in range(L)), [])), "v": (5, sum((hv(f"{i}.v") for i in range(L)), [])),
             "h/o/f": (2, sum((v(f"{i}.h1") + v(f"{i}.o") + v(f"{i}.h2") + v(f"{i}.f") for i in range(L)), []) + v("h")), "scores": (8, z)}
        for n, (s, e) in E.items():
            a = [x[1] for x in g.get(s, [])]; bad = [i for i in range(min(len(a), len(e))) if a[i] != e[i]]
            if len(a) != len(e) or bad: ok = False; print(f"token {t} {n}: longueur {len(a)}/{len(e)}, {len(bad)} ecarts", [(i, a[i], e[i]) for i in bad[:4]])
        # q,k : le RoPE sort les paires (i, i+32) ; on compare par adresse
        for i in range(L):
            a = dict(g[4][320 * i:320 * i + 320]); e = dict(enumerate(hv(f"{i}.q") + hv(f"{i}.k"))); n = sum(a.get(j) != e[j] for j in e)
            if n: ok = False; print(f"token {t} couche {i} q/k : {n} ecarts")
        if o != best: ok = False; print(f"token {t} sortie {o} attendu {best}")
    print("TRACE", "IDENTIQUE" if ok else "DIFFERENTE", f"sur {NT} tokens,", sum(len(b.splitlines()) for b in blocks), "valeurs")
if NL > NT:
    y = I.forward(torch.tensor([ids]).cuda())[0].argmax(-1).tolist(); a = [int(l.split()[1]) for l in sim([(t, 1, 1) for t in ids], False)]
    print("LONG", "IDENTIQUE" if a == y else "DIFFERENT", len(a), "tokens, 1er ecart", next((i for i in range(min(len(a), len(y))) if a[i] != y[i]), None))
