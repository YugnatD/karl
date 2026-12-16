"""Precision des commandes sur des formulations jamais vues : les actions generees doivent etre exactement les bonnes."""
import random, re, torch
import commands
from encode_corpus import conv, SP, K
from tokenizer import Tokenizer, encode_with, NSPECIAL
@torch.no_grad()
def command_accuracy(m, n=1000, seed=5, show=0):
    tk = Tokenizer(); r = random.Random(seed); ex = [commands.make(r, True) for _ in range(n)]
    ids = [[0] + encode_with(tk.pieces, conv(q, "", "")).tolist() for q, _, _ in ex]
    P = torch.tensor([len(i) for i in ids]).cuda(); L = int(P.max()) + 8
    x = torch.tensor([i + [0] * (L - len(i)) for i in ids]).cuda(); rows = torch.arange(n).cuda()
    for s in range(7): x[rows, P + s] = m(x)[rows, P + s - 1].argmax(-1)
    ok = {"action": [], "timer": [], "sans action": []}; bad = []
    for e, i, row in zip(ex, ids, x.tolist()):
        want = [tk.sid[a] for a in re.findall("<[^>]+>", e[1].split("<n")[0] if "<SW" in e[1] else e[1])]
        if tk.sid["<SW_READ>"] in want: want = want[:1]
        got = []
        for t in row[len(i):len(i) + 7]:
            if not 2 < t < NSPECIAL: break
            got.append(t)
            if t == tk.sid["<SW_READ>"]: break   # la suite est inseree par la carte
        ok["timer" if want and e[1].startswith(("<EVERY", "<STOP")) else "action" if want else "sans action"].append(got == want)
        if got != want: bad.append((e[0], e[1], tk.decode(got)))
    # Reponse apres lecture des interrupteurs (etat insere) : doit etre exacte.
    sw = [e for e in (commands.make(r, True) for _ in range(n * 3)) if "<SW" in e[1]][:300]
    ids = [[0] + encode_with(tk.pieces, conv(q, a, "")).tolist() for q, a, _ in sw]; n = len(sw)
    P = torch.tensor([len(i) for i in ids]).cuda(); G = 60; L = int(P.max()) + G
    x = torch.tensor([i + [0] * (L - len(i)) for i in ids]).cuda(); rows = torch.arange(n).cuda()
    for s in range(G): x[rows, P + s] = m(x)[rows, P + s - 1].argmax(-1)
    hit = []
    for e, i, row in zip(sw, ids, x.tolist()):
        g = tk.decode(row[len(i):len(i) + G]).split("<end>")[0]; hit.append(g == e[2])
        if g != e[2]: bad.append((e[0] + " " + e[1], e[2], g))
    ok["reponse switch"] = hit
    for b in bad[:show]: print("  ERREUR", *b, sep=" | ")
    return {k: round(sum(v) / max(1, len(v)), 4) for k, v in ok.items()}
