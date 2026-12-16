"""Corpus synthetique de Karl v2 : <user>demande<karl><programme>reponse<end> (programme : voir isa.py).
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
def say(v): return NUM[v] if 0 <= v < 16 and R.random() < .2 else str(v)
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
def shape():
    """-> (texte, instruction, nom)"""
    s = R.choice(list(SH)); c = R.choice(PC) if R.random() < .6 else ""; cc = c or DEFC[s]; w = h = 8; x, y = 4, 2; size = pos = ""
    if R.random() < .3: size, w = R.choice([("small", 4), ("tiny", 2), ("little", 4), ("big", 10), ("large", 10), ("huge", 12)]); h = w; x, y = (16 - w) // 2, (12 - h) // 2
    if R.random() < .3:
        if not size: w = h = 4
        w = h = min(w, 6); mx, my = (16 - w) // 2, (12 - h) // 2; X, Y = 16 - w, 12 - h
        pos, x, y = R.choice([("[on the left|at the left|on the left side]", 0, my), ("[on the right|at the right|on the right side]", X, my), ("[at the top|on top]", mx, 0), ("[at the bottom|on the bottom]", mx, Y), ("[in the center|in the middle]", mx, my),
                              ("in the top left corner", 0, 0), ("in the top right corner", X, 0), ("in the bottom left corner", 0, Y), ("in the bottom right corner", X, Y)])
    t = g("[a|a|a|the|one] " + " ".join(filter(None, [size, "{c}" if c else R.choice(["", "", "nice"]), "{s}"])) + (" " + pos if pos else ""), c=colw(c) if c else "", s=s)
    return t, dr(s, x, y, w, h, cc), f"a {cc} {s}"
def obj(o, x, c=None):
    """Objet de 5 a 6 cases de large pose au sol (ligne 11), a partir de la colonne x."""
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
        "mushroom": lambda: [d("square", 2, 7, 2, 5, "white"), d("circle", 0, 3, 6, 5, c or "red")]}[o]())
OBJ = "house tree car boat snowman rocket flower robot castle mushroom".split() + ["ice cream", "pine"]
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
    k = pick(sun=5, one=40, colored=16, two=18, sky=14, face=5, flag=9, shapes2=10)
    if k == "sun": return g("[a|the] sun"), dr("circle", 4, 2, 8, 8, "yellow"), "a sun"
    if k == "flag":
        n = R.choice(list(FLAGS))
        if R.random() < .4: return g("[the|the|a] {a} flag", a=ADJ[n]), FLAGS[n], f"the flag of {n.title().replace('The ', 'the ')}"
        return g("the [flag of {n}|{n} flag]", n=n if R.random() < .5 else n.title().replace("The ", "the ")), FLAGS[n], f"the flag of {n.title().replace('The ', 'the ')}"
    if k == "face":
        if R.random() < .7: return g("[a face|a smiley|a smiley face|a happy face|a smile]"), FACE + dr("funnel", 5, 7, 6, 3, "red"), "a happy face"
        return g("[a sad face|a sad smiley]"), FACE + dr("triangle", 5, 7, 6, 3, "red"), "a sad face"
    if k == "shapes2":
        a, b = R.sample(list(SH), 2) if R.random() < .8 else [R.choice(list(SH))] * 2; c, d = R.choice(PC), R.choice(PC)
        return g("a {c} {a} and a {d} {b}", a=a, b=b, c=colw(c), d=colw(d)), dr(a, 1, 3, 6, 6, c) + " " + dr(b, 9, 3, 6, 6, d), f"a {c} {a} and a {d} {b}"
    o = R.choice(OBJ); n = {"pine": "pine tree"}.get(o, o)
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
    s = R.choice(list(SH)); c = R.choice(PC) if R.random() < .6 else ""; cc = c or DEFC[s]; n = (colw(c) + " " if c else "") + s; I, C = SHAPES.index(s), COLORS.index(cc)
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
    ("[how does it work|how do you work|explain how you work]", ["I write a small program, and a processor next to me runs it."])]
UNK = ("[open the door|play some music|what is the weather|send an email|turn on the tv|call my mom|what time is it|what day is it|buy some milk|take a picture|start the car|order a pizza|close the window|play a song|what is the capital of france|drive to the park|make some coffee|cook dinner|"
       "search the internet|turn on the oven|turn off the radio|open a file|show me a video|turn on the fan|turn on led 20|turn on LD16|turn off LD42|switch on led 99|toggle led 17|is switch 16 up|is SW20 on|read switch 31|translate hello in french|what is the meaning of life|who is the president|write a poem|"
       "print a page|play a sound|make a noise|turn on the heater|what is the temperature|connect to the wifi|read my email|write some python code|say hello in spanish|how far is the moon|what is the news|tell me the date|lock the door|open the garage|shutdown the computer|"
       "draw a dog|draw a cat|draw a horse|draw a person|draw a bicycle|draw a plane|draw a cow|draw a guitar|draw a map|draw an elephant|draw a dragon|draw my mother|draw a purple elephant|draw a train|show a cat on the screen|blink led 30|write hello on the screen|display a text]")
def f_chat(): q, a = R.choice(CHAT); return g(q), "", None, R.choice(a)
def f_unk():
    """Demandes hors de portee : phrases fixes, et tournures generees sur des sujets inconnus."""
    if R.random() < .6:
        T = "door window tv radio car fridge oven kitchen light|heater fan computer phone garage washing machine|coffee machine|toaster vacuum dishwasher alarm camera printer".replace(" light|", "|").replace(" machine|", "|").replace("|", " ").split(); P = "mom dad friend boss dog cat brother sister neighbor teacher".split()
        D = "dog cat horse person bicycle plane cow guitar dragon elephant spider monkey truck airplane cake pizza bridge clock book chair table lion fish bird train unicorn spaceship bottle hand shoe".split(); F = "pizza sandwich coffee tea cake milk bread soup salad beer burger juice".split(); A = "france spain china brazil egypt india canada mexico peru norway the moon mars".split(" ")
        q = R.choice(["[turn on|turn off|open|close|start|switch on|switch off|lock|fix|clean] the {t}", "[draw|show me|draw me|paint] [a|the] {d}[|| on the screen]", "[call|text|email|write to] my {p}", "[make|order|buy|cook|bring|get] me [a|some] {f}", "[what is|tell me] the [capital|population|president|weather|flag color|biggest city|king] of {a}",
            "[how old|how tall|how far|how big|how heavy] is [the {t}|my {p}|a {d}|{a}]", "[why|when|where|who] [is|was|did|does] [the {t}|my {p}|a {d}|{a}]", "what is the [weather|temperature|time|date|news|score|price of a {f}|traffic|best movie|biggest animal|best {f}]", "[write|tell me|read|sing|translate] a [poem|song|letter|book|joke in french|recipe|message]",
            "[can you|do you know how to] [drive a car|cook|dance|sing|swim|fly|speak french|play chess|play music|read a book|run|eat {f}|see me|hear me]", "turn [on|off] [led|LD|light] {n}", "play [some jazz|some rock|a game|a movie|football|the piano|music]", "[go to|drive to|fly to|take me to] {a}", "is the {t} [on|off|open|closed]"])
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
FAM = dict(simple=26, add=3, two=8, multi=7, delay=6, blink=10, combo=16, count=11, every=4, anim=8, react=16, read=12, math=9, stop=4, chat=6, unk=8, follow=5)

def _typo(s):
    i = R.randrange(1, len(s) - 1)
    if not (s[i-1:i+2].isalpha()) or len(s) < 8 or re.search(r"(?i)\b(led|ld|sw|on|off|up)\b", s[max(0, i-3):i+4]): return s
    return R.choice([s[:i] + s[i+1:], s[:i] + s[i] + s[i:], s[:i] + s[i+1] + s[i] + s[i+2:]])
PRE = [""] * 14 + ["i'd like you to ", "i need you to ", "hi karl, ", "quick, ", "then ", "next, ", "please ", "please ", "can you ", "could you ", "karl, ", "karl ", "hey karl, ", "now ", "ok, ", "can you please ", "would you ", "i want you to ", "ok now "]; POST = [""] * 12 + [" please", ", please", " now", " for me", " karl", ", thanks"]
def make(r, heldout=False, fam=None):
    global R
    R = r
    while True:
        KEY.clear(); f = fam or pick(**FAM); ex = follow() if f == "follow" else [globals()["f_" + f]()]
        out = []
        for q, p, rd, rep in ex:
            if p and f not in ("read", "math", "follow", "stop") and not re.match(r"(what|how|is|a|an|the|each|LD|ld|led|SW|sw|switch|light|\d)\b", q): a, b = R.choice(PRE), R.choice(POST); KEY.append(a + b); q = a + q + b
            if R.random() < .5: q = q.replace("what is", "what's").replace("i want to", "i wanna") if R.random() < .5 else re.sub(r"\bi want\b", R.choice(["i'd like", "i would like", "i need"]), q)
            u = R.random(); q = q.lower() if u < .35 else q.upper() if u < .38 else q[0].upper() + q[1:] if u < .7 else q
            if R.random() < .1 and len(q) > 8: q = _typo(q)
            if q[-1] not in "= ": q += R.choice(["?", "?", ""]) if re.match(r"(?i)(can|could|who|what|how|where|would|are|is|which)\b", q) else R.choice(["", "", "", ".", "!"])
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
