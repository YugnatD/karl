"""Karl, version flottante. Choix faits pour le RTL : RMSNorm sans gain, ReLU^2,
RoPE a phase entiere 16 bits, attention limitee aux WINDOW derniers tokens (KV cache circulaire)."""
from dataclasses import dataclass
import math
import torch, torch.nn as nn, torch.nn.functional as F

@dataclass
class Config:
    vocab: int = 512
    dim: int = 256
    layers: int = 6
    heads: int = 4
    kv_heads: int = 1
    hidden: int = 704
    window: int = 128
    rope_base: float = 1000.0

def norm(x): return x * torch.rsqrt(x.float().pow(2).mean(-1, keepdim=True) + 1e-6).type_as(x)

def rope_table(cfg, T):
    hd = cfg.dim // cfg.heads
    step = torch.round(65536 / (2 * math.pi) * cfg.rope_base ** (-torch.arange(hd // 2) / (hd // 2))).long()
    ang = (torch.arange(T)[:, None] * step % 65536).float() * (2 * math.pi / 65536)
    return ang.cos(), ang.sin()

def rope(x, c, s):
    a, b = x.chunk(2, -1)
    return torch.cat((a * c - b * s, a * s + b * c), -1).type_as(x)

class Block(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.c, hd = c, c.dim // c.heads
        L = lambda i, o: nn.Linear(i, o, bias=False)
        self.q, self.k, self.v, self.o = L(c.dim, c.dim), L(c.dim, c.kv_heads * hd), L(c.dim, c.kv_heads * hd), L(c.dim, c.dim)
        self.up, self.down = L(c.dim, c.hidden), L(c.hidden, c.dim)
    def forward(self, x, cs, mask):
        B, T, D = x.shape; H, G = self.c.heads, self.c.kv_heads; hd = D // H
        h = norm(x)
        q = rope(self.q(h).view(B, T, H, hd).transpose(1, 2), *cs)
        k = rope(self.k(h).view(B, T, G, hd).transpose(1, 2), *cs)
        v = self.v(h).view(B, T, G, hd).transpose(1, 2)
        k, v = (t[:, :, None].expand(B, G, H // G, T, hd).reshape(B, H, T, hd) for t in (k, v))
        y = F.scaled_dot_product_attention(q, k, v, attn_mask=mask)
        x = x + self.o(y.transpose(1, 2).reshape(B, T, D))
        return x + self.down(F.relu(self.up(norm(x))).square())

class Karl(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.c = c
        self.emb = nn.Embedding(c.vocab, c.dim)
        self.blocks = nn.ModuleList(Block(c) for _ in range(c.layers))
        for n, p in self.named_parameters():
            nn.init.normal_(p, std=0.02 / math.sqrt(2 * c.layers) if n.endswith(("o.weight", "down.weight")) else 0.02)
    def forward(self, idx):
        T = idx.shape[1]; pos = torch.arange(T, device=idx.device)
        d = pos[:, None] - pos[None]
        mask = (d >= 0) & (d < self.c.window)
        cs = [t.to(idx.device) for t in rope_table(self.c, T)]
        x = self.emb(idx)
        for b in self.blocks: x = b(x, cs, mask)
        return F.linear(norm(x), self.emb.weight)
