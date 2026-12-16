"""Essai sur carte : interrupteurs (par le modele), timer (tokens d'action directs)."""
import time
from board_ids import *
tk = Tokenizer(); b = Board(); S = tk.sid
def ask(q): o = b.ask([0] + encode_with(tk.pieces, conv(q, "", "")).tolist()); print(f"{q:30s} {tk.decode(o)}", flush=True); return o
def ex(*n): b.exec(*[S[f"<{x}>"] for x in n], 0); time.sleep(.05)
led = lambda: int(b.state()["led"], 2)
print("interrupteurs reels :", b.state()["sw"])
for q in ("which switches are on?", "is switch 3 up?", "is switch 0 up?", "how many switches are up?"): ask(q)
ex("LED_OFF", "ALL"); ex("EVERY", "n1", "LED_INC"); t = time.time(); v = []
while time.time() - t < 6.5: v.append((round(time.time() - t, 2), led())); time.sleep(.02)
ch = [v[0]] + [v[i] for i in range(1, len(v)) if v[i][1] != v[i - 1][1]]; print("compteur, 1/s :", ch)
t = time.time(); a = led(); o = ask("turn on LD15"); n = led(); print(f"pendant que Karl parle ({time.time() - t:.1f} s) : {a} -> {n & 0x7FFF} + LD15={n >> 15}")
ex("STOP"); a = led(); time.sleep(2.2); print("apres STOP :", "fige" if led() == a else "BOUGE", "| periode", b.state()["timer_s"])
ex("LED_OFF", "ALL"); ex("EVERY", "n2", "LED_TOGGLE", "n4", "n9"); v = []
for _ in range(4): v.append(f"{led():016b}"); time.sleep(2)
print("clignote LD4+LD9, 2 s :", v); ex("STOP"); ex("LED_OFF", "ALL")
