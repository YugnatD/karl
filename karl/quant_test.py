import sys, numpy as np, torch, torch.nn.functional as F
from quant import *; from evalcmd import command_accuracy
k = torch.load(sys.argv[1], map_location="cuda"); m = QKarl(Config(**k["cfg"])).cuda(); m.load_state_dict(k["model"]); print("pas", k["step"])
D = {n: torch.from_numpy(np.fromfile(f"data/v21/{n}.bin", np.uint16).astype(np.int64)) for n in ("valid", "cmd_train")}
def batch(n, bs, seed): g = torch.Generator().manual_seed(seed); i = torch.randint(len(D[n]) - 257, (bs, 1), generator=g); return D[n][i + torch.arange(257)].cuda()
S = k.get("scales") or calibrate(m, [batch("valid", 48, 100 + i)[:, :-1] for i in range(4)] + [batch("cmd_train", 48, 200 + i)[:, :-1] for i in range(2)])
def loss(f, n):
    with torch.no_grad(): return round(sum(F.cross_entropy(f(b[:, :-1]).float().flatten(0, 1), b[:, 1:].flatten()).item() for b in (batch(n, 32, s) for s in range(8))) / 8, 4)
m.scales = None; print("flottant       ", loss(m, "valid"), loss(m, "cmd_train"))
m.scales = S; print("fausse quant.  ", loss(m, "valid"), loss(m, "cmd_train"))
I = IntKarl(export(m, S)); print("ENTIER         ", loss(I, "valid"), loss(I, "cmd_train"))
print("saturation max par lot", {a: f"{b:.1e}" for a, b in I.sat_count.items()}); print({a: round(b, 5) for a, b in S.items() if a[0] in "x0"})
print("M,s hors plage:", [(a, b) for a, b in I.P.items() if a.endswith(".m") and not 1 <= b[1] <= 47], "shifts", sorted({b[1] for a, b in I.P.items() if a.endswith(".m")}))
if len(sys.argv) > 2: m.scales = None; print("cmd flottant", command_accuracy(m)); print("cmd entier  ", command_accuracy(I))
