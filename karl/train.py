import argparse, json, math, time
from dataclasses import asdict
from pathlib import Path
import numpy as np, torch, torch.nn.functional as F
from model import Karl, Config
from tokenizer import Tokenizer, encode_with
from encode_corpus import prompt
from evalcmd import command_accuracy, hand
from quant import QKarl, IntKarl, calibrate, export
a = argparse.ArgumentParser()
a.add_argument("--name", required=True); a.add_argument("--gtok", type=float, default=1.0)
a.add_argument("--kv-heads", type=int, default=1); a.add_argument("--hidden", type=int, default=704)
a.add_argument("--bs", type=int, default=256); a.add_argument("--T", type=int, default=256)
a.add_argument("--lr", type=float, default=2e-3); a.add_argument("--steps", type=int)
a.add_argument("--cmd-frac", type=float, default=0.7); a.add_argument("--resume", action="store_true")
a.add_argument("--data", default="v21"); a.add_argument("--qat", help="checkpoint flottant a affiner avec poids et activations quantifies"); a = a.parse_args()
R = Path(__file__).parent.parent; out = R / "runs" / a.name; out.mkdir(parents=True, exist_ok=True)
torch.manual_seed(0); torch.set_float32_matmul_precision("high")
data = {s: torch.from_numpy(np.fromfile(R / f"data/{a.data}/{s}.bin", np.uint16).astype(np.int16)).cuda() for s in ("train", "valid", "cmd_train", "cmd_valid")}
off = torch.arange(a.T + 1, device="cuda")
def batch(s, g, bs): return data[s][torch.randint(len(data[s]) - a.T - 1, (bs, 1), device="cuda", generator=g) + off].long()
cfg = Config(kv_heads=a.kv_heads, hidden=a.hidden); m = (QKarl if a.qat else Karl)(cfg).cuda(); S = None
if a.qat:
    k = torch.load(a.qat, map_location="cpu"); m.load_state_dict(k["model"]); gc = torch.Generator("cuda").manual_seed(3)
    k = torch.load(out / "ckpt.pt", map_location="cpu") if a.resume else {}
    S = k.get("scales") or calibrate(m, [batch("valid", gc, 48)[:, :-1] for _ in range(6)] + [batch("cmd_train", gc, 48)[:, :-1] for _ in range(3)])
    m.scales = S                         # pas figes pendant tout l'affinage
cm = torch.compile(m)
opt = torch.optim.AdamW(m.parameters(), lr=a.lr, betas=(0.9, 0.98), weight_decay=0.05, fused=True)
N = a.steps or int(a.gtok * 1e9 / (a.bs * a.T)); g = torch.Generator("cuda").manual_seed(1)
nc = round(a.cmd_frac * a.bs)
ends = {s: (data[s][:200_000_000] == 0).nonzero()[:, 0] for s in ("train", "cmd_train")}; ends = {s: e[(e > 256) & (e < 200_000_000 - 300)] for s, e in ends.items()}
def glue(x, n):
    """Conversations mixtes dans les n premieres lignes : la carte garde le contexte, donc une commande peut suivre une histoire, et l'inverse."""
    e = {s: ends[s][torch.randint(len(ends[s]), (n, 1), device="cuda", generator=g)] for s in ends}; c = torch.randint(10, a.T - 40, (n, 1), device="cuda", generator=g); st = torch.rand(n, 1, device="cuda", generator=g) < .75
    L, Rr = (torch.where(st, data[p][e[p] - c + 1 + off], data[q][e[q] - c + 1 + off]) for p, q in (("train", "cmd_train"), ("cmd_train", "train")))      # avant c : fin d'un texte ; apres : debut de l'autre
    x[:n] = torch.where(off < c, L, Rr).long(); return x
