"""Choisit les morceaux : BPE pour les candidats, puis elagage selon l'usage en encodage glouton."""
import json, re
from collections import Counter
from pathlib import Path
import numpy as np, random
import commands
from tokenizer import *

raw = open(Path(__file__).parent.parent / "data/TinyStoriesV2-GPT4-train.txt", "rb")
raw.seek(300_000_000); txt = normalize(raw.read(60_000_000)); raw.close()
train, held = txt[:50_000_000], txt[50_000_000:]
r = random.Random(7); cmd = "\0".join(q + "\0" + rep for _ in range(250000) for q, _, _, rep in commands.make(r)[1]).encode()
ctrain, cheld = cmd[:-300_000], cmd[-300_000:]
# melange ~20 % histoires / 80 % commandes, pour que "LD", " star", " screen"... aient leur morceau
words = Counter(re.findall(r" ?[A-Za-z']+| ?[^A-Za-z'\s\0]+", (train[:4_000_000] + ctrain).decode()))
from tokenizers import Tokenizer as T, models, trainers, pre_tokenizers
t = T(models.BPE()); t.pre_tokenizer = pre_tokenizers.Split("\x01", "removed")
t.train_from_iterator(("\x01".join([w] * min(c, 200000)) for w, c in words.items()),
                      trainers.BpeTrainer(vocab_size=1400, initial_alphabet=CHARS, show_progress=False))
cand = [p for p in t.get_vocab() if 1 < len(p) <= MAXLEN and not re.search(r"\d\d", p)]   # chiffre par chiffre : plus simple a copier
need = V - NSPECIAL - len(CHARS)
sample = train[:2_000_000] + ctrain[:8_000_000]
while len(cand) > need:
    pcs = CHARS + cand
    cnt = np.bincount(encode_with(pcs, sample), minlength=len(pcs))[len(CHARS):]
    gain = cnt * (np.array([len(p) for p in cand]) - 1)
    drop = min(len(cand) - need, max(1, (len(cand) - need) // 8))
    keep = np.sort(np.argsort(-gain, kind="stable")[:len(cand) - drop]); cand = [cand[i] for i in keep]
VOCAB_FILE.write_text(json.dumps(SPECIALS + CHARS + sorted(cand), indent=0))
tk = Tokenizer(); ids = tk.encode(held.decode("ascii").replace("\0", "<|endoftext|>"))
assert tk.decode(ids).replace("<end>", "\0").encode() == normalize(held.replace(b"\0", b"<|endoftext|>"))
print(len(tk.vocab), "tokens,", round(len(held) / len(ids), 3), "caracteres/token (texte non vu)")
ids = encode_with(tk.pieces, cheld); print(round(len(cheld) / len(ids), 3), "caracteres/token (commandes)")
