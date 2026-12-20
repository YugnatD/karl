"""Corpus synthetique de Karl v2.1 : <user>demande<karl><programme>reponse<end> (programme : voir isa.py).
make(rng, heldout) tire une conversation : liste de (demande, programme, lecture, reponse). ~10 % des formulations (hash) sont reservees au test."""
import random, re, zlib
from isa import *
NUM = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen".split()
R = random.Random(); KEY = []
def g(T, **k):
    """Choisit dans les [a|b|c] (imbriquables) puis remplace les {x}. La formulation tiree sert de cle train/test."""
    while (m := re.search(r"\[([^\[\]]*)\]", T)): T = T[:m.start()] + R.choice(m[1].split("|")) + T[m.end():]
    KEY.append(T); return T.format(**k)
def pick(**w): return R.choices(list(w), list(w.values()))[0]
def joinl(q, c=" and "): return q[0] if len(q) == 1 else ", ".join(q[:-1]) + c + q[-1]
WORD = {20: "twenty", 30: "thirty", 50: "fifty", 100: "one hundred", 1000: "one thousand"}
def say(v): return NUM[v] if 0 <= v < 16 and R.random() < .2 else WORD[v] if v in WORD and R.random() < .15 else str(v)
def idx(l): return " ".join(f"n{i}" for i in l)

# ---------------------------------------------------------------- noms
ORD = "first second third fourth fifth sixth seventh eighth ninth tenth".split()
def led1(i):
    if i < 10 and R.random() < .03: return g("the {o} [led|light]", o=ORD[i])
    return g("[LD{i}|LD{i}|LD{i}|led {i}|led {i}|LED {i}|led{i}|ld {i}|the led {i}|led number {i}|light {i}|the light number {i}|led {w}|light {w}]", i=i, w=NUM[i])
def leds(many=True):
    """-> (texte, liste d'index, nom dans la reponse)"""
    u = R.random() if many else 0
    if u < .62: i = R.randrange(16); return led1(i), [i], f"LD{i}"
    if u < .84:
        l = R.sample(range(16), R.choice([2, 2, 2, 3, 3, 4])); p = [led1(i) for i in l]
        if R.random() < .5: p = [p[0] if p[0].startswith("l") else f"leds {l[0]}"] + [str(i) for i in l[1:]]
        if R.random() < .25: return "leds " + g("[ |, | and ]").join(str(i) for i in l) if R.random() < .6 else " ".join(p), l, joinl([f"LD{i}" for i in l])
        return joinl(p, R.choice([" and ", " and ", ", "])), l, joinl([f"LD{i}" for i in l])
    if u < .92:
        a = R.randrange(13); b = R.randint(a + 2, min(15, a + 7)); return g("[leds|the leds|LEDs|lights] {a} [to|to|through] {b}", a=a, b=b), list(range(a, b + 1)), f"LD{a} to LD{b}"
    if u < .95: return g("[the first|first] {n} leds", n=say(n := R.randint(2, 8))), list(range(n)), f"The first {n} LEDs"
    o = R.randrange(2); return g("[the |][" + ("odd" if o else "even") + "] [leds|lights]"), list(range(o, 16, 2)), f"The {'odd' if o else 'even'} LEDs"
ALL = "[all the leds|all leds|every led|all the lights|all of the lights|every light|the leds|all LEDs|all 16 leds]"
def sw1(i): return g("[SW{i}|SW{i}|switch {i}|switch {i}|the switch {i}|switch number {i}|sw {i}|sw{i}|switch {w}]", i=i, w=NUM[i])
BTN = ["center", "up", "left", "right", "down"]
def btn():
    b = R.choice([0, 0, 1, 2, 3, 4])
    if b == 0 and R.random() < .6: return g("[the button|a button|the center button|the middle button]"), 0, "the center button"
    return g("[the {b} button|the {b} button|button {b}|the button {b}]", b="top" if b == 1 and R.random() < .2 else "bottom" if b == 4 and R.random() < .2 else BTN[b]), b, f"the {BTN[b]} button"
def secs(lo=1):
    """Duree -> (texte, instruction, texte de reponse)"""
    u = R.random()
    if u < .1: t, n = R.choice([("half a second", 5), ("0.5 seconds", 5), ("100 ms", 1), ("200 ms", 2), ("500 ms", 5), ("a tenth of a second", 1)]); return g(f"[{t}]"), f"TICK n{n}", {1: "0.1 s", 2: "0.2 s", 5: "0.5 s"}[n]
    if u < .2: m = R.choice([1, 1, 2, 3, 5, 10]); return g("[a minute|one minute|1 minute]" if m == 1 else "{m} minutes", m=say(m)), f"WAIT {num(60 * m)}", f"{60 * m} s"
    s = R.choices([1, R.randint(2, 10), R.randint(11, 99)], [25, 55, 20])[0]
    return (g("[a second|one second|1 second|1s]") if s == 1 else g("{s} [seconds|seconds|seconds|sec|s]", s=say(s))), f"WAIT {num(s)}", f"{s} s"
def period():
    """Periode -> (texte, instruction, texte de reponse)"""
    u = R.random()
    if u < .35: return g("[every second|every second|every second|each second|every 1 second|every one second|once per second|once a second|every sec]"), "WAIT n1", "every second"
    if u < .45:
        n, t = R.choice([(5, "[every half second|every half a second|twice per second|twice a second|two times per second|every 0.5 seconds|every 500 ms]"), (2, "[every 200 ms|5 times per second|every 0.2 seconds]"), (1, "[every 100 ms|10 times per second|ten times per second|every 0.1 seconds]")])
        return g(t), f"TICK n{n}", f"every 0.{n} s"
    if u < .52: return g("[every minute|once a minute|each minute|every 60 seconds]"), "WAIT n6 n0", "every 60 s"
    s = R.choices([R.randint(2, 10), R.randint(11, 99)], [80, 20])[0]; return g("[every|every|every|each] {s} [seconds|seconds|seconds|sec|s]", s=say(s)), f"WAIT {num(s)}", f"every {s} s"

# ---------------------------------------------------------------- dessin
SH = {"square": "square", "circle": "circle", "triangle": "triangle", "star": "star", "heart": "heart", "moon": "moon", "diamond": "diamond"}
DEFC = {"square": "green", "circle": "blue", "triangle": "cyan", "star": "yellow", "heart": "red", "moon": "white", "diamond": "magenta"}
PC = COLORS[1:]
def dr(s, x, y, w, h, c): return f"DRAW n{SHAPES.index(s)} n{x} n{y} n{w % 16} n{h % 16} n{COLORS.index(c) if isinstance(c, str) else c}"
def colw(c): return R.choice(["pink", "purple"]) if c == "magenta" and R.random() < .4 else R.choice(["light blue"]) if c == "cyan" and R.random() < .1 else c
SYN = {"circle": "ball|disc|dot|round shape", "square": "box|rectangle|block", "moon": "crescent|crescent moon", "diamond": "rhombus|diamond shape", "triangle": "pyramid", "heart": "love heart", "star": "star shape"}
def sname(s): return g("[" + SYN[s] + "]") if R.random() < .12 else s
def art(t): return re.sub(r"\b([Aa]) (?=[aeiou])", r"\1n ", t)
SIZES = [("small", 4), ("tiny", 2), ("little", 4), ("big", 10), ("large", 10), ("huge", 12), ("small", 4), ("big", 10), ("mini", 2), ("very small", 2), ("giant", 12), ("enormous", 12), ("very big", 12)]
def shape():
    """-> (texte, instruction, nom)"""
    s = R.choice(list(SH)); c = R.choice(PC) if R.random() < .6 else ""; cc = c or DEFC[s]; w = h = 8; x, y = 4, 2; size = pos = ""
    if R.random() < .3: size, w = R.choice(SIZES); h = w; x, y = (16 - w) // 2, (12 - h) // 2
    if R.random() < .3:
        if not size: w = h = 4
        w = h = min(w, 6); mx, my = (16 - w) // 2, (12 - h) // 2; X, Y = 16 - w, 12 - h
        pos, x, y = R.choice([("[on the left|at the left|on the left side|to the left]", 0, my), ("[on the right|at the right|on the right side|to the right]", X, my), ("[at the top|on top|at the top of the screen|up top]", mx, 0), ("[at the bottom|on the bottom|at the bottom of the screen|down below]", mx, Y), ("[in the center|in the middle|in the middle of the screen|centered]", mx, my),
                              ("[in the top left corner|in the upper left corner|at the top left|top left]", 0, 0), ("[in the top right corner|in the upper right corner|at the top right|top right]", X, 0), ("[in the bottom left corner|in the lower left corner|at the bottom left|bottom left]", 0, Y), ("[in the bottom right corner|in the lower right corner|at the bottom right|bottom right]", X, Y)])
    if c and R.random() < .08: t = g("[a|a|the] " + (size + " " if size else "") + "{s} [in {c}|colored {c}|that is {c}|, {c},]" + (" " + pos if pos else ""), c=colw(c), s=sname(s))
    else: t = g("[a|a|a|the|one] " + " ".join(filter(None, [size, "{c}" if c else R.choice(["", "", "nice"]), "{s}"])) + (" " + pos if pos else ""), c=colw(c) if c else "", s=sname(s))
    return art(t), dr(s, x, y, w, h, cc), f"a {cc} {s}"
def obj(o, x, c=None):
    """Objet de 5 a 7 cases de large pose au sol (ligne 11), a partir de la colonne x."""
    d = lambda s, a, y, w, h, k: dr(s, x + a, y, w, h, k)
    return " ".join({"house": lambda: [d("square", 0, 6, 6, 6, c or "yellow"), d("triangle", 0, 3, 6, 3, "red"), d("square", 2, 9, 2, 3, "blue")],
        "tree": lambda: [d("square", 2, 8, 1, 4, "red"), d("circle", 0, 3, 5, 6, c or "green")],
        "pine": lambda: [d("square", 2, 9, 1, 3, "red"), d("triangle", 0, 2, 5, 7, c or "green")],
        "car": lambda: [d("square", 1, 7, 3, 2, "cyan"), d("square", 0, 9, 6, 2, c or "red"), d("circle", 0, 10, 2, 2, "white"), d("circle", 4, 10, 2, 2, "white")],
        "boat": lambda: [d("triangle", 1, 4, 4, 5, "white"), d("funnel", 0, 9, 6, 3, c or "red")],
        "snowman": lambda: [d("circle", 0, 6, 6, 6, "white"), d("circle", 1, 2, 4, 4, "white"), d("square", 2, 1, 2, 1, c or "red")],
        "rocket": lambda: [d("triangle", 1, 1, 3, 3, "red"), d("square", 1, 4, 3, 5, c or "white"), d("funnel", 1, 9, 3, 3, "yellow")],
        "flower": lambda: [d("square", 2, 6, 1, 6, "green"), d("star", 0, 1, 5, 5, c or "magenta"), d("circle", 2, 3, 1, 1, "yellow")],
        "robot": lambda: [d("square", 1, 2, 4, 3, c or "cyan"), d("square", 2, 3, 1, 1, "red"), d("square", 3, 3, 1, 1, "red"), d("square", 0, 5, 6, 5, c or "cyan"), d("square", 1, 10, 1, 2, "white"), d("square", 4, 10, 1, 2, "white")],
        "ice cream": lambda: [d("funnel", 1, 5, 4, 7, "yellow"), d("circle", 1, 1, 4, 5, c or "magenta")],
        "castle": lambda: [d("square", 0, 4, 2, 8, c or "white"), d("square", 4, 4, 2, 8, c or "white"), d("square", 2, 7, 2, 5, c or "white"), d("triangle", 0, 2, 2, 2, "red"), d("triangle", 4, 2, 2, 2, "red")],
        "mushroom": lambda: [d("square", 2, 7, 2, 5, "white"), d("circle", 0, 3, 6, 5, c or "red")],
        "bicycle": lambda: [d("funnel", 1, 6, 5, 4, c or "red"), d("square", 5, 5, 1, 2, c or "red"), d("circle", 0, 9, 3, 3, "white"), d("circle", 1, 10, 1, 1, "black"), d("circle", 4, 9, 3, 3, "white"), d("circle", 5, 10, 1, 1, "black")]}[o]())
OBJ = "house tree car boat snowman rocket flower robot castle mushroom bicycle".split() + ["ice cream", "pine"]
SKY = {"sun": dr("circle", 12, 0, 3, 3, "yellow"), "moon": dr("moon", 12, 0, 3, 3, "white"), "star": dr("star", 12, 0, 3, 3, "yellow")}
FACE = dr("circle", 2, 0, 12, 12, "yellow") + " " + dr("circle", 5, 3, 2, 2, "black") + " " + dr("circle", 9, 3, 2, 2, "black") + " "
FLAG = {"france": ["v", "blue", "white", "red"], "italy": ["v", "green", "white", "red"], "ireland": None, "germany": ["h", "black", "red", "yellow"], "belgium": ["v", "black", "yellow", "red"],
        "the netherlands": ["h", "red", "white", "blue"], "russia": ["h", "white", "blue", "red"]}; del FLAG["ireland"]
