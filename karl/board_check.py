"""Carte contre reference entiere (poids relus dans l'image flash) : meme token choisi (greedy) apres chaque token d'un texte reel.
board_check.py ref [image.bin] [N] : calcule la reference (torch, corpus encode) dans rtl/build/ref.json
board_check.py                     : compare avec la carte ; peut tourner sur un autre PC (numpy et pyserial suffisent)"""
import json, sys
REF = "rtl/build/ref.json"
if sys.argv[1:2] == ["ref"]:
    import numpy as np, torch
    from export import *
    dev = "cuda" if torch.cuda.is_available() else "cpu"; img = sys.argv[2] if len(sys.argv) > 2 else "prebuilt/karl.bin"; N = int(sys.argv[3]) if len(sys.argv) > 3 else 400; o = {}
    I = IntKarl({k: tuple(t.to(dev) for t in v) if isinstance(v, tuple) and torch.is_tensor(v[0]) else v for k, v in from_image(img).items()})
    for n in ("valid", "cmd_valid"):
        ids = torch.from_numpy(np.fromfile(f"data/v21/{n}.bin", np.uint16)[1000:1000 + N].astype(np.int64))
        with torch.no_grad(): o[n] = [ids.tolist(), I.forward(ids[None].to(dev))[0].argmax(-1).tolist()]
    json.dump(o, open(REF, "w")); print(REF, "depuis", img); sys.exit()
from board_ids import Board
b = Board(); bad = 0
for n, (ids, y) in json.load(open(REF)).items():
    b.first = True; a = [b.step(t, 1) for t in ids]; e = [i for i in range(len(ids)) if a[i] != y[i]]; bad += len(e)
    print(n, len(ids) - len(e), "/", len(ids), "tokens identiques ; ecarts :", e[:10], flush=True)
b.exec(8, 0); sys.exit(bad > 0)                                             # STOP : des tokens choisis ont pu former des programmes
