"""Quantification de Karl. IntKarl est la REFERENCE ENTIERE : chaque operation y est celle du RTL, au bit pres.

Formats
  poids       W = w4 * s8 * Sw : w4 in [-7,7], s8 in [1,127] par groupe de 32 colonnes, Sw reel par matrice (absorbe dans les requants)
  residu x    int16 sature, pas Rx
  norme h     int12, pas 1/64 ; h = x*1024/sqrt(somme x^2) par LUT 1024x16. 12 bits car une dimension du residu
              atteint ~15 fois l'ecart-type : en int8 l'ecreter faisait passer la loss de 1,16 a 3,1
  q, k, v     int8 (q, k apres RoPE calcule en 16 bits, table cos 1024 x Q14)
  scores      int8.int8 sur 64 -> exp2 par LUT 256 entrees, normalisation par LUT inverse 512 entrees
  FFN         relu(y) -> u12 -> carre >> 16 -> u8
  requant     ((sat25(y >> 2) * M + arrondi) >> s), M sur 17 bits
"""
import math
import torch, torch.nn.functional as F
from model import Karl, Config, norm, rope, rope_table

HS, HM = 1 / 64, 2047                   # norme : pas et maximum

# ---------------------------------------------------------------- poids
def quant_weight(W):
    """-> (w4, s8, Sw). Pas du groupe choisi pour minimiser l'erreur quadratique."""
    g = W.detach().float().reshape(-1, 32); mx = g.abs().amax(1, keepdim=True).clamp(min=1e-9)
    best, sb = None, None
    for f in (1.0, .93, .86, .8, .74, .68):
        s = mx * f / 7; e = ((g / s).round().clamp(-7, 7) * s - g).square().sum(1, keepdim=True)
        if best is None: best, sb = e, s
        else: sb = torch.where(e < best, s, sb); best = torch.minimum(e, best)
    Sw = sb.max() / 127; s8 = (sb / Sw).round().clamp(1, 127)
    return (g / (s8 * Sw)).round().clamp(-7, 7), s8, Sw
def fq_weight(W):
    w4, s8, Sw = quant_weight(W)
    return W + ((w4 * s8 * Sw).reshape(W.shape) - W).detach()
def fq(x, s, lo=-127, hi=127):
    """Fausse quantification : gradient droit dans la plage, nul au-dela."""
    c = x.clamp(lo * s, hi * s)
    return c + ((c / s).round() * s - c).detach()