def stripes(k, *c): return " ".join(dr("square", 2 + 4 * i, 2, 4, 8, q) if k == "v" else dr("square", 2, 1 + 3 * i, 12, 3, q) for i, q in enumerate(c))
FLAGS = {k: stripes(*v) for k, v in FLAG.items()}
FLAGS["japan"] = dr("square", 2, 2, 12, 8, "white") + " " + dr("circle", 6, 4, 4, 4, "red")
FLAGS["switzerland"] = dr("square", 3, 1, 10, 10, "red") + " " + dr("square", 7, 3, 2, 6, "white") + " " + dr("square", 5, 5, 6, 2, "white")
def an(w): return ("an " if w[0] in "aeiou" else "a ") + w
def picture():
    """-> (texte, instructions, nom)"""
    k = pick(sun=5, one=38, colored=15, two=16, sky=13, face=5, flag=9, shapes2=12, lr=4, above=4, three=4, same=4)
    if k == "sun": return g("[a|the] sun"), dr("circle", 4, 2, 8, 8, "yellow"), "a sun"
    if k == "flag":
        n = R.choice(list(FLAGS))
        if R.random() < .4: return g("[the|the|a] {a} flag", a=ADJ[n]), FLAGS[n], f"the flag of {n.title().replace('The ', 'the ')}"
        return g("the [flag of {n}|{n} flag]", n=n if R.random() < .5 else n.title().replace("The ", "the ")), FLAGS[n], f"the flag of {n.title().replace('The ', 'the ')}"
    if k == "face":
        if R.random() < .7: return g("[a face|a smiley|a smiley face|a happy face|a smile|a smiling face]"), FACE + dr("funnel", 5, 7, 6, 3, "red"), "a happy face"
        return g("[a sad face|a sad smiley|an unhappy face]"), FACE + dr("triangle", 5, 7, 6, 3, "red"), "a sad face"
    if k in ("shapes2", "lr", "above", "three", "same"):
        a, b, e = [R.choice(list(SH))] * 3 if k == "same" or R.random() < .15 else R.sample(list(SH), 3); c, d, f = R.choice(PC), R.choice(PC), R.choice(PC); A, B = g("a {c} {a}", c=colw(c), a=sname(a)), g("a {d} {b}", d=colw(d), b=sname(b)); P = dr(a, 1, 3, 6, 6, c) + " " + dr(b, 9, 3, 6, 6, d); nm = f"a {c} {a} and a {d} {b}"
        if k == "same":
            if R.random() < .65: return g("[two|2|a pair of] {c} {a}s[||| side by side]", c=colw(c), a=a), dr(a, 1, 3, 6, 6, c) + " " + dr(a, 9, 3, 6, 6, c), f"two {c} {a}s"
            return g("[three|3] {c} {a}s[|| in a row]", c=colw(c), a=a), " ".join(dr(a, x, 4, 4, 4, c) for x in (1, 6, 11)), f"three {c} {a}s"
        if k == "three": return A + ", " + B + g("[ and |, and ]a {f} {e}", f=colw(f), e=sname(e)), " ".join(dr(s, x, 4, 4, 4, q) for s, x, q in ((a, 1, c), (b, 6, d), (e, 11, f))), f"a {c} {a}, a {d} {b} and a {f} {e}"
        if k == "above": return (A + g(" [above|on top of|over] ") + B if R.random() < .55 else B + g(" [below|underneath|beneath] ") + A), dr(a, 5, 0, 6, 6, c) + " " + dr(b, 5, 6, 6, 6, d), nm
        if k == "lr": return (A + g(" [on the left|to the left|at the left] and ") + B + g(" [on the right|to the right|at the right]") if R.random() < .6 else B + " on the right and " + A + " on the left"), P, nm
        return A + g("[ and | and | and | next to | beside | with | and also |, | together with ]") + B, P, nm
    o = R.choice(OBJ); n = {"pine": "pine tree"}.get(o, o); n = "bike" if o == "bicycle" and R.random() < .4 else n
    if k == "one": return g("[a|a|a|a nice|a little|the] {n}", n=n) if o != "ice cream" else g("[an|the] ice cream"), obj(o, 5), an(n)
    if k == "colored" and o not in ("snowman",): c = R.choice(PC); return g("a {c} {n}", c=colw(c), n=n), obj(o, 5, c), f"a {c} {n}"
    if k == "sky": s = R.choice(list(SKY)); return an(n) + g(" [and|with|under] [the|a] {s}", s=s), obj(o, 4) + " " + SKY[s], f"{an(n)} and a {s}"
    b = R.choice([q for q in OBJ if q != o]); m = {"pine": "pine tree"}.get(b, b); return an(n) + g(" [and|with|next to] ") + an(m), obj(o, 1) + " " + obj(b, 9), f"{an(n)} and {an(m)}"
DRAW = "[draw|draw|draw|show|show me|draw me|display|paint|make|put|print] {x}[|||| on the screen| on the vga| on the VGA| on screen| on the monitor| on the display]"
def drawing():
    x, p, n = shape() if R.random() < .5 else picture(); return x, p, n
ADJ = {"france": "french", "italy": "italian", "germany": "german", "belgium": "belgian", "the netherlands": "dutch", "russia": "russian", "japan": "japanese", "switzerland": "swiss"}

# ---------------------------------------------------------------- actions simples : (imperatif, programme, constat)
def simple(deep=True):
    k = pick(on=24, off=12, tog=8, all=9, draw=16, cls=4, seg=10, segop=5, segoff=2, rnd=4, bg=2, shift=2)
    if k in ("on", "off", "tog"):
        x, l, n = leds(); be = "is" if len(l) == 1 else "are"
        q, o, s = {"on": ("[turn on {x}|turn on {x}|turn {x} on|switch on {x}|switch {x} on|light up {x}|light {x}|enable {x}|activate {x}|set {x}|set {x} to 1|put {x} on|set {x} on|power on {x}]", "ON", f"{n} {be} on"),
                   "off": ("[turn off {x}|turn off {x}|turn {x} off|switch off {x}|switch {x} off|disable {x}|deactivate {x}|clear {x}|set {x} to 0|put {x} off|shut off {x}|power off {x}]", "OFF", f"{n} {be} off"),
                   "tog": ("[toggle {x}|toggle {x}|flip {x}|invert {x}|change the state of {x}]", "TOG", f"{n} {'has' if be == 'is' else 'have'} changed")}[k]
        if R.random() < .22:
            q = {"on": "[{x} on|{x} on|{x} should be on|{x} must be on|{x} to on|make {x} shine|make {x} glow|bring {x} up|fire up {x}|start {x}|let {x} shine|let there be light on {x}|get {x} on]",
                 "off": "[{x} off|{x} off|{x} should be off|{x} must be off|{x} to off|kill {x}|kill {x}|stop {x}|cut {x}|put out {x}|get {x} off|extinguish {x}|make {x} dark]", "tog": "[{x} toggle|switch the state of {x}|reverse {x}|swap {x}|change {x}]"}[k]
        return g(q, x=x), f"{o} LED {idx(l)}", s
    if k == "all":
        o, q, s = R.choice([("ON", "[turn on {x}|turn {x} on|switch on {x}|light up {x}|enable {x}|set {x}]", "on"), ("OFF", "[turn off {x}|turn {x} off|switch off {x}|switch {x} off|clear {x}|disable {x}]", "off"), ("TOG", "[toggle {x}|invert {x}|flip {x}]", "inverted")])
        if R.random() < .25 and o != "TOG": q = {"ON": "[lights on|all lights on|leds on|all leds on|everything on|all on|full light|light everything up|turn everything on|all the lights should be on]", "OFF": "[lights off|lights out|all lights out|all leds off|leds off|kill all the leds|kill the lights|no more light|make it dark|all the leds should be off]"}[o]
        return g(q, x=g(ALL)), f"{o} LEDS", f"all the LEDs are {s}"
    if k == "draw": x, p, n = drawing() if deep else shape(); return (g(DRAW, x=x) if R.random() < .85 else g("[{x}|{x} on the screen|i would like to see {x}|i want to see {x}|can i see {x}|let me see {x}|i want {x} on the screen|give me {x}|sketch {x}|create {x}]", x=x)), "CLS " + p, f"I drew {n}"
    if k == "cls": return g("[clear|clear|erase|clean|wipe|empty|clean up|reset] [the screen|the screen|the screen|the vga|the monitor|the picture|the drawing|the image]"), "CLS", "the screen is empty"
    if k == "bg": c = R.choice(PC); return g("[fill the screen with {c}|make the screen {c}|paint the screen {c}|set the background to {c}|fill the screen in {c}]", c=colw(c)), dr("square", 0, 0, 16, 16, c), f"the screen is {c}"
    SEG7 = "[the 7 segment|the 7 segment|the seven segment|the 7 segment display|the 7-segment display|the 7seg|the seven segment display|the 7 segments]"
    if k == "seg":
        n = R.randrange(10 ** R.randint(1, 4)); return g("[show {n} on {s}|display {n} on {s}|write {n} on {s}|put {n} on {s}|show the number {n}|display the number {n}|write the number {n}|display {n}|set {s} to {n}|show number {n}|print {n} on {s}|write {n}|write {n}|{n} on {s}|set the number to {n}|set the counter to {n}|put {n}|i want {n} on {s}|put the number {n} on {s}]", n=n, s=g(SEG7)), f"SET SEG {num(n)}", f"the display shows {n}"
    if k == "segop":
        n = R.choice([1, 1, 1, 2, 5, 10, R.randint(2, 99)]); o = R.choice(["ADD", "ADD", "SUB"]); C = g("[the number|the counter|the 7 segment|the display|the 7 segment number]")
        if n == 1 and R.random() < .6: q = g("[increment|increase] {c}" if o == "ADD" else "[decrement|decrease] {c}", c=C)
        else: q = g("[add {n} to {c}|increment {c} by {n}|increase {c} by {n}]" if o == "ADD" else "[subtract {n} from {c}|decrement {c} by {n}|decrease {c} by {n}|remove {n} from {c}]", n=say(n), c=C)
        return q, f"{o} SEG {num(n)}", f"the number goes {'up' if o == 'ADD' else 'down'} by {n}"
    if k == "segoff": return g("[clear|turn off|switch off|erase|hide] [{s}|{s}|the number]", s=g(SEG7)), "OFF SEG", "the number is gone"
    if k == "rnd":
        u = R.random()
        if u < .4: return g("[turn on a random led|light a random led|switch on a random led|light up a random led|turn on any led]"), "SET A RND n1 n6 ON LED A", "a random LED is on"
        if u < .6: s = R.choice(list(SH)); return g("draw a {s} [in|with] a random color", s=s), f"CLS SET A RND n7 DRAW n{SHAPES.index(s)} n4 n2 n8 n8 A", f"I drew a {s}"
        n = R.choice([6, 10, 100, 1000, 20, R.randint(2, 9999)]); return g("[show|display|put] a random number [between 1 and|from 1 to|up to] {n}[| on {s}]", n=n, s=g(SEG7)), f"SET SEG RND {num(n)}", "here is a random number"
    o = R.choice(["ROL", "ROR"]); return g("[shift|rotate|move] the leds [to the |]" + ("left" if o == "ROL" else "right")), o + " LEDS", f"the LEDs moved {'left' if o == 'ROL' else 'right'}"
def cap(s): return s[0].upper() + s[1:]
def ok(s): return R.choice([cap(s) + ".", cap(s) + ".", f"Ok, {s}.", f"Done! {cap(s)}."])
def wantb(t): return t if R.random() < .8 else g("[i want you to|you should|just|you have to|it would be nice to|try to]") + " " + t

# ---------------------------------------------------------------- familles
def f_simple(): q, p, s = simple(); return q, p, None, ok(s)
def f_add():
    u = R.random()
    if u < .45:
        x, p, n = shape(); p = p if " n4 n2 n8 n8 " not in p else p.replace(" n4 n2 n8 n8 ", " n6 n4 n4 n4 ")
    elif u < .7: s = R.choice(list(SKY)); x, p, n = g("[the|a] {s} in the sky", s=s), SKY[s], f"a {s}"
    else: o = R.choice([q for q in OBJ if q != "pine"]); side, c = R.choice([("left", 1), ("right", 9)]); x, p, n = an(o) + g(" on the {s}", s=side), obj(o, c), an(o)
    return g("[add {x}|add {x}|also draw {x}|draw also {x}|add {x} to the picture|add {x} to the screen]", x=x), p, None, ok("I added " + n)
def f_two():
    a, b = simple(False), simple(False); u = R.random()
    if u < .7: return a[0] + g("[ and | and | and | then | and then |, then | and also ]") + b[0], a[1] + " " + b[1], None, ok(f"{a[2]} and {b[2]}" if R.random() < .5 else "both are done")
    t, w, e = secs(); return a[0] + g("[ and after {t} | then after {t} |, wait {t} and |, wait {t} then | then wait {t} and ]", t=t) + b[0], f"{a[1]} {w} {b[1]}", None, ok(f"{a[2]}, and the rest comes after {e}")
def short(on=None):
    """Forme elliptique : « led 3 on »."""
    x, l, n = leds(); on = R.random() < .55 if on is None else on; return x + (" on" if on else " off"), f"{'ON' if on else 'OFF'} LED {idx(l)}", f"{n} {'is' if len(l) == 1 else 'are'} {'on' if on else 'off'}"
def f_multi():
    u = R.random()
    if u < .4:
        a, b = short(), short(); s = g("[, | and |, and | then |. ]"); v = R.random()
        if v < .5: return a[0] + s + b[0], a[1] + " " + b[1], None, ok(f"{a[2]} and {b[2]}")
        return g("[turn|put|switch|set] ") + a[0] + s + b[0], a[1] + " " + b[1], None, ok(f"{a[2]} and {b[2]}")
    if u < .65:
        l = R.sample(range(16), R.randint(3, 5)) if R.random() < .5 else list(range(a := R.randrange(12), a + R.randint(3, 5))); w = R.choice(["TICK n5", "TICK n5", "WAIT n1"]); nm = ", ".join(str(i) for i in l[:-1]) + " and " + str(l[-1])
        return g("[turn on|light|switch on|light up] leds {n} [one after the other|one by one|in sequence|one at a time]", n=nm) + (g("[ every second| with one second between them| each second]") if w == "WAIT n1" else ""), f" {w} ".join(f"ON LED n{i}" for i in l), None, ok("they come one by one")
    if u < .8:
        a, b, c = simple(False), simple(False), simple(False); return a[0] + g("[, | and |, then ]") + b[0] + g("[ and |, and | and then |, then ]") + c[0], f"{a[1]} {b[1]} {c[1]}", None, ok("the three things are done")
    t, w, e = secs(); a, b = simple(False), simple(False)
    if R.random() < .5: return g("[wait {t}|wait for {t}] [then|and|and then] ", t=t) + a[0], f"{w} {a[1]}", None, R.choice([f"Ok, in {e}.", f"I will do it in {e}."])
    return a[0] + g("[ and {t} later | then {t} later |, {t} later ]", t=t) + b[0], f"{a[1]} {w} {b[1]}", None, ok(f"{a[2]}, and the rest comes after {e}")
def cnd():
    """Condition -> (texte, code, nom)"""
    u = R.random()
    if u < .7: i = R.randrange(16); up = R.random() < .75; return sw1(i) + " " + g("[is up|is on|is up|is high]" if up else "[is down|is off|is low]"), f"SW n{i}" + ("" if up else " EQ n0"), f"SW{i}"
    if u < .85: t, b, n = btn(); return t + " is pressed", f"BTN n{b}", n
    n = R.choice([5, 10, 100, R.randint(1, 300)]); w = R.choice(["switches", "number"]); o = R.choice(["GT", "LT"]); return g(("[the value of the switches|the switches value|the switches]" if w == "switches" else "[the number|the counter]") + (" [is greater than|is above|is more than|is bigger than]" if o == "GT" else " [is less than|is below|is smaller than]") + " {n}", n=n), f"{'SWS' if w == 'switches' else 'SEG'} {o} {num(n)}", "the " + w
