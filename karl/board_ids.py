"""Mode binaire de karl_top (IDs de tokens, tokenizer cote PC) : pour les tests. L'usage normal est le terminal texte."""
import atexit, glob, sys, time, serial
from encode_corpus import prompt
from tokenizer import Tokenizer, encode_with
class Board:
    def __init__(self):
        self.s = serial.Serial(glob.glob("/dev/serial/by-id/*Digilent*if01*")[0], 115200, timeout=2); self.first = True; self.s.write(b"\xff\xb1"); atexit.register(self.close)
        for _ in range(40):                                  # une reponse en cours est d'abord interrompue
            time.sleep(.25); self.s.reset_input_buffer(); self.s.write(b"\x88"); self.s.timeout = .1; ok = len(self.s.read(9)) == 9; self.s.timeout = 2
            if ok: return
        raise TimeoutError("pas de mode binaire")
    def close(self):
        if self.s.is_open: self.s.write(b"\xfe"); self.s.flush(); self.s.close()
    def step(self, t, sample, greedy=True):
        self.s.write(bytes([0x80 | sample << 6 | greedy << 5 | self.first << 4 | t >> 7, t & 127])); self.first = False; r = self.s.read(2)
        if len(r) < 2: raise TimeoutError("la carte ne repond pas")
        return (r[0] & 3) << 7 | r[1]
    def state(self):
        """LED, 7 segments (texte affiche, None si eteint), taches actives du coprocesseur, interrupteurs, boutons."""
        self.s.write(b"\x88"); r = self.s.read(9)
        if len(r) < 9: raise TimeoutError("la carte ne repond pas")
        d = r[2] << 8 | r[3]; on = r[4] >> 4; seg = "".join("0123456789abcde-"[d >> 4 * i & 15] for i in (3, 2, 1, 0) if on >> i & 1)
        return {"led": r[0] << 8 | r[1], "seg": seg or None, "tasks": r[4] & 15, "sw": r[5] << 8 | r[6], "btn": r[7]}
    def exec(self, *ids):
        """Envoie un programme au coprocesseur sans passer par le modele (test du materiel) ; un token de texte le clot."""
        for t in ids: self.s.write(bytes([0x84 | t >> 7, t & 127]))
    def ask(self, ids, n=400, greedy=True):
        """Envoie le prompt ; la carte genere ensuite seule jusqu'a <end>."""
        for i, t in enumerate(ids):
            last = i == len(ids) - 1; self.s.write(bytes([0x80 | last << 6 | greedy << 5 | (i == 0) << 4 | last << 2 | t >> 7, t & 127]))
            if not last: self._rd()
        out = []
        while not out or out[-1] != 0: out.append(self._rd()[1])
        return out
    def _rd(self):
        r = self.s.read(2)
        if len(r) < 2: raise TimeoutError("la carte ne repond pas")
        return r[0] >> 6 & 1, (r[0] & 3) << 7 | r[1]
if __name__ == "__main__":
    tk = Tokenizer(); b = Board()
    for q in sys.argv[1:] or ["turn on LD0", "draw a house with a tree", "who are you?", "blink led 3 every second", "stop", "Tell me a story about a cat"]:
        ids = [0] + encode_with(tk.pieces, prompt([(q, "", None, "")])).tolist(); g = "story" not in q; t = time.time(); o = b.ask(ids, 150, g); t = time.time() - t
        print(f"> {q}\n{tk.decode(o)}\n  [{(len(ids) + len(o) - 1) / t:.1f} tokens/s]", flush=True)
