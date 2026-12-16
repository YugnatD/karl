"""Genere rtl/lib/rom_pkg.vhd a partir des tables de la reference entiere."""
import math, torch
from quant import luts
rs, rc, ex, co = [t.tolist() for t in luts("cpu")]
step = [round(65536 / (2 * math.pi) * 1000.0 ** (-i / 32)) for i in range(32)]
gum = [round(-math.log(-math.log((i + .5) / 1024)) * 2048) for i in range(1024)]
def arr(n, v): return f"  constant {n} : int_array(0 to {len(v)-1}) := (\n    " + ",\n    ".join(", ".join(map(str, v[i:i+16])) for i in range(0, len(v), 16)) + ");\n"
open("rtl/lib/rom_pkg.vhd", "w").write("-- Genere par karl/gen_rom.py : ne pas modifier.\npackage rom_pkg is\n  type int_array is array (natural range <>) of integer;\n"
  + arr("ROM_RSQRT", rs) + arr("ROM_RECIP_EXP", rc + ex + [0] * 256) + arr("ROM_COS", co) + arr("ROM_GUMBEL", gum) + arr("ROPE_STEP", step) + "end package;\n")