def mixed(): return glue(torch.cat((batch("cmd_train", g, nc), batch("train", g, a.bs - nc))), nc // 5) if nc else batch("train", g, a.bs)
def loss_of(b):
    with torch.autocast("cuda", dtype=torch.bfloat16): l = cm(b[:, :-1])
    return F.cross_entropy(l.float().flatten(0, 1), b[:, 1:].flatten())
@torch.no_grad()
def evaluate(s="valid"):
    ge = torch.Generator("cuda").manual_seed(2)
    return sum(loss_of(batch(s, ge, a.bs)).item() for _ in range(40)) / 40
@torch.no_grad()
def integer(cmd=False):
    """Ce que la carte calculera : reference entiere, memes lots de validation (8)."""
    I = IntKarl(export(m, S)); ge = torch.Generator("cuda").manual_seed(2); l = f = 0
    for _ in range(8): b = batch("valid", ge, 32); l += F.cross_entropy(I(b[:, :-1]).flatten(0, 1), b[:, 1:].flatten()).item() / 8; f += loss_of(b).item() / 8
    return {"val_entier": round(l, 4), "val_memes_lots": round(f, 4), **({"cmd_entier": command_accuracy(I, 400), "main_entier": hand(I)} if cmd else {}), "sat": max(I.sat_count.items(), key=lambda t: t[1])}
@torch.no_grad()
def sample(prompt, n=200, temp=0.7):
    tk = Tokenizer(); ids = [0] + encode_with(tk.pieces, prompt).tolist(); torch.manual_seed(0)
    while len(ids) < n:
        p = (m(torch.tensor([ids], device="cuda"))[0, -1].float() / temp).softmax(-1)
        ids.append(torch.multinomial(p, 1).item())
        if ids[-1] == 0: break
    return tk.decode(ids[1:])
def save(step, v):
    torch.save({"model": m.state_dict(), "opt": opt.state_dict(), "gen": g.get_state(), "cfg": asdict(cfg), "scales": S, "step": step, "val": v}, out / "ckpt.tmp")
    (out / "ckpt.tmp").replace(out / "ckpt.pt")
s0 = 0
if a.resume:
    k = torch.load(out / "ckpt.pt", map_location="cpu"); m.load_state_dict(k["model"]); opt.load_state_dict(k["opt"]); g.set_state(k["gen"]); s0 = k["step"]
print(a.name, sum(p.numel() for p in m.parameters()), "params", N, "steps", flush=True); t0 = time.time()
if S and not a.resume: print("depart", round(evaluate(), 4), integer(), flush=True)
for s in range(s0, N):
    lr = a.lr * min(1, (s + 1) / 500) * (0.02 + 0.98 * 0.5 * (1 + math.cos(math.pi * s / N)))
    for q in opt.param_groups: q["lr"] = lr
    l = loss_of(mixed()); l.backward()
    torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step(); opt.zero_grad()
    if (s + 1) % 1000 == 0 or s + 1 == N:
        v = evaluate(); r = {"step": s + 1, "train": round(l.item(), 4), "val": round(v, 4), "val_cmd": round(evaluate("cmd_valid"), 4), "min": round((time.time() - t0) / 60, 1),
                             "ktok_s": round((s + 1 - s0) * a.bs * a.T / (time.time() - t0) / 1e3)}
        if nc and ((s + 1) % 5000 == 0 or s + 1 == N): r["cmd"] = command_accuracy(m); r["main"] = hand(m)
        if S and ((s + 1) % 2000 == 0 or s + 1 == N): r.update(integer(s + 1 == N))
        print(json.dumps(r), flush=True); open(out / "log.jsonl", "a").write(json.dumps(r) + "\n"); save(s + 1, v)
for q in ("turn on LD0", "draw a house with a tree", "who are you?", "is switch 3 up?", "when i press the button toggle led 4", "count down from 10 then draw a rocket", "what is 12 * 7?", "Tell me a story about a cat"):
    print("---\n" + sample(prompt([(q, "", None, "")])), flush=True)
