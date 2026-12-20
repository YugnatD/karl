"""data/v21/{train,valid}.bin : histoires (30 % precedees d'une demande), reprises de data/v2 si elles y sont ; data/v21/cmd_{train,valid}.bin : conversations de commandes."""
import random, re, sys, zlib
from multiprocessing import Pool
from pathlib import Path
import commands
from tokenizer import *
D = Path(__file__).parent.parent / "data"; EOT = b"<|endoftext|>"
O = D / "v21"
TK = Tokenizer(); SP = {s: bytes([0x80 + i]) for s, i in TK.sid.items()}; U, K = SP["<user>"], SP["<karl>"]
NOUNS = ("cat dog bird bear rabbit fox frog fish lion tiger duck mouse monkey elephant bunny puppy kitten dragon princess robot car truck train boat ball doll "
         "tree flower garden farm forest park beach river cake cookie apple king queen wizard fairy pirate butterfly bee ant turtle horse cow pig sheep owl "
         "squirrel dinosaur castle star moon sun rainbow snowman kite balloon bike toy box hat book magic friend baby grandma doctor farmer chef").split()
ASK = ["tell me a story", "tell me a story", "can you tell me a story", "i want a story", "tell a story", "write a story", "read me a story", "please tell me a story", "a story", "make up a story", "say a story"]
NRE = re.compile(rb"\b(" + "|".join(NOUNS).encode() + rb")\b"); NAME = re.compile(rb"named ([A-Z][a-z]+)")
def ask(r, doc):
    q = r.choice(ASK); u = r.random(); n = NRE.findall(doc); m = NAME.search(doc)
    if u < .55 and n:
        w = max(set(n), key=n.count)
        if n.count(w) >= 2:
            w = w.decode(); w = w if w == "magic" else ("an " if w[0] in "aeiou" else "a ") + w; q += " about " + w
    elif u < .75 and m: q += " about " + m[1].decode()
    q = q if r.random() < .5 else q[0].upper() + q[1:]
    return (q + r.choice(["", "", ".", "!", " please"])).encode()
def chunks(f, sz=32 << 20):
    rest = b""
    while b := f.read(sz):
        b = rest + b; i = b.rfind(EOT) + len(EOT); rest = b[i:]; yield b[:i]
    if rest.strip(): yield rest
def enc(b):
    r = random.Random(zlib.crc32(b)); out = []
    for d in normalize(b).split(b"\0"):
        if len(d) < 50: continue
        out.append((U + ask(r, d) + K if r.random() < .3 else b"") + d)
    return encode_with(TK.pieces, b"\0".join(out) + b"\0").tobytes()
def ops(p): return b"".join(SP[f"<{a}>"] for a in p.split())
def one(q, p, rd, rep): return U + normalize(q.encode()) + K + ops(p) + (b"" if rd is None else ops(rd) + SP["<GOT>"]) + rep.encode()
def prompt(ex, read=False):
    """Tout jusqu'au dernier <karl> ; read : avec le programme et la valeur lue."""
    q, p, rd, _ = ex[-1]; return b"".join(one(*e) + b"\0" for e in ex[:-1]) + U + normalize(q.encode()) + K + (ops(p) + ops(rd) + SP["<GOT>"] if read else b"")
def enc_cmd(seed):
    r = random.Random(1000 + seed)
    return encode_with(TK.pieces, b"\0".join(one(*e) for _ in range(40000) for e in commands.make(r, seed < 0)[1]) + b"\0").tobytes()
if __name__ == "__main__":
    O.mkdir(exist_ok=True); n = int(sys.argv[1]) if len(sys.argv) > 1 else 250
    with Pool(11) as p:
        for s, sd in ("valid", range(-2, 0)), ("train", range(n)):
            with open(O / f"cmd_{s}.bin", "wb") as o: print("cmd", s, round(sum(o.write(x) for x in p.imap(enc_cmd, sd)) / 2e6, 1), "M tokens", flush=True)
        for s in ("valid", "train"):
            tot = 0
            if (D / "v2" / f"{s}.bin").exists():                 # memes histoires que la v2
                (O / f"{s}.bin").unlink(missing_ok=True); (O / f"{s}.bin").symlink_to(D / "v2" / f"{s}.bin"); continue
            with open(D / f"TinyStoriesV2-GPT4-{s}.txt", "rb") as f, open(O / f"{s}.bin", "wb") as o:
                for x in p.imap(enc, chunks(f)): o.write(x); tot += len(x) // 2
                print(s, round(tot / 1e6, 1), "M tokens", flush=True)
