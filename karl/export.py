"""Image flash a ecrire a l'adresse BASE = 0x220000 :
+0x0000 64 mots de 32 bits (M | s << 24) ; +0x1000 vocabulaire (512 x 9 octets : longueur, texte) ; +0x3000 couches (q k v o up down) puis embedding."""
import struct, sys, numpy as np, torch
from quant import *; from tokenizer import Tokenizer
BASE = 0x220000
def pack(w4, s8):
    n = (w4.cpu().numpy().astype(np.uint8) & 15).reshape(-1, 32); return np.concatenate(((n[:, ::2] << 4) | n[:, 1::2], s8.cpu().numpy().astype(np.uint8).reshape(-1, 1)), 1).tobytes()
def image(P, layers=None):
    L = layers or P["c"].layers; par = [(0, 0)] * 64
    for i in range(L):
        for j, n in enumerate(("q", "k", "v", "o", "up", "down", "e")): par[8 * i + j] = P[f"{i}.{n}.m"]
        par[8 * i + 7] = (0, P[f"{i}.g"])
    par[48] = (P["emb.m"][0], P["emb.m"][1] + 2); par[49] = P["temp.m"]; par[63] = (0x5A5A, 0x2A)   # signature verifiee au demarrage
    b = b"".join(struct.pack("<I", M | s << 24) for M, s in par).ljust(0x1000, b"\xff")
    b += b"".join(bytes([len(p or "")]) + (p or "").encode().ljust(8, b"\0") for p in Tokenizer().pieces)
    b = b.ljust(0x3000, b"\xff") + b"".join(pack(*P[f"{i}.{n}"]) for i in range(L) for n in ("q", "k", "v", "o", "up", "down")) + pack(*P["emb"])
    return b
def load(path, dev="cpu"):
    k = torch.load(path, map_location=dev); m = QKarl(Config(**k["cfg"])).to(dev); m.load_state_dict(k["model"]); return m, k
def from_image(path, c=Config()):
    """Parametres entiers relus dans l'image flash : la reference de ce que la carte execute vraiment."""
    b = open(path, "rb").read(); par = [(w & 0x1FFFF, w >> 24) for w in struct.unpack("<64I", b[:256])]; P = {"c": c}; o = 0x3000
    def mat(r, cols):
        nonlocal o; g = cols // 32; a = np.frombuffer(b, np.uint8, r * g * 17, o).reshape(-1, 17); o += r * g * 17
        n = np.stack((a[:, :16] >> 4, a[:, :16] & 15), -1).reshape(-1, 32).astype(np.int8); n = np.where(n > 7, n - 16, n)
        return torch.from_numpy(n.reshape(r, cols).astype(np.int8)), torch.from_numpy(a[:, 16].astype(np.int8).astype(np.int16).reshape(r, g))
    for i in range(c.layers):
        for j, (n, s) in enumerate(dict(q=(256, 256), k=(64, 256), v=(64, 256), o=(256, 256), up=(c.hidden, 256), down=(256, c.hidden)).items()):
            P[f"{i}.{n}"] = mat(*s); P[f"{i}.{n}.m"] = par[8 * i + j]
        P[f"{i}.e.m"] = par[8 * i + 6]; P[f"{i}.g"] = par[8 * i + 7][1]
    P["emb"] = mat(512, 256); P["emb.m"] = (par[48][0], par[48][1] - 2); P["temp.m"] = par[49]; P["logit"] = 1.0
    return P
if __name__ == "__main__":                # export.py <ckpt de train.py --qat> [image.bin]
    m, k = load(sys.argv[1]); out = sys.argv[2] if len(sys.argv) > 2 else "rtl/build/karl.bin"; b = image(export(m, k["scales"]))
    open(out, "wb").write(b); print(out, len(b), "octets")