# ---------------------------------------------------------------- calibrage + QAT
class QKarl(Karl):
    """scales : None = flottant (et releve des amplitudes si self.rec) ; sinon fausse quantification."""
    scales = None; rec = None
    def _rec(self, k, t):
        if self.rec is not None:
            a = t.detach().abs().float().flatten(); a = a[torch.randint(len(a), (200000,), device=a.device)]
            self.rec.setdefault(k, []).append(torch.stack((a.quantile(0.9998), t.detach().abs().max().float())))
    def forward(self, idx):
        S, c = self.scales, self.c; B, T = idx.shape; H, G = c.heads, c.kv_heads; hd = c.dim // H
        pos = torch.arange(T, device=idx.device); d = pos[:, None] - pos[None]; mask = (d >= 0) & (d < c.window)
        cs = [t.to(idx.device) for t in rope_table(c, T)]
        w = fq_weight if S else (lambda W: W)
        A = (lambda t, k: fq(t, S[k])) if S else (lambda t, k: t)
        E = w(self.emb.weight); x = F.embedding(idx, E)
        nq = (lambda t: fq(norm(t), HS, -HM, HM)) if S else norm
        for i, b in enumerate(self.blocks):
            h = nq(x); R = lambda k, t: self._rec(f"{i}.{k}", t)
            q = rope(F.linear(h, w(b.q.weight)).view(B, T, H, hd).transpose(1, 2), *cs)
            k = rope(F.linear(h, w(b.k.weight)).view(B, T, G, hd).transpose(1, 2), *cs)
            v = F.linear(h, w(b.v.weight)).view(B, T, G, hd).transpose(1, 2)
            R("q", q); R("k", k); R("v", v)
            q, k, v = A(q, f"{i}.q"), A(k, f"{i}.k"), A(v, f"{i}.v")
            k, v = (t[:, :, None].expand(B, G, H // G, T, hd).reshape(B, H, T, hd) for t in (k, v))
            o = F.scaled_dot_product_attention(q, k, v, attn_mask=mask).transpose(1, 2).reshape(B, T, c.dim); R("o", o)
            x = x + F.linear(A(o, f"{i}.o"), w(b.o.weight)); self._rec("x", x)
            u = F.relu(F.linear(nq(x), w(b.up.weight))); R("u", u)
            if S: u = u.clamp(max=S[f"{i}.u"])
            f = u.square()
            if S: f = fq(f, S[f"{i}.u"] ** 2 / 255, 0, 255)
            x = x + F.linear(f, w(b.down.weight)); self._rec("x", x)
        return F.linear(nq(x), E)

@torch.no_grad()
def calibrate(m, batches):
    m.scales, m.rec = None, {}
    for b in batches: m(b)
    r = {k: torch.stack(v) for k, v in m.rec.items()}; m.rec = None; S = {}
    for k, v in r.items():
        hi = v[:, 0].mean().item()
        S[k] = v[:, 1].max().item() * 1.3 / 32767 if k == "x" else hi if k.endswith(".u") else hi / 127
    for i in range(m.c.layers):          # sortie d'attention : pas = pas de v / 2^g
        g = max(0, min(4, math.floor(math.log2(S[f"{i}.v"] / S[f"{i}.o"])))); S[f"{i}.g"] = g; S[f"{i}.o"] = S[f"{i}.v"] / 2 ** g
    return S

# ---------------------------------------------------------------- reference entiere
def mant(r):
    """reel r -> (M, s) avec r = M / 2^s, M dans [2^16, 2^17)"""
    s = 16 - math.floor(math.log2(r)); M = round(r * 2 ** s)
    if M == 1 << 17: M >>= 1; s -= 1
    assert 1 <= s <= 47, (r, s)
    return M, s
def rshift(x, s): return (x + (1 << (s - 1) if isinstance(s, int) else torch.bitwise_left_shift(torch.ones_like(s), s - 1))) >> s
def sat(x, b): return x.clamp(-(1 << (b - 1)), (1 << (b - 1)) - 1)
def requant(y, Ms): return rshift(sat(y >> 2, 25) * Ms[0], Ms[1])
def ilog2(x):                           # position du bit de poids fort, x >= 1
    e = torch.frexp(x.double())[1].long() - 1
    return e
LUT = {}
def luts(dev):
    if dev not in LUT:
        i = torch.arange(1024).double()
        rs = torch.where(i < 256, 0, (2 ** 15 / ((i + .5) / 256).sqrt())).round().long()
        rc = (2 ** 25 / (torch.arange(512).double() + 512.5)).round().long()
        ex = (2 ** 15 * 2 ** (-torch.arange(256).double() / 256)).round().long()
        co = (2 ** 14 * torch.cos(2 * math.pi * i / 1024)).round().long()
        LUT[dev] = [t.to(dev) for t in (rs, rc, ex, co)]
    return LUT[dev]

def export(m, S, temp=0.7):
    """Parametres entiers : matrices (w4, s8) et multiplicateurs."""
    P = {"c": m.c}; Sw = {}
    def mat(name, W):
        w4, s8, sw = quant_weight(W); Sw[name] = sw.item()
        P[name] = (w4.reshape(W.shape).to(torch.int8), s8.reshape(W.shape[0], -1).to(torch.int16))
    mat("emb", m.emb.weight); Rx = S["x"]
    P["emb.m"] = mant(Sw["emb"] / Rx * 4)                               # *4 : requant commence par >> 2
    for i, b in enumerate(m.blocks):
        for n in ("q", "k", "v", "o", "up", "down"): mat(f"{i}.{n}", getattr(b, n).weight)
        y = lambda n, sx: Sw[f"{i}.{n}"] * sx * 4                        # valeur reelle d'un lsb de y >> 2
        for n in ("q", "k"): P[f"{i}.{n}.m"] = mant(y(n, HS) / S[f"{i}.{n}"] * 16)   # 4 bits de garde avant RoPE
        P[f"{i}.v.m"] = mant(y("v", HS) / S[f"{i}.v"]); P[f"{i}.g"] = S[f"{i}.g"]
        P[f"{i}.o.m"] = mant(y("o", S[f"{i}.o"]) / Rx)
        P[f"{i}.up.m"] = mant(y("up", HS) / S[f"{i}.u"] * math.sqrt(255 * 65536))     # t^2 >> 16 = 255 a pleine echelle
        P[f"{i}.down.m"] = mant(y("down", S[f"{i}.u"] ** 2 / 255) / Rx)
        P[f"{i}.e.m"] = mant(S[f"{i}.q"] * S[f"{i}.k"] / 8 * math.log2(math.e) * 256)     # scores -> Q.8 en base 2
    P["logit"] = Sw["emb"] * HS                                         # pas reel des logits (temperature)
    P["temp.m"] = mant(temp / (4 * P["logit"]) / 2048)                 # bruit de Gumbel Q11, en pas de logit >> 2
    return P

class IntKarl:
    """Reference entiere (tout en int64 ; les produits matriciels passent par float64, exact sous 2^53)."""
    def __init__(self, P):
        self.P, self.c = P, P["c"]
        self.W = {k: (v[0].double() * v[1].double().repeat_interleave(32, 1)) for k, v in P.items() if isinstance(v, tuple) and torch.is_tensor(v[0])}
        self.sat_count = {}
    def mv(self, name, x):
        y = (x.double() @ self.W[name].T).long(); self.clip("y25", y >> 2, -(1 << 24), (1 << 24) - 1); return y
    def clip(self, k, x, lo, hi):
        self.sat_count[k] = max(self.sat_count.get(k, 0), ((x < lo) | (x > hi)).double().mean().item()); return x.clamp(lo, hi)
    def norm(self, x):
        rs = luts(x.device)[0]; s = (x * x).sum(-1, keepdim=True).clamp(min=1); e = ilog2(s) & ~1
        idx = torch.where(e >= 8, s >> (e - 8).clamp(min=0), s << (8 - e).clamp(min=0))
        return self.clip("norm", rshift(x * rs[idx], 5 + e // 2), -HM, HM)
    def rope(self, t, pos):
        co = luts(t.device)[3]; n = t.shape[-1] // 2
        step = torch.round(65536 / (2 * math.pi) * self.c.rope_base ** (-torch.arange(n) / n)).long().to(t.device)
        p = (((pos[:, None] * step) & 65535) + 32 >> 6) & 1023; c, s = co[p], co[(p - 256) & 1023]
        a, b = t[..., :n], t[..., n:]
        return self.clip("rope", rshift(torch.cat((a * c - b * s, a * s + b * c), -1), 18), -127, 127)
    @torch.no_grad()
    def forward(self, idx, trace=None):
        P, c = self.P, self.c; B, T = idx.shape; H = c.heads; hd = c.dim // H; dev = idx.device; _, rc, ex, _ = luts(dev)
        pos = torch.arange(T, device=dev); d = pos[:, None] - pos[None]; mask = (d >= 0) & (d < c.window)
        tr = (lambda k, v: trace.__setitem__(k, v.clone())) if trace is not None else (lambda k, v: None)
        x = sat(requant(self.W["emb"][idx].long() << 2, (P["emb.m"][0], P["emb.m"][1] + 2)), 16); tr("emb", x)
        for i in range(c.layers):
            h = self.norm(x); tr(f"{i}.h1", h)
            q = self.rope(sat(requant(self.mv(f"{i}.q", h), P[f"{i}.q.m"]), 16).view(B, T, H, hd).transpose(1, 2), pos); tr(f"{i}.q", q)
            k = self.rope(sat(requant(self.mv(f"{i}.k", h), P[f"{i}.k.m"]), 16).view(B, T, 1, hd).transpose(1, 2), pos); tr(f"{i}.k", k)
            v = self.clip("v", requant(self.mv(f"{i}.v", h), P[f"{i}.v.m"]), -127, 127).view(B, T, 1, hd).transpose(1, 2); tr(f"{i}.v", v)
            a = (q.double() @ k.double().transpose(-1, -2)).long()
            top = a.masked_fill(~mask, -(1 << 40)).amax(-1, keepdim=True); M, s = P[f"{i}.e.m"]
            t = ((top - a).clamp(min=0) * M) >> s
            e = torch.where(mask & (t < 4096), ex[t & 255] >> (t >> 8).clamp(max=31), 0); tr(f"{i}.e", e)
            E = e.sum(-1, keepdim=True); l = ilog2(E); r = rc[(E >> (l - 9)) - 512]
            acc = (e.double() @ v.double()).long() >> 6
            o = self.clip("o", rshift(acc * r, 10 + l - P[f"{i}.g"]), -127, 127).transpose(1, 2).reshape(B, T, c.dim); tr(f"{i}.o", o)
            x = self.clip("x", x + requant(self.mv(f"{i}.o", o), P[f"{i}.o.m"]), -32768, 32767); tr(f"{i}.x1", x)
            h = self.norm(x); tr(f"{i}.h2", h); u = self.clip("u", requant(self.mv(f"{i}.up", h).clamp(min=0), P[f"{i}.up.m"]), 0, 4095)
            f = ((u * u + 32768) >> 16).clamp(max=255); tr(f"{i}.f", f)
            x = self.clip("x", x + requant(self.mv(f"{i}.down", f), P[f"{i}.down.m"]), -32768, 32767); tr(f"{i}.x2", x)
        h = self.norm(x); tr("h", h); y = self.mv("emb", h); tr("y", y)
        return y
    def pick(self, y, greedy, rnd):
        """Choix du token : y = 512 logits entiers. -> (token, scores, etat xorshift32)"""
        z = []; M, s = self.P["temp.m"]
        for v in y.tolist():
            g = round(-math.log(-math.log(((rnd >> 22) + .5) / 1024)) * 2048)
            rnd ^= (rnd << 13) & 0xFFFFFFFF; rnd ^= rnd >> 17; rnd ^= (rnd << 5) & 0xFFFFFFFF
            z.append((v >> 2) + (0 if greedy else (g * M + (1 << (s - 1))) >> s))
        return max(range(512), key=lambda i: z[i]), z, rnd
    def __call__(self, idx): return (self.forward(idx).double() * self.P["logit"]).float()
