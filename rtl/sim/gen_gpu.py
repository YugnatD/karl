"""Donnees de tb_gpu : images successives ; commandes puis image 320 x 240 attendue (karl/isa.py)."""
import os, random, sys
sys.path.insert(0, "karl"); import commands as c; from isa import *
D = "rtl/build/sim/"; os.makedirs(D, exist_ok=True); r = random.Random(3); M = Machine(cell=20); n = 0; c.R = r
with open(D + "gpu.txt", "w") as f:
    for i in range(int(sys.argv[1]) if len(sys.argv) > 1 else 10):
        if i % 2: M.load(asm("CLS " + c.picture()[1]))
        else:
            if i: M.load(asm("CLS"))
            for s in range(40): M.load(asm("DRAW " + " ".join(f"n{v}" for v in [s % 8] + [r.randrange(16) for _ in range(5)])))
        f.write(f"{len(M.gpu)}\n" + "\n".join(" ".join(map(str, g)) for g in M.gpu) + "\n" + "\n".join("".join(map(str, l)) for l in M.fb) + "\n"); n += len(M.gpu); M.gpu = []
    f.write("0\n")
print(i + 1, "images,", n, "commandes")
