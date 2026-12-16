"""Carte contre reference entiere (relue dans l'image flash) : meme token choisi (greedy) apres chaque token d'un texte reel."""
import sys, numpy as np, torch
from export import *; from board_ids import Board
N = int(sys.argv[1]); P = {k: tuple(t.cuda() for t in v) if isinstance(v, tuple) and torch.is_tensor(v[0]) else v for k, v in from_image("rtl/build/karl.bin").items()}
ids = torch.from_numpy(np.fromfile("data/valid.bin", np.uint16)[1000:1000 + N].astype(np.int64))
y = IntKarl(P).forward(ids[None].cuda())[0].argmax(-1).tolist(); b = Board(); a = [b.step(t, 1) for t in ids.tolist()]
print(sum(i == j for i, j in zip(a, y)), "/", N, "tokens identiques ; ecarts :", [i for i in range(N) if a[i] != y[i]][:10])