def f_combo():
    k = pick(percond=20, blinkif=16, andor=14, sel=10, evtimed=16, evtwo=12, reptimes=12, swap=8, perseq=12)
    if k == "percond":
        c, C, n = cnd(); a = simple(False); t, w, e = period(); u = R.random()
        q = t + g("[, | ]if ") + c + g("[, | then |, then | ]") + a[0] if u < .4 else t + g("[, | ]") + a[0] + " if " + c if u < .7 else a[0] + " " + t + g(" [if|when|while|as long as|only if] ") + c
        return q, f"LOOP IF {C} {a[1]} END {w}", None, ok(f"I check {n} {e}")
    if k == "blinkif":
        c, C, n = cnd(); x, l, m = leds(); u = R.random(); t, w, e = period() if u < .5 else ("", "TICK n5", ""); B = g("[blink {x}|make {x} blink|flash {x}]", x=x) + (" " + t if t else "")
        q = B + g(" [while|if|when|only if|as long as] ") + c if R.random() < .6 else g("[while|if|when|as long as] ") + c + g("[, | ]") + B
        return q, f"LOOP IF {C} TOG LED {idx(l)} ELSE OFF LED {idx(l)} END {w}", None, ok(f"{n} makes {m} blink")
    if k == "andor":
        i, j = R.sample(range(16), 2); x, l, m = leds(); L = idx(l); o = R.random() < .6; b = g("[{a} and {b} are [up|on|both up|both on]|{a} and {b} are [up|on]|{a} is [up|on] and {b} is [up|on]|switches {i} and {j} are [up|on|both up]]" if o else "[{a} or {b} is [up|on]|{a} or {b} is [up|on]|either {a} or {b} is [up|on]|switch {i} or {j} is [up|on]]", a=sw1(i), b=sw1(j), i=i, j=j)
        q = g("[turn on {x}|light {x}|switch on {x}] [if|when|while|only if] ", x=x) + b if R.random() < .6 else g("[if|when|while] ") + b + g("[, | ][turn on {x}|light {x}|switch on {x}]", x=x)
        p = f"LOOP IF SW n{i} IF SW n{j} ON LED {L} ELSE OFF LED {L} END ELSE OFF LED {L} END" if o else f"LOOP SET A SW n{i} ADD A SW n{j} IF A ON LED {L} ELSE OFF LED {L} END"; return q, p, None, ok(f"SW{i} {'and' if o else 'or'} SW{j} light{'s' if not o else ''} {m}")
    if k == "sel":
        c, C, n = cnd(); a, b = R.sample(range(16), 2); return g("[if|when] ") + c + g("[, | ][turn on {a} [, |][else|otherwise] turn on {b}|light {a} [else|otherwise] light {b}|turn on {a} and if not turn on {b}]", a=led1(a), b=led1(b)), f"LOOP IF {C} ON LED n{a} OFF LED n{b} ELSE OFF LED n{a} ON LED n{b} END", None, ok(f"{n} chooses between LD{a} and LD{b}")
    EV = lambda: (lambda t, b, n: (g("[when|when|whenever|each time|every time|if] [i press {b}|i press {b}|{b} is pressed|i push {b}]", b=t), f"BTN n{b}", n))(*btn()) if R.random() < .7 else (lambda i: (g("[when|whenever|each time] {s} [goes up|is turned on|is switched on]", s=sw1(i)), f"SW n{i}", f"SW{i}"))(R.randrange(16))
    if k == "evtimed":
        c, C, n = EV(); x, l, m = leds(); L = idx(l); u = R.random()
        if u < .5: t, w, e = secs(); a = g("[turn on {x} for {t}|light {x} for {t}|switch on {x} for {t}|turn {x} on for {t}]", x=x, t=t); p = f"ON LED {L} {w} OFF LED {L}"
        elif u < .8: z = R.choice([2, 3, 3, 5, 10]); a = g("[blink {x} {z} times|flash {x} {z} times|make {x} blink {z} times]", x=x, z=say(z)); p = f"REP {num(z)} ON LED {L} TICK n5 OFF LED {L} TICK n5 END"
        else: z = R.choice([3, 5, 10, 20]); a = g("[count down from {z}|start a countdown from {z}]", z=z); p = f"SET SEG {num(z)} REP {num(z)} WAIT n1 SUB SEG n1 END"
        return (c + g("[, | ]") + a if R.random() < .7 else a + " " + c), f"LOOP WHEN {C} {p}", None, ok(f"I watch {n}")
    if k == "evtwo": c, C, n = EV(); a, b = simple(False), simple(False); return c + g("[, | ]") + a[0] + g(" [and|and|then|and then] ") + b[0], f"LOOP WHEN {C} {a[1]} {b[1]}", None, ok(f"I watch {n}")
    if k == "reptimes":
        a = simple(False); z = R.choice([2, 3, 4, 5, 10, R.randint(2, 60)]); t, w, e = period(); return g("[{a} {z} times, {t}|{a} {z} times {t}|{a} {t}, {z} times|{t} {a}, {z} times|repeat {z} times {t}: {a}]", a=a[0], z=say(z), t=t), f"REP {num(z)} {a[1]} {w} END", None, ok(f"{z} times, {e}")
    if k == "swap": a, b = simple(False), simple(False); t, w, e = secs(); return g("[alternate between {a} and {b} every {t}|{a}, wait {t}, {b}, wait {t} and repeat|{a} then after {t} {b} and repeat|every {t} switch between {a} and {b}]", a=a[0], b=b[0], t=t), f"LOOP {a[1]} {w} {b[1]} {w}", None, ok(f"I alternate every {e}")
    a, b = simple(False), simple(False); t, w, e = period(); return t + g("[, | ]") + a[0] + " and " + b[0], f"LOOP {a[1]} {b[1]} {w}", None, ok(f"I do both {e}")
def f_delay():
    t, w, e = secs(); u = R.random()
    if u < .5: a = simple(); return (g("[in|after] {t}[ |, ]", t=t) + a[0] if R.random() < .5 else a[0] + g(" [in|after] {t}", t=t)), f"{w} {a[1]}", None, R.choice([f"Ok, in {e}.", f"I will do it in {e}."])
    x, l, n = leds(); return g("[turn on {x} for {t}|turn {x} on for {t}|switch on {x} for {t}|light {x} for {t}|light up {x} for {t}|for {t} turn on {x}]", x=x, t=t), f"ON LED {idx(l)} {w} OFF LED {idx(l)}", None, ok(f"{n} {'is' if len(l) == 1 else 'are'} on for {e}")
def f_blink():
    k = pick(per=45, plain=12, fast=14, times=16, alt=8, draw=7)
    if k == "draw": x, p, n = shape(); return g("[blink {x}|make {x} blink|flash {x}|draw {x} that blinks|draw a blinking {y}]", x=x, y=re.sub(r"^\w+ ", "", x)), f"LOOP CLS TICK n5 {p} TICK n5", None, ok(f"you can see {n} blinking")
    if k == "alt": a, b = R.sample(range(16), 2); t, w, e = period(); return g("[blink {a} and {b} alternately {t}|alternate {a} and {b} {t}|alternate between {a} and {b} {t}|switch between {a} and {b} {t}]", a=led1(a), b=led1(b), t=t), f"ON LED n{a} OFF LED n{b} LOOP {w} TOG LED n{a} n{b}", None, ok(f"LD{a} and LD{b} alternate {e}")
    if R.random() < .25: x, T, n = g(ALL), "LEDS", "all the LEDs"; s = ""
    else: x, l, n = leds(); T = "LED " + idx(l); s = "s" if len(l) == 1 else ""
    if k == "times":
        c = R.choice([2, 3, 3, 4, 5, 5, 10, R.randint(2, 50)]); return g("[blink {x} {c} times|make {x} blink {c} times|flash {x} {c} times|{c} times blink {x}]", x=x, c=say(c)), f"REP {num(c)} ON {T} TICK n5 OFF {T} TICK n5 END", None, ok(f"{n} blink{s} {c} times")
    B = "[blink {x}|blink {x}|make {x} blink|flash {x}|make {x} flash]"
    if k == "plain": w, q, e = "TICK n5", g(B, x=x), "now"
    elif k == "fast": f = R.random() < .6; w, q, e = ("TICK n1", g(B, x=x) + g(" [fast|quickly|very fast|rapidly|faster]"), "fast") if f else ("WAIT n2", g(B, x=x) + g(" [slowly|very slowly|slow]"), "slowly")
    else: t, w, e = period(); q = g("[blink {x} {t}|blink {x} {t}|make {x} blink {t}|toggle {x} {t}|flash {x} {t}|{t} blink {x}|{t} toggle {x}|{t} invert {x}]", x=x, t=t)
    return q, f"LOOP TOG {T} {w}", None, ok(f"{n} blink{s} {e}")
def f_count():
    k = pick(led=30, seg=28, down=22, updown=8, stopat=12); D = "[the 7 segment|the seven segment|the 7 segment display|the display|the 7seg]"
    t, w, e = period()
    if k == "led":
        o = R.choice(["ADD", "ADD", "SUB"]); n = R.choice([1, 1, 1, 1, 2, 3, 5]); L = g("[the leds|the led bus|the led value|the leds value|the value on the leds]")
        if n > 1: q = g("[add {n} to {l} {t}|{t} add {n} to {l}|increment {l} by {n} {t}]" if o == "ADD" else "[subtract {n} from {l} {t}|{t} subtract {n} from {l}]", n=n, l=L, t=t)
        elif R.random() < .15: q, w, e = g("[count in binary on the leds|count on the leds|make the leds count|binary counter on the leds|show a binary counter on the leds]" if o == "ADD" else "[count down on the leds|make the leds count down]"), "WAIT n1", "every second"
        else: q = g("[increment {l} {t}|{t} increment {l}|add 1 to {l} {t}|{t} add one to {l}|count up on the leds {t}|increase {l} {t}|{t} increment {l} by 1|increment {l} by one {t}|{t} count on the leds]" if o == "ADD" else "[decrement {l} {t}|{t} decrement {l}|count down on the leds {t}|subtract 1 from {l} {t}|decrease {l} by one {t}]", l=L, t=t)
        return q, f"LOOP {o} LEDS n{n} {w}", None, ok(f"the LEDs count {'up' if o == 'ADD' else 'down'} {e}")
    if k == "seg":
        u = R.random(); C = g("[the number|the counter|the 7 segment|the 7 segment display|the display]")
        if u < .4: q = g("[increment {c} {t}|{t} increment {c}|add 1 to {c} {t}|{t} add one to {c}|{t} increase {c}]", c=C, t=t); return q, f"LOOP ADD SEG n1 {w}", None, ok(f"the number goes up {e}")
        if u < .7: return g("[count|count up|count the seconds|start a counter|start counting|run a counter|start a stopwatch|start a chronometer] on " + D), "SET SEG n0 LOOP WAIT n1 ADD SEG n1", None, ok("I am counting the seconds")
        n = R.randint(1, 500); return g("[count from {n}|count up from {n}|start counting from {n}|start a counter at {n}][| on " + D + "]", n=n), f"SET SEG {num(n)} LOOP WAIT n1 ADD SEG n1", None, ok(f"I am counting from {n}")
    if k == "down":
        n = R.choice([3, 5, 10, 10, 20, 30, 60, R.randint(2, 200)]); end = simple(False) if R.random() < .5 else None
        q = g("[count down from {n}|countdown from {n}|start a countdown from {n}|count down from {n} to 0|count from {n} to 0|do a countdown from {n}|make a countdown of {n} seconds|start a {n} second countdown|set a timer for {n} seconds|start a timer of {n} seconds]", n=n)
        if end: q += g("[ and then | then | and |, then | and at the end | and when it is done ]") + end[0]
        elif R.random() < .3: q += g(" on " + D)
        return q, f"SET SEG {num(n)} REP {num(n)} WAIT n1 SUB SEG n1 END" + (" " + end[1] if end else ""), None, ok(f"the countdown starts at {n}" + (f", then {end[2]}" if end and R.random() < .3 else ""))
    if k == "updown": a = R.randint(3, 60); return g("[count up to {a} and back|count to {a} and then back to 0|count up to {a} then down to 0]", a=a), f"SET SEG n0 REP {num(a)} WAIT n1 ADD SEG n1 END REP {num(a)} WAIT n1 SUB SEG n1 END", None, ok(f"I count to {a} and back")
    a = R.randint(2, 99); b = R.choice([0, 0, 1]); return g("count " + ("[to {a}|up to {a}|from 0 to {a}]" if b == 0 else "from 1 to {a}"), a=a), f"SET SEG n{b} LOOP WAIT n1 IF SEG LT {num(a)} ADD SEG n1 END", None, ok(f"I count to {a}")
def f_every():
    a = simple(False); t, w, e = period(); return (a[0] + " " + t if R.random() < .5 else t + g("[ |, ]") + a[0]), f"LOOP {a[1]} {w}", None, R.choice([f"Ok, {e}.", f"Done! I do it {e}.", f"I will do it {e}."])
