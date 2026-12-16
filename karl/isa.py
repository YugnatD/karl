"""Jeu d'instructions du coprocesseur de Karl v2, et son simulateur (reference du VHDL).
Un programme = la suite de tokens speciaux (id 3 a 63) emise par Karl, close par le premier token de texte ou <end>.

Valeurs V (16 bits signes) : chiffres decimaux (<n1><n2> = 12) | A B C D | LEDS SWS SEG TIME | LED i | SW i | BTN i | RND V (tirage 1..V)
Index i et operandes de DRAW : UN token, <n0>..<n15> ou une variable (4 bits de poids faible).
  ON|OFF|TOG LED i... | LEDS      OFF SEG         SET|ADD|SUB|MUL|DIV dst V     ROL|ROR dst      (dst : LED i, LEDS, SEG, A..D)
  DRAW forme x y l h couleur      grille 16 x 12, l ou h = 0 vaut 16 ; CLS
  LOOP           le reste du programme se repete sans fin
  REP V .. END   repete V fois    IF V [EQ|LT|GT V] .. [ELSE ..] END
  WAIT V         secondes         TICK V   dixiemes de seconde
  WHEN V [EQ|LT|GT V]             attend que la condition devienne vraie (front)
  STOP           arrete les autres taches
  READ src       rend la valeur a Karl : la carte insere des chiffres (SWS, LEDS : la liste des index a 1) puis <GOT>
Boutons : 0 centre, 1 haut, 2 gauche, 3 droite, 4 bas. Couleurs : bits R V B. Formes : SHAPES.
Taches : 4 emplacements, executes dans l'ordre a chaque tour (1 ms sur la carte, 0,1 s ici). Un nouveau programme arrete les boucles qui ecrivent
les memes sorties, sauf les reactives (WHEN ou IF) ; si tout est pris, il remplace les emplacements a tour de role. IF et REP : 4 niveaux au plus.
Programme mal forme : la tache s'arrete la (strict : exception Bad). READ clot le programme."""
import numpy as np
NAMES = (["end", "user", "karl", "READ", "GOT", "EQ", "LT", "GT"] + [f"reserved{i}" for i in range(8)] + [f"n{i}" for i in range(16)]
         + "ON OFF TOG SET ADD SUB MUL DIV ROL ROR LED LEDS SW SWS BTN SEG TIME RND A B C D DRAW CLS LOOP WAIT TICK WHEN IF ELSE END REP".split())
SPECIALS = [f"<{n}>" for n in NAMES]; SPECIALS[8] = "<STOP>"; NAMES[8] = "STOP"; assert len(SPECIALS) == 64
ID = {n: i for i, n in enumerate(NAMES)}
SHAPES = "square circle triangle star heart moon diamond funnel".split()      # funnel : triangle pointe en bas
COLORS = "black blue green cyan red magenta yellow white".split()
MAXPROG, TASKS, DEPTH, SPIN = 64, 4, 4, 1024
WR = "ON OFF TOG SET ADD SUB MUL DIV ROL ROR".split(); VARS = "ABCD"

def asm(s): return [ID[t] for t in s.split()]
def num(v): return " ".join("n" + c for c in str(v))

def shape_rom():
    """8 formes de 64 x 64 bits, etirees par le GPU a la taille demandee."""
    y, x = np.mgrid[0:64, 0:64]; u, v = (x - 31.5) / 32, (y - 31.5) / 32
    def poly(p):
        m = np.zeros((64, 64), bool); n = len(p)
        for i in range(n):
            (x0, y0), (x1, y1) = p[i], p[(i + 1) % n]
            if y0 != y1: m ^= ((y0 > v) != (y1 > v)) & (u < (x1 - x0) * (v - y0) / (y1 - y0) + x0)
        return m
    a = np.pi * np.arange(10) / 5; ray = np.where(np.arange(10) % 2, .42, 1.05)
    hx, hy = u * 1.2, .25 - v * 1.2
    return np.stack([np.ones((64, 64), bool), u * u + v * v <= 1, np.abs(u) <= (v + 1) / 2, poly(list(zip(ray * np.sin(a), .08 - ray * np.cos(a)))),
                     (hx * hx + hy * hy - 1) ** 3 - hx * hx * hy ** 3 <= 0, (u * u + v * v <= 1) & ((u - .45) ** 2 + (v + .1) ** 2 > .65), np.abs(u) + np.abs(v) <= 1, np.abs(u) <= (1 - v) / 2])
