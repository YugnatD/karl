"""Tokenizer de Karl : 512 tokens, morceaux ASCII de 8 octets max, encodage glouton."""
import ctypes, json, subprocess
from pathlib import Path
import numpy as np

HERE = Path(__file__).parent
VOCAB_FILE = HERE / "vocab.json"
V, MAXLEN, NSPECIAL = 512, 8, 48
SPECIALS = (["<end>", "<user>", "<karl>", "<LED_ON>", "<LED_OFF>", "<LED_TOGGLE>", "<ALL>"]
            + [f"<n{i}>" for i in range(16)]
            + ["<VGA_SHOW>", "<VGA_CLEAR>", "<star>", "<circle>", "<square>", "<triangle>", "<heart>"]
            + ["<red>", "<green>", "<blue>", "<yellow>", "<cyan>", "<magenta>", "<white>", "<SEG>", "<SEG_OFF>", "<SW_READ>", "<SW_END>", "<EVERY>", "<LED_INC>", "<STOP>", "<LED_DEC>"])
SPECIALS += [f"<reserved{i}>" for i in range(NSPECIAL - len(SPECIALS))]
CHARS = ["\n"] + [chr(c) for c in range(32, 127)]

def _lib():
    so, src = HERE / "tok.so", HERE / "tok.c"
    if not so.exists() or so.stat().st_mtime < src.stat().st_mtime:
        subprocess.run(["gcc", "-O3", "-march=native", "-shared", "-fPIC", "-o", so, src], check=True)
    l = ctypes.CDLL(str(so))
    l.normalize.restype = l.encode.restype = ctypes.c_int64
    return l
LIB = _lib()

def normalize(b: bytes) -> bytes:
    out = ctypes.create_string_buffer(len(b) + 1)
    k = LIB.normalize(b, ctypes.c_int64(len(b)), out)   # avant out.raw, qui copie le tampon
    return out.raw[:k]

def encode_with(pieces, b: bytes) -> np.ndarray:
    """pieces : liste de 'str', None pour un token special. b : texte deja normalise."""
    tab = b"".join((p or "").encode().ljust(MAXLEN, b"\0") for p in pieces)
    lens = bytes(len(p or "") for p in pieces)
    out = np.empty(len(b), np.uint16)
    k = LIB.encode(b, ctypes.c_int64(len(b)), tab, lens, len(pieces), out.ctypes.data_as(ctypes.c_void_p))
    return out[:k].copy()

class Tokenizer:
    def __init__(self):
        self.vocab = json.loads(VOCAB_FILE.read_text())
        self.pieces = [None] * NSPECIAL + self.vocab[NSPECIAL:]
        self.sid = {s: i for i, s in enumerate(self.vocab[:NSPECIAL])}
    def encode(self, s): return encode_with(self.pieces, normalize(s.encode()))
    def decode(self, ids): return "".join(self.vocab[int(i)] for i in ids)