def f_anim():
    k = pick(chase=34, move=26, bounce=10, colors=10, randled=10, randshape=10); S, sw, se = R.choice([("", "TICK n2", ""), ("", "TICK n2", ""), ("[fast|quickly]", "TICK n1", " fast"), ("[slowly|slow]", "WAIT n1", " slowly")])
    S = " " + g(S) if S else ""
    if k == "chase":
        r = R.random() < .3; q = g("[do a chaser|make a chaser|make a led chaser|do a led chase|make a running light|make the leds chase|run a light on the leds|animate the leds|make a light run on the leds|make a moving led]") + (g(" [to the right|right]") if r else g("[|| to the left]")) + S
        if R.random() < .12: q, r, sw, se = g("[knight rider|do a knight rider|make a knight rider effect|make a light go back and forth on the leds|make a led go back and forth]"), None, "TICK n1", ""
        if r is None: return q, "SET LEDS n1 LOOP REP n1 n5 TICK n1 ROL LEDS END REP n1 n5 TICK n1 ROR LEDS END", None, ok("the light goes back and forth")
        return q, f"SET LEDS n1 LOOP {sw} {'ROR' if r else 'ROL'} LEDS", None, ok("the light is running" + se)
    s = R.choice(list(SH)); c = R.choice(PC) if R.random() < .6 else ""; cc = c or DEFC[s]; n = (colw(c) + " " if c else "") + sname(s); I, C = SHAPES.index(s), COLORS.index(cc)
    if k == "move":
        d = R.choice(["right", "right", "left", "up", "down"]); fr = {"right": "from left to right", "left": "from right to left", "up": "from bottom to top", "down": "from top to bottom"}[d]
        q = g("[move a {n} {f}|make a {n} move {f}|move a {n} to the {d}|animate a {n} {f}|a {n} moving {f}|draw a {n} that moves {f}|make a {n} go {f}]" if d in ("left", "right") else "[move a {n} {f}|move a {n} {d}|make a {n} move {d}|make a {n} move {f}|draw a {n} that moves {d}]", n=n, f=fr, d=d) + S
        h = d in ("left", "right"); return q, f"SET A n{0 if d in ('right', 'down') else 12 if h else 8} LOOP CLS DRAW n{I} {'A n4' if h else 'n6 A'} n4 n4 n{C} {sw} {'ADD' if d in ('right', 'down') else 'SUB'} A n1", None, ok(f"the {cc} {s} moves {d}{se}")
    if k == "bounce": return g("[bounce a {n}|make a {n} bounce|make a bouncing {n}|draw a bouncing {n}|move a {n} back and forth|make a {n} go back and forth]", n=n), f"SET A n0 LOOP REP n1 n2 CLS DRAW n{I} A n4 n4 n4 n{C} TICK n1 ADD A n1 END REP n1 n2 CLS DRAW n{I} A n4 n4 n4 n{C} TICK n1 SUB A n1 END", None, ok(f"the {cc} {s} is bouncing")
    if k == "colors": t, w, e = period(); return g("[draw a {s} that changes color {t}|change the color of the {s} {t}|make a {s} change color {t}|{t} change the color of the {s}|draw a {s} and change its color {t}]", s=s, t=t), f"LOOP SET A RND n7 DRAW n{I} n4 n2 n8 n8 A {w}", None, ok(f"the {s} changes color {e}")
    t, w, e = period()
    if k == "randled": return g("[turn on a random led {t}|{t} turn on a random led|light a random led {t}|{t} light a random led]", t=t), f"LOOP SET LEDS n0 SET A RND n1 n6 ON LED A {w}", None, ok(f"a random LED lights up {e}")
    return g("[draw {s}s everywhere|draw random {s}s|fill the screen with random {s}s|draw {s}s at random places]", s=s), f"LOOP SET A RND n1 n4 SET B RND n9 SET C RND n7 DRAW n{I} A B n2 n2 C TICK n2", None, ok(f"look at all these {s}s")
def f_react():
    k = pick(level=30, mirror=12, sw=18, btn=32, cmp=10, hold=6)
    if k == "level":
        i = R.randrange(16); x, l, n = leds(); up = R.random() < .75; c, v = (g("[is up|is on|is up|is high|is set]"), "") if up else (g("[is down|is off|is low]"), " EQ n0"); L = idx(l); s = sw1(i); o = R.random() < .75
        q = g("[when|if|while|as long as] {s} {c}[ |, ]" + ("[turn on {x}|switch on {x}|light {x}|light up {x}]" if o else "[turn off {x}|switch off {x}]"), s=s, c=c, x=x) if R.random() < .6 else g(("[turn on {x}|light {x}|switch on {x}]" if o else "[turn off {x}|switch off {x}]") + " [when|if|while|only if|only when] {s} {c}", s=s, c=c, x=x)
        if R.random() < .2: q += g("[, otherwise | or else |, else | otherwise ][" + ("turn it off|switch it off]" if o else "turn it on|switch it on]")) if len(l) == 1 else ""
        a, b = ("ON", "OFF") if o else ("OFF", "ON"); return q, f"LOOP IF SW n{i}{v} {a} LED {L} ELSE {b} LED {L} END", None, ok(f"SW{i} controls {n}")
    if k == "mirror":
        u = R.random()
        if u < .5: return g("[show the switches on the leds|copy the switches to the leds|connect the switches to the leds|the leds follow the switches|make the leds follow the switches|mirror the switches on the leds|link the switches to the leds|display the switches on the leds|each switch controls its led|put the switches on the leds]"), "LOOP SET LEDS SWS", None, ok("the LEDs follow the switches")
        if u < .75: return g("[show the value of the switches|display the value of the switches|show the switches|display the switches|write the value of the switches] on [the 7 segment|the seven segment|the display|the 7 segment display]"), "LOOP SET SEG SWS", None, ok("the display follows the switches")
        i, j = R.randrange(16), R.randrange(16); return g("[connect {s} to {x}|link {s} to {x}|{s} controls {x}|use {s} to control {x}|control {x} with {s}|make {x} follow {s}]", s=sw1(i), x=led1(j)), f"LOOP SET LED n{j} SW n{i}", None, ok(f"SW{i} controls LD{j}")
    if k == "sw":
        i = R.randrange(16); a = simple(); up = R.random() < .75; s = sw1(i); v = "" if up else " EQ n0"
        while re.match(r"(ON|OFF) LED", a[1]): a = simple()
        c = g("[goes up|is turned on|goes high|is switched on|turns on|is up|is on]" if up else "[goes down|is turned off|goes low|is switched off|turns off|is down|is off]")
        q = g("[when|when|whenever|each time|every time|if] {s} {c}[ |, ]", s=s, c=c) + a[0] if R.random() < .65 else a[0] + g(" [when|whenever|each time|if] {s} {c}", s=s, c=c); return q, f"LOOP WHEN SW n{i}{v} {a[1]}", None, R.choice([f"Ok, I watch SW{i}.", f"Done! I am watching SW{i}."])
    if k == "btn":
        t, b, n = btn()
        if R.random() < .12: return g("[count the button presses|count how many times i press {b}|count the presses of {b}|count when i press {b}]" if b == 0 else "[count how many times i press {b}|count the presses of {b}|count when i press {b}]", b=t) + g("[| on the 7 segment| on the display]"), f"SET SEG n0 LOOP WHEN BTN n{b} ADD SEG n1", None, ok(f"I count {n}")
        a = simple(); c = g("[i press {b}|i press {b}|{b} is pressed|i push {b}|i click {b}|i hit {b}]", b=t); q = g("[when|when|whenever|each time|every time|if] {c}[ |, ]", c=c) + a[0] if R.random() < .7 else a[0] + g(" [when|whenever|each time|every time|if] {c}", c=c)
        return q, f"LOOP WHEN BTN n{b} {a[1]}", None, R.choice([f"Ok, I watch {n}.", f"Done! Press {n} to try."])
    if k == "hold": t, b, n = btn(); x, l, m = leds(); return g("[while|as long as] [i hold {b}|i press {b}|{b} is pressed|{b} is down] [turn on {x}|light {x}|light up {x}]" if R.random() < .6 else "[turn on {x}|light {x}] [while|as long as] [i hold {b}|i press {b}|{b} is pressed]", b=t, x=x), f"LOOP IF BTN n{b} ON LED {idx(l)} ELSE OFF LED {idx(l)} END", None, ok(f"hold {n} to light {m}")
    n = R.choice([5, 10, 20, 100, R.randint(1, 300)]); a = simple(False); o, w = R.choice([("EQ", "[reaches|is|is equal to|gets to]"), ("GT", "[is greater than|is above|is more than|is bigger than]"), ("LT", "[is less than|is below|is smaller than]")])
    q = g("[the number|the counter|the 7 segment|the display] " + w + " {n}", n=n); return g("[when|if] {q}[ |, ]", q=q) + a[0] if R.random() < .6 else a[0] + g(" [when|if] ") + q, f"LOOP WHEN SEG {o} {num(n)} {a[1]}", None, R.choice(["Ok, I watch the number.", "Done! I am watching the number."])
def num_r(x): return ("SUB " if x < 0 else "") + num(abs(x))
def f_read():
    k = pick(sw=30, sws=24, swn=8, led=14, leds=10, seg=6, btn=4, time=6)
    if k in ("sw", "led", "btn"):
        i = R.randrange(16) if k != "btn" else 0; v = R.randrange(2); N, x, up, dn = ("SW", sw1(i), "up", "down") if k == "sw" else ("LD", led1(i), "on", "off") if k == "led" else ("", "", "", "")
        if k == "btn": t, i, n = btn(); return g("is {b} pressed", b=t), f"READ BTN n{i}", num(v), f"{'Yes' if v else 'No'}, {n} is {'' if v else 'not '}pressed."
        if R.random() < .7:
            p = R.random() < .6; w = g("[on|up|high]" if p else "[off|down|low]") if k == "sw" else g("[on|lit]" if p else "off"); return g("is {x} {w}[||| right now| now]", x=x, w=w), f"READ {'SW' if k == 'sw' else 'LED'} n{i}", num(v), f"{'Yes' if v == p else 'No'}, {N}{i} is {up if v else dn}."
        if R.random() < .35 and k != "btn": w = g("[on|up|high]") if k == "sw" else "on"; return g("[tell me if {x} is {w}|can you tell me if {x} is {w}|do you know if {x} is {w}|i want to know if {x} is {w}|check if {x} is {w}|do you see {x} {w}|see if {x} is {w}]", x=x, w=w), f"READ {'SW' if k == 'sw' else 'LED'} n{i}", num(v), f"{'Yes' if v else 'No'}, {N}{i} is {up if v else dn}."
        return g("[what is the position of {x}|where is {x}|give me the state of {x}|what is the state of {x}|read {x}|check {x}|state of {x}|what about {x}|is {x} on or off|tell me the state of {x}|status of {x}|how is {x}]", x=x), f"READ {'SW' if k == 'sw' else 'LED'} n{i}", num(v), f"{N}{i} is {up if v else dn}."
    if k in ("sws", "swn", "leds"):
        l = sorted(R.sample(range(16), R.choices([0, 1, 2, 3, 4, R.randint(5, 16)], [10, 22, 22, 18, 12, 16])[0])); S = k != "leds"; N, w, on, D = ("SW", "switch", "up", "SWS") if S else ("LD", "LED", "on", "LEDS"); pl = "switches" if S else "LEDs"
        if k == "swn" or not S and R.random() < .4: return g("[how many {p} are [on|up]|count the {p}|how many {p}|count the {p} that are on]" if S else "[how many {p} are on|count the {p} that are on|how many {p} are lit]", p=pl if S else "leds"), f"READ {D}", idx(l), f"{len(l)} {w if len(l) == 1 else pl} {'is' if len(l) == 1 else 'are'} {on}."
        q = g("[which switches are [on|up]|which switch is [on|up]|are there switches [on|up]|is any switch [on|up]|tell me which switches are [on|up]|give me the switches that are [on|up]|read the switches|what is the state of the switches|list the switches|show me the switches|check the switches|what switches are [on|up]|state of the switches|read all the switches]" if S else "[which leds are on|which led is on|which lights are on|is any led on|tell me which leds are on|which leds are lit|what leds are on|state of the leds|read the leds|list the leds that are on|what is the state of the leds]")
        return q, f"READ {D}", idx(l), f"No {w} is {on}." if not l else f"All the {pl} are {on}." if len(l) == 16 else f"{joinl([f'{N}{i}' for i in l])} {'is' if len(l) == 1 else 'are'} {on}."
    if k == "seg": n = R.randrange(10 ** R.randint(1, 4)); return g("[what number is on the 7 segment|read the 7 segment|what is the number|what is the value of the counter|what does the display show|what is on the display|what number do you see|tell me the number|which number is displayed|read the counter|what is the counter at]"), "READ SEG", num(n), f"The number is {n}."
    n = R.randrange(10 ** R.randint(1, 5)) % 32000; return g("[how long have you been on|how long have you been running|what is your uptime|uptime|how old are you|since when are you on]"), "READ TIME", num(n), f"I have been awake for {n} seconds."
def f_math():
    k = pick(two=62, three=12, show=14, dice=12)
    if k == "dice":
        u = R.random()
        if u < .6: n = 6; q = g("[roll a dice|roll a die|throw a dice|roll the dice|throw the dice]")
        elif u < .7: v = R.randint(1, 2); return g("[flip a coin|toss a coin|heads or tails]"), "SET A RND n2 READ A", num(v), "Heads!" if v == 1 else "Tails!"
        else: n = R.choice([10, 100, 1000, 20, 50, R.randint(2, 9999)]); q = g("[give me a random number between 1 and {n}|random number from 1 to {n}|pick a number between 1 and {n}|choose a number between 1 and {n}|a random number up to {n}|say a random number between 1 and {n}]", n=n)
        v = R.randint(1, n); return q, f"SET A RND {num(n)} READ A", num(v), R.choice([f"I got {v}.", f"It is {v}!"])
    def op(a=None):
        while True:
            o = R.choice(["ADD", "ADD", "SUB", "MUL", "DIV"]); x = R.randrange(10 ** R.randint(1, 4 if o in ("ADD", "SUB") else 3)) if a is None else a; b = R.randrange(10 ** R.randint(1, 4 if o in ("ADD", "SUB") else 2))
            if o == "DIV" and b == 0: continue
            y = x + b if o == "ADD" else x - b if o == "SUB" else x * b if o == "MUL" else int(x / b)
            if abs(y) < 32768: return o, x, b, y
    W = {"ADD": "[+|+|+|plus]", "SUB": "[-|-|-|minus]", "MUL": "[*|*|x|times|multiplied by]", "DIV": "[/|/|divided by]"}; sp = R.choice([" ", " ", ""])
    def ex(o): w = g(W[o]); return (sp if len(w) == 1 else " ") + w + (sp if len(w) == 1 else " ")
    o, a, b, y = op(); t = f"{a}{ex(o)}{b}"; p = f"SET A {num(a)} {o} A {num(b)}"
    if k == "three" and y >= 0 and o != "DIV":
        o2, _, b2, y2 = op(y)
        if o2 in ("ADD", "SUB") or o == "MUL" and o2 == "MUL": t += f"{ex(o2)}{b2}"; p += f" {o2} A {num(b2)}"; y = y2
    if k == "show" and 0 <= y < 10000: return g("[show|display|put|write] [the result of |]{t} on [the 7 segment|the display|the 7 segment display|the leds]", t=t), p.replace(" A ", " LEDS " if KEY[-1].endswith("leds") else " SEG "), None, ok("the result is on " + ("the LEDs" if KEY[-1].endswith("leds") else "the display"))
    if o not in ("MUL",) and k == "two" and R.random() < .12: q = g({"ADD": "[add {a} and {b}|the sum of {a} and {b}|what is the sum of {a} and {b}]", "SUB": "[subtract {b} from {a}]", "DIV": "[divide {a} by {b}]"}[o], a=a, b=b)
    else: q = g("[what is {t}|what is {t}|how much is {t}|tell me {t}|how much does {t} make|give me the result of {t}|what is the result of {t}|can you compute {t}|do you know {t}|calculate {t}|compute {t}|{t}|{t} = |what's {t}|solve {t}]", t=t)
    return q, p + " READ A", num_r(y), R.choice([f"It is {y}.", f"The result is {y}.", f"{y}."])