ROM = shape_rom()

class Bad(Exception): pass
def s16(v): return (int(v) + 32768) % 65536 - 32768

class Task:
    def __init__(self, prog): self.p, self.v, self.run = prog, [0] * 4, None

class Machine:
    """Temps par pas de 0,1 s. W, H : pixels d'une case de la grille."""
    def __init__(self, sw=0, seed=1, cell=4, strict=True):
        self.led, self.sw, self.btn, self.seg, self.seg_on, self.t = 0, sw, 0, 0, False, 0
        self.c = cell; self.fb = np.zeros((12 * cell, 16 * cell), np.uint8); self.slot, self.lfsr, self.read = [None] * TASKS, seed, None; self.victim, self.strict, self.rdk, self.ans, self.gpu = 0, strict, None, [], []
    @property
    def tasks(self): return [k for k in self.slot if k]
    # ------------------------------------------------ chargement
    @staticmethod
    def owns(p):
        """Sorties ecrites (bits 0-15 LED, 16 SEG, 17 VGA), boucle ?, reactif ?"""
        n = [NAMES[t] for t in p]; m = 0
        for i, o in enumerate(n):
            if o in ("DRAW", "CLS"): m |= 1 << 17
            if o in WR and i + 1 < len(n):
                d = n[i + 1]
                if d == "LEDS": m |= 0xFFFF
                if d == "SEG": m |= 1 << 16
                if d == "LED":
                    for k in n[i + 2:] if o in ("ON", "OFF", "TOG") else n[i + 2:i + 3]:
                        if k[0] == "n": m |= 1 << int(k[1:])
                        elif k in VARS: m |= 0xFFFF
                        else: break
        return m, "LOOP" in n, "WHEN" in n or "IF" in n
    def load(self, p):
        if not p: return
        if len(p) > MAXPROG:
            if self.strict: raise Bad("trop long")
            if ID["READ"] in p: self.ans += [ID["GOT"]]
            return
        k = Task([NAMES[t] for t in p]); k.m, k.loop, k.react = self.owns(p)
        for i, o in enumerate(self.slot):
            if o and o.loop and not o.react and o.m & k.m: self.slot[i] = None
        if None in self.slot: i = self.slot.index(None)
        else: i = self.victim; self.victim = (i + 1) % TASKS
        k.run = self.exec(k); self.slot[i] = k; self.rdk = k if "READ" in k.p else None; self.step(i)
    def step(self, i):
        k = self.slot[i]; self.spin = 0
        try: next(k.run); return
        except StopIteration: pass
        except Bad:
            if self.strict: raise
        self.slot[i] = None
        if self.rdk is k: self.ans += [ID["GOT"]]; self.rdk = None          # la carte repond toujours
    def tick(self, n=1):
        for _ in range(n):
            self.t += 1
            for i in range(TASKS):
                if self.slot[i]: self.step(i)
    # ------------------------------------------------ execution
    def rnd(self, n):
        for _ in range(16): self.lfsr = self.lfsr >> 1 ^ (0xB400 if self.lfsr & 1 else 0)
        return (self.lfsr * max(0, n) >> 16) + 1
    def exec(self, k):
        p, v = k.p, k.v; pc = 0; loop = None; st = []; t0 = -1
        def push(e):
            if len(st) == DEPTH: raise Bad("pile")
            st.append(e)
        def peek(): return p[pc] if pc < len(p) else None
        def get():
            nonlocal pc
            if pc >= len(p): raise Bad("programme tronque")
            pc += 1; return p[pc - 1]
        def nib():
            t = get()
            if t[0] == "n": return int(t[1:])
            if t in VARS: return v[VARS.index(t)] & 15
            raise Bad("operande " + t)
        def val():
            nonlocal pc
            t = get()
            if t[0] == "n":
                x = int(t[1:])
                while pc < len(p) and p[pc][0] == "n": x = x * 10 + int(p[pc][1:]); pc += 1
                return s16(x)
            if t == "RND":
                if peek() == "RND": raise Bad("RND RND")
                return self.rnd(val())
            return src(t)
        def src(t):
            if t in VARS: return v[VARS.index(t)]
            if t == "LEDS": return s16(self.led)
            if t == "SWS": return s16(self.sw)
            if t == "SEG": return self.seg
            if t == "TIME": return s16(self.t // 10)
            if t in ("LED", "SW", "BTN"): return (self.led if t == "LED" else self.sw if t == "SW" else self.btn) >> nib() & 1
            raise Bad("source " + t)
        def cond():
            x = val(); c = peek()
            if c not in ("EQ", "LT", "GT"): return x != 0
            get(); y = val(); return x == y if c == "EQ" else x < y if c == "LT" else x > y
        def skip(els):
            """Avance apres le END (ou le ELSE) du bloc courant."""
            d = 0
            while pc < len(p):
                t = get()
                if t in ("IF", "REP"): d += 1
                elif t == "END":
                    if d == 0: return
                    d -= 1
                elif t == "ELSE" and els and d == 0: push(None); return
        while True:
            if pc >= len(p):
                if loop is None: return
                pc = loop; st.clear()
                if self.t == t0: yield                          # boucle sans attente : un tour par pas
                t0 = self.t; continue
            o = get()
            if o in ("ON", "OFF", "TOG"):
                f = {"ON": lambda a, m: a | m, "OFF": lambda a, m: a & ~m, "TOG": lambda a, m: a ^ m}[o]; d = get()
                if d == "LEDS": self.led = f(self.led, 0xFFFF)
                elif d == "SEG" and o == "OFF": self.seg_on = False; self.seg = 0
                elif d == "LED":
                    self.led = f(self.led, 1 << nib())
                    while pc < len(p) and (p[pc][0] == "n" or p[pc] in VARS): self.led = f(self.led, 1 << nib())
                else: raise Bad(o + " " + d)
            elif o in WR:
                d = get(); i = nib() if d == "LED" else 0
                if d not in ("LED", "LEDS", "SEG") and d not in VARS: raise Bad(o + " " + d)
                a = self.led >> i & 1 if d == "LED" else src(d)
                if o in ("ROL", "ROR"): u = a & 65535; x = u << 1 | u >> 15 if o == "ROL" else u >> 1 | u << 15
                else:
                    b = val(); x = b if o == "SET" else a + b if o == "ADD" else a - b if o == "SUB" else a * b if o == "MUL" else 0 if b == 0 else int(a / b)
                if d == "LED": self.led = self.led & ~(1 << i) | (x != 0) << i
                elif d == "LEDS": self.led = x & 65535
                elif d == "SEG": self.seg = s16(x); self.seg_on = True
                else: v[VARS.index(d)] = s16(x)
            elif o == "DRAW":
                s, x, y, w, h, c = [nib() for _ in range(6)]; self.gpu.append([s & 7, x, y, w, h, c & 7]); self.draw(s & 7, x, y, w or 16, h or 16, c & 7)
            elif o == "CLS": self.fb[:] = 0; self.gpu.append([8, 0, 0, 0, 0, 0])
            elif o == "LOOP": loop = pc; t0 = self.t
            elif o in ("WAIT", "TICK"):
                for _ in range(max(0, val()) * (10 if o == "WAIT" else 1)): yield
            elif o == "REP":
                n = val()
                if n > 0: push([pc, n])
                else: skip(False)
            elif o == "IF":
                if cond(): push(None)
                else: skip(True)
            elif o == "ELSE": skip(False); st and st.pop()
            elif o == "END":
                if not st: raise Bad("END")
                if st[-1]:
                    st[-1][1] -= 1
                    if st[-1][1]:
                        pc = st[-1][0]; self.spin += 1
                        if self.spin == SPIN: yield               # REP sans attente : laisse la main
                        continue
                st.pop()
            elif o == "WHEN":
                a = pc; old = cond()
                while True:
                    yield
                    pc = a; new = cond()
                    if new and not old: break
                    old = new
            elif o == "STOP": self.slot = [q if q is k else None for q in self.slot]
            elif o == "READ":
                t = get(); x = src(t)
                self.read = [ID[f"n{i}"] for i in range(16) if x >> i & 1] if t in ("SWS", "LEDS") else [ID["SUB"]] * (x < 0) + [ID["n" + c] for c in str(abs(x))]
                if self.rdk is k: self.ans += self.read + [ID["GOT"]]; self.rdk = None
            else: raise Bad("instruction " + o)
    def draw(self, s, x, y, w, h, c):
        n = self.c; iy, ix = np.arange(h * n) * 64 // (h * n), np.arange(w * n) * 64 // (w * n); m = ROM[s][np.ix_(iy, ix)]
        d = self.fb[y * n:(y + h) * n, x * n:(x + w) * n]; d[m[:d.shape[0], :d.shape[1]]] = c
    def state(self): return self.led, self.seg if self.seg_on else None, self.fb.tobytes()

def trace(p, start=0, secs=12, seed=0):
    """Effet d'un programme : sorties a chaque dixieme de seconde, avec switches et boutons qui bougent. None s'il est invalide."""
    r = np.random.default_rng(seed); m = Machine(sw=int(r.integers(65536)), seed=int(r.integers(1, 65535))); out = []
    m.led = int(r.integers(65536)); m.seg = int(r.integers(1, 20)); m.seg_on = True; m.draw(0, 0, 0, 16, 12, 5)
    try:
        m.load(p); out.append(m.state())
        for t in range(secs * 10):
            if t % 5 == 2: m.sw ^= int(r.integers(65536)) & int(r.integers(65536))
            m.btn = int(r.integers(1, 32)) if t % 6 < 3 else 0
            m.tick(); out.append(m.state())
    except Bad: return None
    return out, m.read, [k.loop for k in m.tasks]
def same(a, b):
    """Meme effet (STOP se compare au texte : il n'agit que sur les autres taches)."""
    if a == b: return True
    if (ID["STOP"] in a) != (ID["STOP"] in b) or not a or not b: return False
    return all((x := trace(a, seed=s)) is not None and x == trace(b, seed=s) for s in (1, 2))

if __name__ == "__main__":
    m = Machine()
    def t(p, *chk):
        m.load(asm(p))
        for dt, f, w in chk: m.tick(dt); assert f(m) == w, (p, dt, f(m), w)
    led, seg = (lambda m: m.led), (lambda m: m.seg)
    t("ON LED n0 n3", (0, led, 9)); t("OFF LED n0", (0, led, 8)); t("LOOP TOG LED n3 WAIT n1", (0, led, 0), (10, led, 8), (10, led, 0))
    t("SET SEG n1 n2 ADD SEG n3 n5", (0, seg, 47)); assert len(m.tasks) == 1
    t("ON LED n3", (25, led, 8)); assert not m.tasks                    # le clignotement de LD3 est remplace
    m.led = 0; t("LOOP IF SW n3 ON LED n5 ELSE OFF LED n5 END"); m.sw = 8; m.tick(2); assert m.led == 32; m.sw = 0; m.tick(2); assert m.led == 0
    t("LOOP WHEN BTN n0 ADD SEG n1"); m.tick(); m.btn = 1; m.tick(5); m.btn = 0; m.tick(3); m.btn = 1; m.tick(2); assert m.seg == 49, m.seg
    t("STOP"); assert not m.tasks
    t("SET SEG n3 REP n3 WAIT n1 SUB SEG n1 END ON LEDS", (29, seg, 1), (2, led, 65535))
    t("SET A n1 n2 MUL A n3 SUB A n5 n0 READ A"); assert [NAMES[i] for i in m.read] == ["SUB", "n1", "n4"]
    m.sw = 0x8005; t("READ SWS"); assert [NAMES[i] for i in m.read] == ["n0", "n2", "n15"]
    t("SET LEDS n1 LOOP TICK n1 ROL LEDS", (16, led, 1)); t("CLS DRAW n1 n4 n2 n8 n8 n4"); assert (m.fb == 4).any()
    for bad in ("ON n3", "SET LED", "DRAW n1 n2", "END", "n3"):
        try: m.load(asm(bad)); raise SystemExit("accepte : " + bad)
        except Bad: pass
    assert same(asm("ON LED n1 n2"), asm("ON LED n2 ON LED n1")) and not same(asm("ON LED n1"), asm("ON LED n2"))
    print("simulateur OK")
