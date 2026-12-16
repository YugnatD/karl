"""Mode binaire de karl_top (IDs de tokens, tokenizer cote PC) : pour les tests. L'usage normal est le terminal texte."""
import atexit, glob, sys, time, serial
from encode_corpus import conv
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
        self.s.write(b"\x88"); r = self.s.read(9); sh = r[4] & 15
        return {"led": f"{r[0] << 8 | r[1]:016b}", "vga": (["star", "circle", "square", "triangle", "heart"][sh & 7], "noir bleu vert cyan rouge magenta jaune blanc".split()[r[5] & 7]) if sh & 8 else None,
                "7seg": "".join(f"{(r[2] << 8 | r[3]) >> 4 * i & 15:x}" for i in (3, 2, 1, 0) if r[4] >> 4 + i & 1), "sw": f"{r[6] << 8 | r[7]:016b}", "timer_s": r[8]}
    def exec(self, *ids):
        """Execute des tokens d'action sans passer par le modele (test du materiel)."""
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
    for q in sys.argv[1:] or ["turn on LD0", "draw a red star please", "who are you?", "switch off led 3 and led 12", "Tell me a story about a cat"]:
        ids = [0] + encode_with(tk.pieces, conv(q, "", "")).tolist(); g = "story" not in q; t = time.time(); o = b.ask(ids, 150, g); t = time.time() - t
        print(f"> {q}\n{tk.decode(o)}\n  [{(len(ids) + len(o) - 1) / t:.1f} tokens/s]", flush=True)