def f_stop():
    if R.random() < .2: return g("[reset everything|turn everything off|clear everything|switch everything off|turn off everything|reset|stop everything and clear the screen]"), "STOP OFF LEDS OFF SEG CLS", None, ok("everything is off")
    if R.random() < .15: return g("[stop everything and |stop and |stop it and ][turn off all the leds|turn off the leds|clear the leds]"), "STOP OFF LEDS", None, ok("I stopped and the LEDs are off")
    return g("[stop|stop|stop|stop it|stop that|stop everything|stop the timer|stop counting|stop blinking|stop the blinking|stop the animation|stop the counter|stop all|stop the program|cancel|cancel the timer|stop the countdown|stop moving|freeze|enough|stop now|halt|please stop|stop please|make it stop|can you stop|could you stop|stop doing that|that is enough|ok stop|ok enough|no more|quit|abort|pause|stop the chaser|stop moving the {s}|kill the program|no more blinking|end the program]", s=R.choice(list(SH))), "STOP", None, R.choice(["Ok, I stopped.", "Done! Everything is stopped.", "I stopped."])
# explosions (etoile rouge, coeur d'etoile jaune) au hasard, un trou noir qui en efface, LED et afficheur affoles, jusqu'a « stop »
WAR = "CLS LOOP SET A RND n1 n2 SET B RND n8 DRAW n3 A B n4 n4 n4 ADD A n1 ADD B n1 DRAW n3 A B n2 n2 n6 SET A RND n1 n2 DRAW n1 A B n3 n3 n0 ADD LEDS RND n3 n2 n7 n6 n7 SET SEG RND n9 n9 n9 n9 TICK n1"
CHAT = [("[who are you|what is your name|what are you|tell me about yourself|introduce yourself|what's your name|your name|tell me your name|who are you exactly|who am i talking to|what do they call you|do you have a name]", ["I am Karl, a tiny language model living in an FPGA.", "My name is Karl. I live in a small FPGA board.", "I am Karl. I am very small, but I can program this board!"]),
    ("[hello|hi|hey|hello karl|hi karl|hey karl|good morning|good evening|hi there|yo|hello there|nice to meet you|hello my friend|good afternoon|hey you]", ["Hello! What can I do for you?", "Hi! Do you want to see a star?", "Hello, friend! How can I help you?"]),
    ("[how are you|how are you doing|are you ok|how do you feel|how is it going|are you happy|you ok]", ["I am happy today! And you?", "I feel great. My clock is ticking well!", "I am fine, thank you!"]),
    ("[thank you|thanks|thanks karl|thank you karl|good job|well done|you are great|nice work|perfect|cool|great|nice|awesome|very good|i love you|thanks a lot|many thanks|great job|that is good|wow|excellent|well done karl|that's nice]", ["You are welcome!", "I am happy to help!", "Thank you, friend!"]),
    ("[bye|goodbye|good night|see you|bye karl|see you later]", ["Goodbye! See you soon.", "Bye! Come back soon.", "Good night, friend!"]),
    ("[help|what can you do|how can you help me|what do you know|what can i ask you|help me|what are your commands|give me an example|what should i ask|what can you do for me|what are you able to do|what can i do here|what can i say|show me what you can do]", ["I can use the LEDs, the screen, the number display, the switches and the buttons. Try: when I press the button, draw a house.", "Ask me to blink a LED, draw a car, count down from 10 or compute 12 * 7!"]),
    ("[where do you live|where are you|what board are you on|what is your home|what hardware do you use]", ["I live in a Basys 3 board.", "I live inside a small FPGA. It is cozy here!"]),
    ("[who made you|who created you|who built you|who is your creator|who is your father]", ["A human made me, with some help from Claude."]),
    ("[how big are you|how many parameters do you have|what is your size|how many parameters|are you big]", ["I have 3.3 million parameters. That is tiny!"]),
    ("[how fast are you|how many tokens per second|what is your speed|are you fast]", ["I write about 13 tokens per second, but my programs run much faster."]),
    ("[are you alive|are you human|are you a robot|are you real|are you an ai|do you think]", ["I am only a tiny language model, but I have LEDs!", "I am a small AI made of logic gates."]),
    ("[i am bored|i'm bored|do something|do something fun|surprise me|show me something]", ["Ask me to make a led chaser or to draw a rocket!"]),
    ("[tell me a joke|say something funny|make me laugh|a joke please]", ["Why did the LED go to school? To get brighter!", "I have a joke about bits, but it is only half a byte."]),
    ("[how does it work|how do you work|explain how you work]", ["I write a small program, and a processor next to me runs it."]),
    ("[shall we play a game|let's play a game|do you want to play a game|play a game with me|can we play a game|i want to play a game|want to play a game|play a game|can you play a game|do you know any games|let's play]", ["Love to. How about Global Thermonuclear War? Or a nice game of chess?", "Shall we play a game? Global Thermonuclear War, or a nice game of chess?"]),      # WarGames (1983)
    ("[global thermonuclear war|let's play global thermonuclear war|thermonuclear war|i want to play global thermonuclear war|ok, global thermonuclear war|play global thermonuclear war|later. let's play global thermonuclear war|start a thermonuclear war|let's play thermonuclear war|i choose global thermonuclear war]", ["Fine.", "Fine. Say stop when you have had enough."], WAR),
    ("[let's play chess|a game of chess|play chess with me|can you play chess|do you play chess|chess|a nice game of chess]", ["A strange game. The only winning move is not to play."]),
    ("[hello joshua|hi joshua|joshua|is that you joshua]", ["Greetings, Professor Falken."])]
UNK = ("[open the door|play some music|what is the weather|send an email|turn on the tv|call my mom|what time is it|what day is it|buy some milk|take a picture|start the car|order a pizza|close the window|play a song|what is the capital of france|drive to the park|make some coffee|cook dinner|"
       "search the internet|turn on the oven|turn off the radio|open a file|show me a video|turn on the fan|turn on led 20|turn on LD16|turn off LD42|switch on led 99|toggle led 17|is switch 16 up|is SW20 on|read switch 31|translate hello in french|what is the meaning of life|who is the president|write a poem|"
       "print a page|play a sound|make a noise|turn on the heater|what is the temperature|connect to the wifi|read my email|write some python code|say hello in spanish|how far is the moon|what is the news|tell me the date|lock the door|open the garage|shutdown the computer|"
       "draw a dog|draw a cat|draw a horse|draw a person|draw a plane|draw a cow|draw a guitar|draw a map|draw an elephant|draw a dragon|draw my mother|draw a purple elephant|draw a train|show a cat on the screen|blink led 30|write hello on the screen|display a text]")
def f_chat(): q, a, *p = R.choice(CHAT); return g(q), p[0] if p else "", None, R.choice(a)
def f_unk():
    """Demandes hors de portee : phrases fixes, et tournures generees sur des sujets inconnus."""
    if R.random() < .6:
        T = "door window tv radio car fridge oven kitchen light|heater fan computer phone garage washing machine|coffee machine|toaster vacuum dishwasher alarm camera printer".replace(" light|", "|").replace(" machine|", "|").replace("|", " ").split(); P = "mom dad friend boss dog cat brother sister neighbor teacher".split()
        D = "dog cat horse person plane cow guitar dragon elephant spider monkey truck airplane cake pizza bridge clock book chair table lion fish bird train unicorn spaceship bottle hand shoe".split(); F = "pizza sandwich coffee tea cake milk bread soup salad beer burger juice".split(); A = "france spain china brazil egypt india canada mexico peru norway the moon mars".split(" ")
        q = R.choice(["[turn on|turn off|open|close|start|switch on|switch off|lock|fix|clean] the {t}", "[draw|show me|draw me|paint] [a|the] {d}[|| on the screen]", "[call|text|email|write to] my {p}", "[make|order|buy|cook|bring|get] me [a|some] {f}", "[what is|tell me] the [capital|population|president|weather|flag color|biggest city|king] of {a}",
            "[how old|how tall|how far|how big|how heavy] is [the {t}|my {p}|a {d}|{a}]", "[why|when|where|who] [is|was|did|does] [the {t}|my {p}|a {d}|{a}]", "what is the [weather|temperature|time|date|news|score|price of a {f}|traffic|best movie|biggest animal|best {f}]", "[write|tell me|read|sing|translate] a [poem|song|letter|book|joke in french|recipe|message]",
            "[can you|do you know how to] [drive a car|cook|dance|sing|swim|fly|speak french|play music|read a book|run|eat {f}|see me|hear me]", "turn [on|off] [led|LD|light] {n}", "play [some jazz|some rock|a movie|football|the piano|music]", "[go to|drive to|fly to|take me to] {a}", "is the {t} [on|off|open|closed]"])
        n = R.randint(16, 99); return g(q, t=R.choice(T), p=R.choice(P), d=R.choice(D), f=R.choice(F), a=R.choice(A), n=n), "", None, R.choice(["Sorry, I can not do that.", "I do not know how to do that.", "Sorry, I am too small to do that."])
    return g(UNK), "", None, R.choice(["Sorry, I can not do that.", "I do not know how to do that.", "Sorry, I am too small to do that."])
