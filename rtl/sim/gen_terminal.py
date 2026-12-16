"""Donnees de tb_terminal : vocabulaire, lignes tapees et tokens attendus (tokenizer Python), texte attendu en sortie."""
import os, random, sys
sys.path.insert(0, "karl"); import commands as c
from encode_corpus import prompt; from tokenizer import *
D = "rtl/build/sim/"; os.makedirs(D, exist_ok=True); tk = Tokenizer(); r = random.Random(9)
L = [c.make(r)[1][-1][0] for _ in range(150)] + ["tell me a story about a magic dragon and 3 tiny @#$% robots; ok? {yes} ~", "zzzzzzzzzzzzzzzzzzzz", "a"]
voc = b"".join(bytes([len(p or "")]) + (p or "").encode().ljust(8, b"\0") for p in tk.pieces); open(D + "voc.txt", "w").write("\n".join(map(str, voc)))
with open(D + "term.txt", "w") as f:
    for j, q in enumerate(L):
        t = q.replace(" ", "  ", 1) if j % 5 == 0 else q; t = t + " " if j % 7 == 0 else t; x = list(t.encode())
        if j % 4 == 0: x = x[:3] + [90, 8] + x[3:]                  # faute puis retour arriere
        ids = [0] + encode_with(tk.pieces, prompt([(q, "", None, "")])).tolist(); f.write(f"{len(x)} " + " ".join(map(str, x)) + f"\n{len(ids)} " + " ".join(map(str, ids)) + "\n")
out = [33, 49, 100, 511, 64, 200, 300, 0]; e = b"".join((tk.pieces[i] or "").replace("\n", "\r\n").encode() for i in out) + b"\r\n> "
for n, v in (("gen", out), ("gen_exp", e)): open(D + n + ".txt", "w").write(f"{len(v)} " + " ".join(map(str, v)) + "\n")
