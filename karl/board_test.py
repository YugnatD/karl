"""Essai sur carte : programmes envoyes directement au coprocesseur, puis demandes en anglais, juges sur l'etat relu (LED, 7 segments, taches).
Suppose une carte libre (aucun terminal ouvert) ; efface les LED et l'ecran. Les interrupteurs peuvent etre dans n'importe quelle position."""
import sys, time
from board_ids import *
from isa import asm
tk = Tokenizer(); b = Board(); bad = 0
def ok(name, c, info=""): global bad; bad += not c; print("ok    " if c else "ECHEC ", name, info, flush=True)
def ex(p): b.exec(*asm(p), 0); time.sleep(.02); return b.state()
def ask(q): return tk.decode(b.ask([0] + encode_with(tk.pieces, prompt([(q, "", None, "")])).tolist()))
def watch(secs, key="led"):
    """Changements vus pendant secs : [(instant, valeur)]."""
    t = time.time(); v = [(0, b.state()[key])]
    while time.time() - t < secs:
        x = b.state()[key]
        if x != v[-1][1]: v.append((round(time.time() - t, 2), x))
    return v
def reset(): ex("STOP"); ex("OFF LEDS OFF SEG CLS")
print("--- coprocesseur seul"); reset()
s = b.state(); ok("remise a zero", (s["led"], s["seg"], s["tasks"]) == (0, None, 0), s)
ok("LED", ex("ON LED n0 n3 n15")["led"] == 0x8009); ok("calcul", ex("SET A n1 n2 MUL A n1 n2 SET SEG A")["seg"] == "144"); ok("nombre negatif", ex("SET SEG n3 SUB SEG n1 n0")["seg"] == "-7", b.state()["seg"])
ok("interrupteurs", ex("SET LEDS SWS")["led"] == b.state()["sw"], f"{b.state()['sw']:016b}")
reset(); ex("LOOP TOG LED n4 WAIT n1"); v = watch(4.5); d = [y[0] - x[0] for x, y in zip(v[1:], v[2:])]; ok("periode d'une seconde", len(d) >= 2 and all(abs(x - 1) < .08 for x in d), [round(x, 2) for x in d])
ex("LOOP ADD SEG n1 WAIT n1"); ex("LOOP TOG LED n6 TICK n5"); ok("trois taches a la fois", bin(b.state()["tasks"]).count("1") == 3)
ex("ON LED n4"); ok("une commande arrete la boucle de la meme LED", bin(b.state()["tasks"]).count("1") == 2); reset()
print("--- demandes en anglais")
def req(q, f): a = ask(q); time.sleep(.05); s = b.state(); ok(q, f(s), "| " + a + ("" if f(s) else f" | {s}"))
req("turn on LD0 and LD3", lambda s: s["led"] == 9); req("toggle led 3", lambda s: s["led"] == 1); req("show 12 * 12 on the display", lambda s: s["seg"] == "144")
req("blink led 4 every second", lambda s: s["tasks"] and len(watch(2.5)) >= 3); req("stop", lambda s: s["tasks"] == 0); req("turn off all the leds", lambda s: s["led"] == 0)
n = b.state()["sw"]; a = ask("is switch 3 up?"); ok("is switch 3 up?", ("Yes" in a) == bool(n >> 3 & 1), "| " + a)
req("draw a red star", lambda s: True); req("when the button is pressed toggle led 3", lambda s: s["tasks"])
reset(); print("tout est bon" if not bad else f"{bad} echec(s)"); sys.exit(bad > 0)