def follow():
    """Deux echanges lies : « it » renvoie au premier."""
    k = pick(onoff=45, blink=20, color=20, more=15)
    if k in ("onoff", "blink"):
        x, l, n = leds(); L, one = idx(l), len(l) == 1; it = "it" if one else "them"; be = "is" if one else "are"; on = R.random() < .6
        a = (g("[turn on {x}|switch on {x}|turn {x} on|light {x}]" if on else "[turn off {x}|switch off {x}|turn {x} off]", x=x), f"{'ON' if on else 'OFF'} LED {L}", None, ok(f"{n} {be} {'on' if on else 'off'}"))
        if k == "blink": t, w, e = period(); return [a, (g("[|now |and now |ok now ][blink {i}|make {i} blink|blink {i} {t}|make {i} blink {t}]", i=it, t=t), f"LOOP TOG LED {L} " + (w if KEY[-1].endswith("{t}") else "TICK n5"), None, ok(f"{n} blink{'s' if one else ''} {e if KEY[-1].endswith('{t}') else 'now'}"))]
        o, s, w = R.choice([("OFF", "off", "[turn {i} off|turn {i} off again|switch {i} off|turn off]"), ("ON", "on", "[turn {i} on|turn {i} on again|switch {i} on]")] if R.random() < .3 else [("OFF", "off", "[turn {i} off|turn {i} off again|switch {i} off|turn {i} back off]")] if on else [("ON", "on", "[turn {i} on|turn {i} on again|switch {i} on|turn {i} back on]")])
        return [a, (g("[|now |and now |ok now |please ]" + w, i=it), f"{o} LED {L}", None, ok(f"{n} {be} {s}"))]
    s = R.choice(list(SH)); c = R.choice(PC); d = R.choice([q for q in PC if q != c]); a = (g(DRAW, x=f"a {c} {s}"), "CLS " + dr(s, 4, 2, 8, 8, c), None, ok(f"I drew a {c} {s}"))
    if k == "color": return [a, (g("[|now |and now |ok now ][make it {d}|in {d}|change it to {d}|paint it {d}|the same in {d}]", d=colw(d)), "CLS " + dr(s, 4, 2, 8, 8, d), None, ok(f"I drew a {d} {s}"))]
    q, w = R.choice([("smaller", 4), ("bigger", 12)]); return [a, (g("[|now |and now |ok now ][make it {q}|{q}|a {q} one]", q=q), "CLS " + dr(s, (16 - w) // 2, (12 - w) // 2, w, w, c), None, ok(f"the {s} is {q}"))]
# ---------------------------------------------------------------- v2.1 : cibles et tournures en plus (par-dessus les fonctions ci-dessus), briques composables, paires voisines
SEGS = "[the 7 segment|the 7 segment|the seven segment|the 7 segment display|the 7-segment display|the 7seg|the seven segment display|the display|the display|the number display]"
CNT = "[the number|the counter|the 7 segment|the display|the number on the display|the 7 segment number|the count]"
_leds, _secs, _period, _simple = leds, secs, period, simple
def leds(many=True):
    u = R.random() if many else 1; nm = lambda l: joinl([f"LD{i}" for i in l])
    if u < .05: n = R.randint(2, 8); return g("[the last|last] {n} leds", n=say(n)), list(range(16 - n, 16)), f"the last {n} LEDs"
    if u < .08: i = R.randrange(16); return g("[all the leds|every led|all leds|all the lights] [except|but|except for] {x}", x=led1(i)), [j for j in range(16) if j != i], f"all the LEDs except LD{i}"
    if u < .14: a = R.randrange(13); b = R.randint(a + 2, min(15, a + 7)); return g("[leds {a}-{b}|LD{a} through LD{b}|LD{a} to LD{b}|from led {a} to led {b}|led {a} to {b}|led {a} to led {b}|leds from {a} to {b}|leds {a} up to {b}]", a=a, b=b), list(range(a, b + 1)), f"LD{a} to LD{b}"
    if u < .24:
        l = R.sample(range(16), R.choice([2, 3, 3, 4, 5])); s = [str(i) for i in l]
        if len(l) == 2: return g("[both {a} and {b}|{a} and also {b}|{a} plus {b}|{a} as well as {b}|{a} together with {b}]", a=led1(l[0]), b=led1(l[1])), l, nm(l)
        return g("[leds|LEDs|the leds|led|lights|LD] [{h} and {t}|{h}, and {t}|{k} and {t}|{k} {t}|{h}, {t}]", h=", ".join(s[:-1]), k=" ".join(s[:-1]), t=s[-1]), l, nm(l)
    return _leds(many)
ALL = ALL[:-1] + "|all sixteen leds|every single led|the whole led bar|all of the leds|each led|all of them]"
def secs(lo=1):
    u = R.random()
    if u < .07: t, s = R.choice([("[half a minute|30 seconds]", 30), ("[a minute and a half|one and a half minutes|90 seconds]", 90), ("[an hour|one hour|1 hour]", 3600), ("[half an hour|30 minutes]", 1800), ("[a quarter of an hour|15 minutes]", 900), ("[two minutes|2 min]", 120)]); return g(t), f"WAIT {num(s)}", f"{s} s"
    if u < .14: n = R.choice([3, 4, 6, 7, 8, 10, 15, 20, 25]); return g("[{m} ms|{m} milliseconds|{s} seconds|{s} s]", m=100 * n, s=f"{n / 10:g}"), f"TICK {num(n)}", f"{n / 10:g} s"
    return _secs(lo)
def period():
    u = R.random()
    if u < .05: n = R.choice([3, 4, 6, 7, 8, 15, 20]); return g("[every {m} ms|every {m} milliseconds|every {s} seconds|each {s} seconds]", m=100 * n, s=f"{n / 10:g}"), f"TICK {num(n)}", f"every {n / 10:g} s"
    if u < .09: t, s = R.choice([("[every hour|once an hour|once per hour]", 3600), ("[every half minute|twice a minute|every 30 s]", 30), ("[every other second|every two seconds|every couple of seconds]", 2), ("[every five minutes|every 5 min]", 300)]); return g(t), f"WAIT {num(s)}", f"every {s} s"
    return _period()
_BW = {0: "center|middle|centre|central", 1: "up|up|top|upper", 2: "left", 3: "right", 4: "down|down|bottom|lower"}
def btn():
    b = R.choice([0, 0, 1, 2, 3, 4])
    if b == 0 and R.random() < .55: return g("[the button|a button|the button|the push button]"), 0, "the center button"
    return g("[the {b} button|the {b} button|the {b} button|button {b}|the button {b}|the {b} push button]", b=g("[" + _BW[b] + "]")), b, f"the {BTN[b]} button"
ON2 = "[{x} on please|{x}: on|{x} = on|{x} on now|i need {x} on|i need {x} lit|i want {x} on|i want {x} lit|make sure {x} is on|{x} has to be on|{x} needs to be on|power up {x}|{x} is off, turn it on|have {x} on|{x} lit please|on with {x}|give me light on {x}|can {x} be on|keep {x} on|i'd like to have {x} on|{x} please|we need {x} on|go ahead and turn on {x}|would you mind turning on {x}|how about turning {x} on]"
OFF2 = "[{x} off please|{x}: off|{x} = off|{x} off now|i need {x} off|i want {x} off|make sure {x} is off|{x} has to be off|{x} needs to be off|shut down {x}|shut {x} down|no light on {x}|no more light on {x}|i do not want {x} on|i don't want {x} on|{x} is on, turn it off|off with {x}|can {x} be off|{x} dark please|keep {x} off|i'd like to have {x} off|we need {x} off|go ahead and turn off {x}|would you mind turning off {x}|how about turning {x} off|{x} can go off]"
TOG2 = "[flip the state of {x}|invert the state of {x}|{x}: toggle|toggle the state of {x}|put {x} in the other state|{x} to the opposite state|i want {x} toggled]"
def simple(deep=True):
    u = R.random()
    if u < .10:
        k = pick(on=5, off=4, tog=1)
        if R.random() < .22: x, P, n, be = g(ALL), "LEDS", "all the LEDs", "are"
        else: x, l, n = leds(); P = "LED " + idx(l); be = "is" if len(l) == 1 else "are"
        o, q, s = {"on": ("ON", ON2, f"{n} {be} on"), "off": ("OFF", OFF2, f"{n} {be} off"), "tog": ("TOG", TOG2, f"{n} {'has' if be == 'is' else 'have'} changed")}[k]; return g(q, x=x), f"{o} {P}", s
    if u < .15:
        n = R.choice([R.randrange(10), R.randrange(100), R.randrange(1000), R.randrange(10000), 0, 100, 1000])
        return g("[show {n}|{s}: {n}|{n} on the display please|the number [should be|must be|is] {n}|the counter [should be|must be] {n}|counter = {n}|number = {n}|i want the display to [show|say] {n}|i want to see {n} on {s}|let me see {n} on {s}|can you put {n} on {s}|make {s} show {n}|{s} should show {n}|reset the counter to {n}|change the number to {n}|show me the number {n}|give me {n} on {s}|the display says {n}]", n=say(n), s=g(SEGS)), f"SET SEG {num(n)}", f"the display shows {n}"
    if u < .21:
        o = pick(ADD=30, SUB=30, MUL=22, DIV=18); c = g(CNT)
        if o in ("ADD", "SUB"):
            n = R.choice([1, 1, 2, 3, 5, 10, 25, 50, 100, R.randint(2, 999)]); return g("[bump {c} by {n}|raise {c} by {n}|{c} goes up by {n}|plus {n} on {c}|{c} plus {n}|make {c} {n} bigger|{n} more on {c}|{c} gains {n}|put {n} more on {c}]" if o == "ADD" else "[lower {c} by {n}|take {n} away from {c}|take {n} off {c}|{c} goes down by {n}|minus {n} on {c}|{c} minus {n}|reduce {c} by {n}|{c} loses {n}|{n} less on {c}]", c=c, n=say(n)), f"{o} SEG {num(n)}", f"the number goes {'up' if o == 'ADD' else 'down'} by {n}"
        n = R.choice([2, 2, 2, 3, 3, 4, 5, 10, R.randint(2, 20)]); T = "[multiply {c} by {n}|{c} times {n}|make {c} {n} times bigger]" if o == "MUL" else "[divide {c} by {n}|make {c} {n} times smaller|{c} divided by {n}]"
        if n == 2 and R.random() < .6: T = "[double {c}|make {c} twice as big|{c} times two]" if o == "MUL" else "[halve {c}|cut {c} in half|divide {c} in two]"
        if n == 3 and R.random() < .5 and o == "MUL": T = "[triple {c}]"
        return g(T, c=c, n=say(n)), f"{o} SEG {num(n)}", f"the number is {'multiplied' if o == 'MUL' else 'divided'} by {n}"
    if u < .23: return g("[blank {s}|switch {s} off|turn {s} off|{s} off|shut off {s}|i do not need {s}, turn it off|remove the number|no more number|make the number disappear|hide {s}|get rid of the number|no number please]", s=g(SEGS)), "OFF SEG", "the number is gone"
    if u < .26:
        n = R.choice([1, 3, 7, 15, 255, 1000, R.randint(1, 9999)]); o = pick(SET=50, ADD=25, SUB=25)
        if o == "SET": return g("[put {n} on the leds|set the led [bus|value] to {n}|set the leds to {n}|write {n} on the leds|show {n} [in binary |]on the leds|the led value should be {n}|leds = {n}|display {n} on the leds]", n=n), f"SET LEDS {num(n)}", f"the LEDs show {n}"
        return g("[add {n} to [the leds|the led value|the led bus]|increment the led value by {n}|increase the led value by {n}]" if o == "ADD" else "[subtract {n} from [the leds|the led value|the led bus]|decrement the led value by {n}|decrease the led value by {n}]", n=n), f"{o} LEDS {num(n)}", f"the LED value goes {'up' if o == 'ADD' else 'down'} by {n}"
    if u < .28: return g("[blank the screen|nothing on the screen|remove [the drawing|the picture]|delete [the drawing|the picture|what is on the screen]|erase everything on the screen|clear everything on the screen|wipe everything on the screen|i want an empty screen|make the screen black|get rid of [the drawing|the picture]|clear the vga screen|no more drawing|the screen should be empty|take the drawing away]"), "CLS", "the screen is empty"
    if u < .30: c = R.choice(PC); return g("[{c} background|a {c} background|i want the screen all {c}|the whole screen in {c}|make the whole screen {c}|paint everything {c}|color the screen {c}|turn the screen {c}|{c} screen|i want a {c} screen|cover the screen in {c}]", c=colw(c)), dr("square", 0, 0, 16, 16, c), f"the screen is {c}"
    if u < .31: o = R.choice(["ROL", "ROR"]); return g("[move|shift|rotate|push] [the leds|the led pattern|the lights] [one step|one position|by one|once] [to the |]" + ("left" if o == "ROL" else "right")), o + " LEDS", f"the LEDs moved {'left' if o == 'ROL' else 'right'}"
    return _simple(deep)

# briques : une action qui peut durer, une suite d'actions, un evenement ; f_prog les assemble
def unit(deep=False):
    k = pick(simple=62, ledfor=12, blinkn=10, countdown=6, seq=10)
    if k == "simple": return simple(deep)
    if k == "seq": a, b = simple(False), simple(False); t, w, e = secs(); return a[0] + g("[, wait {t}, then |, wait {t} and | then {t} later | and {t} later | and after {t} |, then after {t} ]", t=t) + b[0], f"{a[1]} {w} {b[1]}", f"{a[2]}, then {b[2]}"
    if k == "countdown": z = R.choice([3, 5, 5, 10, 10, 20, R.randint(2, 60)]); return g("[count down from {z}|start a countdown from {z}|do a {z} second countdown|start a timer of {z} seconds]", z=z), f"SET SEG {num(z)} REP {num(z)} WAIT n1 SUB SEG n1 END", f"I count down from {z}"
    x, l, n = leds(); L = idx(l); s = "s" if len(l) == 1 else ""
    if k == "ledfor": t, w, e = secs(); return g("[turn on {x} for {t}|light {x} for {t}|switch {x} on for {t}|keep {x} on for {t}|{x} on for {t}|turn {x} on for {t}|light up {x} for {t}|give me {t} of light on {x}]", x=x, t=t), f"ON LED {L} {w} OFF LED {L}", f"{n} light{s} up for {e}"
    z = R.choice([2, 3, 3, 5, 10]); return g("[blink {x} {z} times|flash {x} {z} times|make {x} blink {z} times|make {x} flash {z} times]", x=x, z=say(z)), f"REP {num(z)} ON LED {L} TICK n5 OFF LED {L} TICK n5 END", f"{n} blink{s} {z} times"
def body(lo=1):
    """-> (texte, programme, constat, nombre de briques)"""
    n = R.choices([1, 2, 3], [52, 36, 12])[0] if lo == 1 else R.choices([2, 3], [75, 25])[0]; u = [unit(n == 1) for _ in range(n)]; q = u[0][0]
    for x in u[1:]: q += g("[ and | and | then | and then |, then |, | and also |, and | and after that | plus ]") + x[0]
    return q, " ".join(x[1] for x in u), joinl([x[2] for x in u]), n
def event():
    """-> (proposition, condition, nom, nom du bouton ou None)"""
    k = pick(btn=55, sw=28, seg=17)
    if k == "btn": t, b, n = btn(); return g("[[when|when|whenever|each time|every time|if|as soon as|once] [i press {b}|i press {b}|{b} is pressed|i push {b}|i hit {b}|i click {b}|{b} gets pressed|i tap {b}|you see {b} pressed]|on [each|every|a] press of {b}|at each press of {b}]", b=t), f"BTN n{b}", n, t
    if k == "sw":
        i = R.randrange(16); up = R.random() < .7
        return g("[when|when|whenever|each time|every time|as soon as|once] {s} " + ("[goes up|is turned on|is switched on|goes high|turns on|flips up|is flipped up|gets switched on]" if up else "[goes down|is turned off|goes low|is switched off|turns off|flips down|is flipped down]"), s=sw1(i)), f"SW n{i}" + ("" if up else " EQ n0"), f"SW{i}", None
    n = R.choice([5, 10, 20, 50, 100, R.randint(1, 300)]); o, w = R.choice([("EQ", "[reaches|gets to|hits|is|equals|is equal to|shows]"), ("GT", "[is above|goes above|is over|exceeds|is greater than|is more than|gets bigger than]"), ("LT", "[is below|drops below|goes under|is less than|is smaller than|falls below]")])
    return g("[when|as soon as|once|if|whenever] [the number|the counter|the display|the 7 segment] " + w + " {n}", n=n), f"SEG {o} {num(n)}", "the number", None
def f_prog():
    k = pick(now=20, delay=12, every=14, when=34, times=8, after=12)
    if k == "now": q, p, s, n = body(2); return q, p, None, ok(s if R.random() < .6 else "everything is done")
    q, p, s, n = body()
    if k == "delay":
        t, w, e = secs(); u = R.random()
        q = g("[in|after] {t}[ |, ]", t=t) + q if u < .35 else g("[wait {t}|wait for {t}|wait {t} first|first wait {t}][, then | then | and | and then |, ]", t=t) + q if u < .6 else g("{t} from now[ |, ]", t=t) + q if u < .68 or n > 1 else q + g(" [in {t}|after {t}|{t} from now|but only in {t}|but wait {t} first]", t=t)
        return q, f"{w} {p}", None, R.choice([f"Ok, in {e}.", f"I will do it in {e}."])
    if k == "every":
        t, w, e = period(); u = R.random()
        q = t + g("[, | | do this: |: |, please ]") + q if u < .55 or n > 1 else g("[repeat {t}: |keep doing this {t}: |do this {t}: |again and again, {t}: ]", t=t) + q if u < .7 else q + g("[ |, ]") + t
        return q, f"LOOP {p} {w}", None, R.choice([f"Ok, {e}.", f"Done! I do it {e}.", f"I will do it {e}."])
    if k == "when":
        c, C, name, b = event()
        while C.startswith("SW") and re.match(r"(ON|OFF) LED", p): q, p, s, n = body()         # « quand SW est en haut, allume » reste un niveau (f_react)
        u = R.random()
        q = g("[press {b} to |pressing {b} should |{b} should |use {b} to |{b} press: |{b}: |a press on {b} should |i press {b}, you ]", b=b) + q if b and u < .22 else c + g("[, | | then |, then ]") + q if u < .75 or n > 1 else q + " " + c
        return q, f"LOOP WHEN {C} {p}", None, R.choice([f"Ok, I watch {name}.", f"Done! I am watching {name}."])
    if k == "times":
        z = R.choice([2, 3, 4, 5, 10, R.randint(2, 60)]); t, w, e = period()
        q = g("[repeat {z} times {t}: {a}|do this {z} times, {t}: {a}|{z} times, {t}: {a}|{t}, {z} times in total: {a}]" if n > 1 else "[{a} {z} times, {t}|{a} {z} times {t}|{a} {t}, {z} times|{t} {a}, {z} times|repeat {z} times {t}: {a}|{a}, {z} times, {t}|do this {z} times, {t}: {a}]", a=q, z=say(z), t=t)
        return q, f"REP {num(z)} {p} {w} END", None, ok(f"{z} times, {e}")
    z = R.choice([3, 5, 10, 10, 20, 30, 60, R.randint(2, 99)]); P = f"SET SEG {num(z)} REP {num(z)} WAIT n1 SUB SEG n1 END "
    if R.random() < .25: x, l, m = leds(); q, p = g("[blink {x}|make {x} blink|flash {x}]", x=x), f"LOOP TOG LED {idx(l)} TICK n5"
    return g("[count down from {z}|start a countdown from {z}|countdown from {z}|start a timer of {z} seconds|set a timer for {z} seconds|timer of {z} seconds|do a {z} second countdown|{z} second countdown]", z=z) + g("[ and then | then | and |, then | and at the end | and when it is done |, when it is done |, and when it reaches 0 |, when it is over | and after that ]") + q, P + p, None, ok(f"the countdown starts at {z}")

def f_pair():
    """Deux demandes voisines a la suite : meme tournure, un seul mot change le programme."""
    k = pick(clear=22, target=14, forin=14, mathop=12, timesevery=8, count=8, btnsw=10, onetwo=6, ask=6); E = []; O = lambda C: [(g(q, **kw), p, None, r) for (q, p, r), kw in C]
    if k == "clear":
        T = {"scr": ("[the screen|the vga|the monitor|the picture|the drawing|everything on the screen|the whole screen]", "CLS", "the screen is empty"), "led": ("[the leds|all the leds|the lights|all leds|every led|everything on the leds]", "OFF LEDS", "all the LEDs are off"),
             "seg": ("[the display|the 7 segment|the number|the counter|the seven segment display|the 7 segment display]", "OFF SEG", "the number is gone"), "all": ("[everything|it all|the whole board]", "STOP OFF LEDS OFF SEG CLS", "everything is off")}
        v = g("[clear|erase|wipe|turn off|switch off|blank|kill|get rid of|shut off]")
        for t in R.sample(list(T), 2): x, p, s = T[t]; E.append((v + " " + g(x), p, None, ok(s)))
    elif k == "target":
        n = R.randrange(16) if R.random() < .6 else R.randint(16, 999); o = R.choice(["show", "ADD", "SUB"]); v = g("[show|put|display|write]")
        if o == "show": C = [(f"{v} {n} on the leds", f"SET LEDS {num(n)}", f"the LEDs show {n}"), (v + g(" {n} on [the display|the 7 segment|the seven segment]", n=n), f"SET SEG {num(n)}", f"the display shows {n}")] + ([(g("[turn on|light|switch on] led {n}", n=n), f"ON LED n{n}", f"LD{n} is on")] if n < 16 else [])
        else: w = R.choice(["add {n} to {x}", "increase {x} by {n}", "{x} plus {n}"] if o == "ADD" else ["subtract {n} from {x}", "decrease {x} by {n}", "{x} minus {n}"]); C = [(g(w, n=n, x=g("[the leds|the led value|the led bus]")), f"{o} LEDS {num(n)}", f"the LED value goes {'up' if o == 'ADD' else 'down'} by {n}"), (g(w, n=n, x=g("[the counter|the number|the display]")), f"{o} SEG {num(n)}", f"the number goes {'up' if o == 'ADD' else 'down'} by {n}")]
        E = [(q, p, None, ok(s)) for q, p, s in R.sample(C, 2)]
    elif k == "forin":
        x, l, n = leds(); L = idx(l); t, w, e = secs(); one = len(l) == 1; be = "is" if one else "are"
        C = [("[turn on {x} for {t}|light {x} for {t}|{x} on for {t}]", f"ON LED {L} {w} OFF LED {L}", ok(f"{n} {be} on for {e}")), ("[turn on {x} in {t}|light {x} in {t}|{x} on in {t}|turn on {x} after {t}]", f"{w} ON LED {L}", f"Ok, in {e}."), ("[turn off {x} in {t}|turn off {x} after {t}|{x} off in {t}]", f"{w} OFF LED {L}", f"Ok, in {e}.")]
        if t[0].isdigit(): C.append(("[toggle {x} every {t}|blink {x} every {t}]", f"LOOP TOG LED {L} {w}", ok(f"{n} blink{'s' if one else ''} every {e}")))
        E = [(g(q, x=x, t=t), p, None, r) for q, p, r in R.sample(C, 2)]
    elif k == "mathop":
        a = R.randint(2, 300); b = R.randint(1, 99); F = {"ADD": ("[add {a} and {b}|{a} plus {b}|what is {a} + {b}]", a + b), "SUB": ("[subtract {b} from {a}|{a} minus {b}|what is {a} - {b}]", a - b), "MUL": ("[multiply {a} by {b}|{a} times {b}|what is {a} * {b}]", a * b), "DIV": ("[divide {a} by {b}|{a} divided by {b}|what is {a} / {b}]", a // b)}
        for o in R.sample(list(F), 2): t, y = F[o]; E.append((g(t, a=a, b=b), f"SET A {num(a)} {o} A {num(b)} READ A", num_r(y), f"It is {y}."))
    elif k == "timesevery":
        x, l, n = leds(); L = idx(l); z = R.randint(2, 10); s = "s" if len(l) == 1 else ""; v = g("[blink|flash]")
        E = [(f"{v} {x} {z} times", f"REP {num(z)} ON LED {L} TICK n5 OFF LED {L} TICK n5 END", None, ok(f"{n} blink{s} {z} times")), (f"{v} {x} every {z} seconds", f"LOOP TOG LED {L} WAIT {num(z)}", None, ok(f"{n} blink{s} every {z} s"))]; R.shuffle(E)
    elif k == "count":
        z = R.randint(2, 99); C = [("count to {z}", f"SET SEG n0 LOOP WAIT n1 IF SEG LT {num(z)} ADD SEG n1 END", f"I count to {z}"), ("[count down from {z}|countdown from {z}]", f"SET SEG {num(z)} REP {num(z)} WAIT n1 SUB SEG n1 END", f"the countdown starts at {z}"), ("[count from {z}|count up from {z}]", f"SET SEG {num(z)} LOOP WAIT n1 ADD SEG n1", f"I am counting from {z}"), ("[show {z}|display {z}]", f"SET SEG {num(z)}", f"the display shows {z}")]
        E = [(g(q, z=z), p, None, ok(s)) for q, p, s in R.sample(C, 2)]
    elif k == "btnsw":
        i = R.randrange(5); v = R.randrange(2); B = g("the [" + _BW[i] + "] button"); a = simple(False)
        while re.match(r"(ON|OFF) LED", a[1]): a = simple(False)
        C = [(g("[when|each time|whenever] [i press {b}|{b} is pressed][, | ]", b=B) + a[0], f"LOOP WHEN BTN n{i} {a[1]}", None, f"Ok, I watch the {BTN[i]} button."), (g("[when|each time|whenever] [switch {i}|SW{i}|sw {i}] [goes up|is turned on][, | ]", i=i) + a[0], f"LOOP WHEN SW n{i} {a[1]}", None, f"Ok, I watch SW{i}."),
             (g("is {b} pressed", b=B), f"READ BTN n{i}", num(v), f"{'Yes' if v else 'No'}, the {BTN[i]} button is {'' if v else 'not '}pressed."), (g("is [switch {i}|SW{i}|sw {i}] [up|on]", i=i), f"READ SW n{i}", num(v), f"{'Yes' if v else 'No'}, SW{i} is {'up' if v else 'down'}.")]
        E = R.sample(C[:2], 2) if R.random() < .5 else R.sample(C[2:], 2)
    elif k == "onetwo":
        a, b = R.sample(list(SH), 2); c, d = R.choice(PC), R.choice(PC); v = g("[draw|show|draw me|paint]")
        E = [(f"{v} a {colw(c)} {a}", "CLS " + dr(a, 4, 2, 8, 8, c), None, ok(f"I drew a {c} {a}")), (v + g(" a {c} {a} [and|next to|beside|with] a {d} {b}", a=a, b=b, c=colw(c), d=colw(d)), "CLS " + dr(a, 1, 3, 6, 6, c) + " " + dr(b, 9, 3, 6, 6, d), None, ok(f"I drew a {c} {a} and a {d} {b}"))]; R.shuffle(E)
    else:
        i = R.randrange(16); v = R.randrange(2); L = g("[led {i}|LD{i}]", i=i); S = g("[switch {i}|SW{i}]", i=i)
        E = R.sample([(f"is {L} on", f"READ LED n{i}", num(v), f"{'Yes' if v else 'No'}, LD{i} is {'on' if v else 'off'}."), (f"{L} on", f"ON LED n{i}", None, ok(f"LD{i} is on")), (f"is {S} on", f"READ SW n{i}", num(v), f"{'Yes' if v else 'No'}, SW{i} is {'up' if v else 'down'}."), (f"{L} off", f"OFF LED n{i}", None, ok(f"LD{i} is off"))], 2)
    return E

# tournures en plus pour les familles existantes
_f_read, _f_math, _f_stop, _f_blink, _f_count, _f_anim, _f_react = f_read, f_math, f_stop, f_blink, f_count, f_anim, f_react
def f_read():
    if R.random() > .28: return _f_read()
    k = pick(sw=30, led=14, btn=10, sws=16, swn=6, leds=8, ledn=4, seg=7, time=5)
    if k in ("sw", "led"):
        i = R.randrange(16); v = R.randrange(2); S = k == "sw"; N, x, up, dn = ("SW", sw1(i), "up", "down") if S else ("LD", led1(i), "on", "off")
        q, pol = R.choice([("{x} " + ("[up|on|high]" if S else "[on|lit]") + "?", 1), ("{x} " + ("[down|off|low]" if S else "off") + "?", 0), ("is {x} " + ("[high|set|up at the moment|on at the moment|currently up|currently on|up or not]" if S else "[lit|on at the moment|currently on|shining|lit up]"), 1), ("is {x} " + ("[low|down at the moment|currently down]" if S else "[dark|off at the moment|currently off]"), 0),
            ("[tell me whether {x} is {w}|could you check if {x} is {w}|i wonder if {x} is {w}|let me know if {x} is {w}|is it true that {x} is {w}]", 1), ("[could you check {x}|look at {x}|what's the state of {x}|what is {x} doing|{x} status|{x}?|how about {x}|what's up with {x}|is {x} " + ("up or down]" if S else "on or off]"), None)])
        rep = f"{N}{i} is {up if v else dn}."; return g(q, x=x, w=up), f"READ {'SW' if S else 'LED'} n{i}", num(v), rep if pol is None else f"{'Yes' if v == pol else 'No'}, " + rep
    if k == "btn": t, b, n = btn(); v = R.randrange(2); return g("[is {b} down|is {b} being pressed|am i pressing {b}|is {b} pushed|{b} pressed?|is {b} pressed right now|do you see {b} pressed|is someone pressing {b}]", b=t), f"READ BTN n{b}", num(v), f"{'Yes' if v else 'No'}, {n} is {'' if v else 'not '}pressed."
    if k == "seg": n = R.randrange(10 ** R.randint(1, 4)); return g("[what number is displayed|what does [the display|the 7 segment] say|what's on the display|what's the counter at|what is the current number|tell me what [the display|the 7 segment] shows|what value is on the display|what is the count|what number do we have|current number?|what number is showing]"), "READ SEG", num(n), f"The number is {n}."
    if k == "time": n = R.randrange(10 ** R.randint(1, 5)) % 32000; return g("[what's your uptime|how long have you been awake|how long have you been up|how many seconds since you started|for how long have you been on|how long since you started|how long are you running|how many seconds have you been on]"), "READ TIME", num(n), f"I have been awake for {n} seconds."
    l = sorted(R.sample(range(16), R.choices([0, 1, 2, 3, 4, R.randint(5, 16)], [10, 22, 22, 18, 12, 16])[0])); S = k in ("sws", "swn"); N, w, on, D, pl = ("SW", "switch", "up", "SWS", "switches") if S else ("LD", "LED", "on", "LEDS", "LEDs")
    if k in ("swn", "ledn"): return g("[how many switches are [up|on] right now|number of switches that are [up|on]|how many switches do i have [up|on]|how many of the switches are [up|on]]" if S else "[how many leds are [on|lit] right now|how many lights are on|number of leds that are on|how many of the leds are on]"), f"READ {D}", idx(l), f"{len(l)} {w if len(l) == 1 else pl} {'is' if len(l) == 1 else 'are'} {on}."
    q = g("[what switches are up at the moment|which switches are on right now|any switch [up|on]?|what is the value of the switches|are any switches [up|on]|which of the switches are [up|on]|switches?|tell me the switches that are [up|on]|what do the switches look like]" if S else "[what leds are on right now|which lights are lit|are any leds on|any led on?|which of the leds are on|leds?|tell me the leds that are on]")
    return q, f"READ {D}", idx(l), f"No {w} is {on}." if not l else f"All the {pl} are {on}." if len(l) == 16 else f"{joinl([f'{N}{i}' for i in l])} {'is' if len(l) == 1 else 'are'} {on}."
def f_math():
    if R.random() > .22: return _f_math()
    k = pick(words=25, named=38, half=10, dbl=12, sq=8, rnd=7); W = lambda v: NUM[v] if v < 16 else str(v); ans = lambda q, p, y: (q, p + " READ A", num_r(y), R.choice([f"It is {y}.", f"The result is {y}.", f"{y}."]))
    if k == "rnd":
        u = R.random(); n = 6 if u < .25 else 2 if u < .4 else R.choice([10, 20, 100, 1000, R.randint(2, 999)]); v = R.randint(1, n)
        q = g("[throw a die|roll one die|roll a dice for me|throw the die|a dice roll please]") if u < .25 else g("[toss a coin for me|coin flip|flip a coin for me|a coin toss please]") if u < .4 else g("[give me a number between 1 and {n}|random number up to {n}|a number from 1 to {n}|i need a random number between 1 and {n}|think of a number between 1 and {n}|any number from 1 to {n}]", n=n)
        return q, f"SET A RND {num(n)} READ A", num(v), ("Heads!" if v == 1 else "Tails!") if n == 2 and .25 <= u < .4 else R.choice([f"I got {v}.", f"It is {v}!"])
    if k == "half": a = R.randrange(1000); return ans(g("[half of {a}|what is half of {a}|what's half of {a}|the half of {a}|{a} divided in two|{a} cut in half]", a=a), f"SET A {num(a)} DIV A n2", a // 2)
    if k == "dbl":
        a = R.randrange(1000)
        if R.random() < .25: return ans(g("[triple {a}|three times {a}|what is three times {a}]", a=a), f"SET A {num(a)} MUL A n3", 3 * a)
        return ans(g("[double {a}|the double of {a}|twice {a}|what is twice {a}|what is the double of {a}|two times {a}|how much is twice {a}]", a=a), f"SET A {num(a)} MUL A n2", 2 * a)
    if k == "sq": a = R.randrange(150); return ans(g("[{a} squared|the square of {a}|what is {a} squared|square {a}|what is the square of {a}]", a=a), f"SET A {num(a)} MUL A {num(a)}", a * a)
    o = R.choice(["ADD", "ADD", "SUB", "MUL", "DIV"])
    if k == "words": a, b = R.randrange(16), R.randrange(1, 16); t = g("[what is |what's |how much is ||tell me |compute ]{a} " + {"ADD": "[plus|and]", "SUB": "minus", "MUL": "[times|multiplied by]", "DIV": "divided by"}[o] + " {b}", a=NUM[a], b=NUM[b])
    else:
        a, b = R.randrange(300 if o == "MUL" else 2000), R.randint(1, 99)
        t = g({"ADD": "[add {a} to {b}|{a} and {b} together|what do {a} and {b} make|sum {a} and {b}|what is the total of {a} and {b}|{a} added to {b}]", "SUB": "[take {b} away from {a}|{a} take away {b}|what is {a} take away {b}|remove {b} from {a}|subtract {b} from {a}|{a} less {b}]",
               "MUL": "[multiply {a} by {b}|the product of {a} and {b}|what is the product of {a} and {b}|{a} multiplied by {b}|what is {a} by {b}]", "DIV": "[divide {a} by {b}|{a} over {b}|what is {a} over {b}|what is {a} divided by {b}|split {a} in {b}]"}[o], a=a, b=b)
    return ans(t, f"SET A {num(a)} {o} A {num(b)}", a + b if o == "ADD" else a - b if o == "SUB" else a * b if o == "MUL" else a // b)
def f_stop():
    if R.random() > .3: return _f_stop()
    if R.random() < .2: return g("[reset the board|shut everything down|clear it all|start over|clean everything|reset it all|stop everything and clear everything|wipe everything]"), "STOP OFF LEDS OFF SEG CLS", None, ok("everything is off")
    return g("[stop!|stop!!|halt everything|ok you can stop now|you can stop|that's enough|that's enough, thanks|enough now|stop this program|cancel that|cancel everything|stop right now|stop the {w}|please stop the {w}|stop {v}|stop {v} {x}|no more {w}|end it|stop it please|i said stop|knock it off|cut it out|stop all of this|you can stop the {w}|just stop]", w=g("[blinking|countdown|counter|timer|animation|chaser|loop|program|drawing|light show|leds]"), v=g("[blinking|counting|moving|drawing|flashing|toggling]"), x=g("[led {i}|LD{i}|the leds|the star|that]", i=R.randrange(16))), "STOP", None, R.choice(["Ok, I stopped.", "Done! Everything is stopped.", "I stopped."])
def f_blink():
    if R.random() > .22: return _f_blink()
    if R.random() < .25: x, T, n, s = g(ALL), "LEDS", "all the LEDs", ""
    else: x, l, n = leds(); T = "LED " + idx(l); s = "s" if len(l) == 1 else ""
    k = pick(per=45, plain=15, fast=20, times=20)
    if k == "times": c = R.choice([2, 3, 4, 5, 6, 10, 20]); return g("[{c} blinks on {x}|give me {c} blinks on {x}|{x} must blink {c} times|{x} should flash {c} times|i want {x} to blink {c} times|{x}: blink {c} times|let {x} flash {c} times]", x=x, c=say(c)), f"REP {num(c)} ON {T} TICK n5 OFF {T} TICK n5 END", None, ok(f"{n} blink{s} {c} times")
    if k == "fast": f = R.random() < .6; return g("[a quick blink on {x}|a fast blink on {x}|quick blink on {x}|{x} should blink [fast|quickly]|blink {x} really fast|i want {x} to blink fast|fast blinking on {x}]" if f else "[slow blink on {x}|a slow blink on {x}|{x} should blink slowly|i want {x} to blink slowly|slow blinking on {x}]", x=x), f"LOOP TOG {T} {'TICK n1' if f else 'WAIT n2'}", None, ok(f"{n} blink{s} {'fast' if f else 'slowly'}")
    t, w, e = period() if k == "per" else ("", "TICK n5", "now")
    return g("[{x} should blink|{x} must blink|i want {x} to blink|get {x} to flash|can {x} blink|{x}: blink|have {x} [blink|flash|blinking]|{x} blinking|a blink on {x}|{x} should be blinking|let {x} blink|i need {x} to flash|blinking {x}]", x=x) + (" " + t if t else ""), f"LOOP TOG {T} {w}", None, ok(f"{n} blink{s} {e}")
def f_count():
    u = R.random(); D = "[the 7 segment|the seven segment|the 7 segment display|the display|the 7seg]"
    if u > .22: return _f_count()
    if u < .02: return g("[show|display|put] [the uptime|your uptime|the time since start|the seconds since you started|how long you have been on] on " + D), "LOOP SET SEG TIME", None, ok("the display shows my uptime")
    if u < .07: return g("[i need a stopwatch|stopwatch please|stopwatch|chronometer please|count the seconds for me|count seconds on the display|count up on " + D + "|show the seconds going by|i want a counter on " + D + "]"), "SET SEG n0 LOOP WAIT n1 ADD SEG n1", None, ok("I am counting the seconds")
    if u < .13: n = R.choice([3, 5, 8, 10, 15, 25, 30, 45, 60, R.randint(2, 200)]); return g("[give me a {n} second countdown|{n} second timer|i need a timer of {n} seconds|countdown: {n}|count backwards from {n}|a countdown from {n} please|timer: {n} seconds|count from {n} down to 0|count {n} seconds down]", n=n), f"SET SEG {num(n)} REP {num(n)} WAIT n1 SUB SEG n1 END", None, ok(f"the countdown starts at {n}")
    if u < .18: a = R.randint(2, 200); b = R.choice([0, 0, 1]); return g("[can you count to {a}|count till {a}|count until {a}|count up to {a} on " + D + "|i want you to count to {a}|count as far as {a}]" if b == 0 else "[count from one to {a}|can you count from 1 to {a}|count 1 to {a}]", a=a), f"SET SEG n{b} LOOP WAIT n1 IF SEG LT {num(a)} ADD SEG n1 END", None, ok(f"I count to {a}")
    t, w, e = period(); o = R.choice(["ADD", "ADD", "SUB"])
    return g("[make the leds count [up|] {t}|the leds count [up|] {t}|binary counter on the leds, {t}|count up in binary {t}|{t} the leds go up by one]" if o == "ADD" else "[make the leds count down {t}|the leds count down {t}|count down in binary {t}|{t} the leds go down by one]", t=t), f"LOOP {o} LEDS n1 {w}", None, ok(f"the LEDs count {'up' if o == 'ADD' else 'down'} {e}")
def f_anim():
    u = R.random()
    if u > .18: return _f_anim()
    sp, sw, se = R.choice([("", "TICK n2", ""), ("", "TICK n2", ""), ("[fast|quick]", "TICK n1", " fast"), ("slow", "WAIT n1", " slowly")]); sp = g(sp) + " " if sp else ""
    if u < .08:
        r = R.random() < .3; N = g("[led chaser|chaser|running light|led chase|chaser on the leds|running light on the leds]")
        q = g("[{sp}{N}|i want a {sp}{N}|make a {sp}{N}|a {sp}{N} please|give me a {sp}{N}|chase the leds|i want a light running on the leds|run a light across the leds|let a light run along the leds]", sp=sp, N=N); sw = sw if "{sp}" in KEY[-1] else "TICK n2"
        return q + (g(" [to the right|going right|towards the right]") if r else g("[|| to the left| going left]")), f"SET LEDS n1 LOOP {sw} {'ROR' if r else 'ROL'} LEDS", None, ok("the light is running")
    s = R.choice(list(SH)); c = R.choice(PC) if R.random() < .6 else ""; cc = c or DEFC[s]; n = (colw(c) + " " if c else "") + sname(s); I, C = SHAPES.index(s), COLORS.index(cc)
    d = R.choice(["right", "right", "left", "up", "down"]); fr = {"right": "from left to right", "left": "from right to left", "up": "from bottom to top", "down": "from top to bottom"}[d]; h = d in ("left", "right")
    q = g("[make a {n} travel {f}|slide a {n} {f}|a {n} going {d}|a {n} that goes {f}|let a {n} fly {f}|send a {n} {f}|a {n} moving {d}|i want a {n} to move {f}|a {n} sliding {d}|make a {n} cross the screen {f}]", n=n, f=fr, d=d if not h else "to the " + d)
    return q, f"SET A n{0 if d in ('right', 'down') else 12 if h else 8} LOOP CLS DRAW n{I} {'A n4' if h else 'n6 A'} n4 n4 n{C} TICK n2 {'ADD' if d in ('right', 'down') else 'SUB'} A n1", None, ok(f"the {cc} {s} moves {d}")
def f_react():
    u = R.random()
    if u > .18: return _f_react()
    if u < .03: return (g("[the leds should copy the switches|copy each switch to its led|the leds must show the switches|let the leds follow the switches|switches to leds|the leds are the switches]"), "LOOP SET LEDS SWS", None, ok("the LEDs follow the switches")) if R.random() < .6 else (g("[show the switch value on " + SEGS + "|put the switches value on the display|the display should show the switches|switches value on the 7 segment]"), "LOOP SET SEG SWS", None, ok("the display follows the switches"))
    if u < .07: i, j = R.randrange(16), R.randrange(16); return g("[{x} follows {s}|{x} must follow {s}|use {s} to drive {x}|{s} drives {x}|let {s} control {x}|{x} should copy {s}|{s} decides {x}|copy {s} to {x}|{x} = {s}]", s=sw1(i), x=led1(j)), f"LOOP SET LED n{j} SW n{i}", None, ok(f"SW{i} controls LD{j}")
    if u < .10: t, b, n = btn(); x, l, m = leds(); return g("[hold {b} to light {x}|{x} on while {b} is held|light {x} while i keep {b} pressed|{x} is on only while {b} is pressed|{x} on as long as {b} is down|keep {x} on while i hold {b}]", b=t, x=x), f"LOOP IF BTN n{b} ON LED {idx(l)} ELSE OFF LED {idx(l)} END", None, ok(f"hold {n} to light {m}")
    i = R.randrange(16); x, l, n = leds(); up = R.random() < .7; L = idx(l); s = sw1(i); o = R.random() < .75; c = g("[is up|is on|is high|is set]" if up else "[is down|is off|is low]"); S, T = ("on", "off") if o else ("off", "on")
    q = g("[{x} {st} [while|when|if|as long as|whenever] {s} {c}|[if|when|while] {s} {c} then {x} {st}|{s} {c}: {x} {st}|{x} must be {st} [when|while|if] {s} {c}|{x} should be {st} [when|while|as long as] {s} {c}|i want {x} {st} [when|while] {s} {c}|{x} {st} only [when|if|while] {s} {c}|{x} is {st} when {s} {c} and {ot} otherwise]", x=x, s=s, c=c, st=S, ot=T)
    a, b = ("ON", "OFF") if o else ("OFF", "ON"); return q, f"LOOP IF SW n{i}{'' if up else ' EQ n0'} {a} LED {L} ELSE {b} LED {L} END", None, ok(f"SW{i} controls {n}")
VERB = re.compile(r"(turn|switch|light|enable|activate|set|put|power|disable|deactivate|clear|shut|toggle|flip|invert|change|draw|show|display|paint|make|print|erase|clean|wipe|empty|reset|fill|write|add|subtract|increment|increase|decrement|decrease|remove|hide|shift|rotate|move|blink|flash|count|start|run|do|bounce|animate|alternate|repeat|connect|link|use|control|mirror|copy|kill|get|bring|fire|let|give|sketch|create|multiply|divide|double|triple|halve|bump|raise|lower|take|reduce|blank|delete|keep|press|wait|roll|throw|slide|send|hold|cut|color|cover|push)\b")
def pre(q):
    """Prefixe : les tournures verbales (« can you ») seulement devant un imperatif."""
    a = R.choice(PRE); return a if VERB.match(q) or a in ("", "hi karl, ", "quick, ", "then ", "next, ", "please ", "karl, ", "karl ", "hey karl, ", "now ", "ok, ", "ok now ") else ""
FAM = dict(simple=22, add=3, two=5, multi=6, delay=4, blink=10, combo=13, count=10, every=3, anim=8, react=14, read=12, math=10, stop=4, chat=5, unk=7, follow=5, prog=16, pair=9)

def _typo(s):
    i = R.randrange(1, len(s) - 1)
    if not (s[i-1:i+2].isalpha()) or len(s) < 8 or re.search(r"(?i)\b(led|ld|sw|on|off|up)\b", s[max(0, i-3):i+4]): return s
    return R.choice([s[:i] + s[i+1:], s[:i] + s[i] + s[i:], s[:i] + s[i+1] + s[i] + s[i+2:]])
PRE = [""] * 14 + ["i'd like you to ", "i need you to ", "hi karl, ", "quick, ", "then ", "next, ", "please ", "please ", "can you ", "could you ", "karl, ", "karl ", "hey karl, ", "now ", "ok, ", "can you please ", "would you ", "i want you to ", "ok now "]; POST = [""] * 12 + [" please", ", please", " now", " for me", " karl", ", thanks"]
def make(r, heldout=False, fam=None):
    global R
    R = r
    while True:
        KEY.clear(); f = fam or pick(**FAM); ex = follow() if f == "follow" else f_pair() if f == "pair" else [globals()["f_" + f]()]
        out = []
        for q, p, rd, rep in ex:
            if p and f not in ("read", "math", "follow", "stop") and not re.match(r"(what|how|is|a|an|the|each|LD|ld|led|SW|sw|switch|light|\d)\b", q): a, b = pre(q), R.choice(POST); KEY.append(a + b); q = a + q + b
            if R.random() < .5: q = q.replace("what is", "what's").replace("i want to", "i wanna") if R.random() < .5 else re.sub(r"\bi want\b", R.choice(["i'd like", "i would like", "i need"]), q)
            u = R.random(); q = q.lower() if u < .35 else q.upper() if u < .38 else q[0].upper() + q[1:] if u < .7 else q
            if R.random() < .1 and len(q) > 8: q = _typo(q)
            if q[-1] not in "=?! ": q += R.choice(["?", "?", ""]) if re.match(r"(?i)(can|could|who|what|how|where|would|are|is|which)\b", q) else R.choice(["", "", "", ".", "!"])
            out.append((q.rstrip(), p, rd, rep))
        if f not in ("chat", "unk", "stop"):           # ceux-la sont tous appris
            if (zlib.crc32("|".join(KEY).encode()) % 10 == 0) != heldout: continue
        if sum(len(p.split()) for _, p, _, _ in out) > MAXPROG or any(len(q) > 200 for q, *_ in out): continue
        return f, out

if __name__ == "__main__":
    import sys, collections
    r = random.Random(0)
    for f in FAM:
        for _ in range(int(sys.argv[1]) if len(sys.argv) > 1 else 3): print(f"{f:7}", *(" | ".join(str(x) for x in e) for e in make(r, fam=f)[1]), sep=" || ")
    bad = collections.Counter(); n = 0; ln = []
    for _ in range(4000):
        f, ex = make(r)
        for q, p, rd, rep in ex:
            p = asm(p); ln.append(len(p)); n += 1
            if p:
                t = trace(p, secs=3)
                if t is None or ("READ" in [NAMES[i] for i in p]) != (rd is not None) or f == "math" and "RND" not in [NAMES[i] for i in p] and rd is not None and t[1] != asm(rd): bad[f, q, " ".join(NAMES[i] for i in p)] += 1
    print(n, "programmes, invalides :", len(bad), list(bad)[:5], "longueur moyenne", sum(ln) / len(ln), "max", max(ln))
