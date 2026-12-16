"""Genere rtl/lib/shape_pkg.vhd : les 8 formes 64 x 64 du GPU (karl/isa.py), bit de gauche d'abord."""
from isa import ROM, SHAPES
rows = ['x"' + "".join(f"{int(''.join('1' if b else '0' for b in l[i:i+4]), 2):x}" for i in range(0, 64, 4)) + '"' for s in ROM for l in s]
open("rtl/lib/shape_pkg.vhd", "w").write("-- Genere par karl/gen_shapes.py : ne pas modifier. Formes : " + ", ".join(SHAPES) + ".\nlibrary ieee; use ieee.std_logic_1164.all;\npackage shape_pkg is\n  type shape_rows_t is array (0 to 511) of std_logic_vector(0 to 63);\n  constant SHAPE_ROWS : shape_rows_t := (\n    "
    + ",\n    ".join(", ".join(rows[i:i+4]) for i in range(0, 512, 4)) + ");\nend package;\n")
