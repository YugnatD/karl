"""Draws docs/architecture.svg and docs/model.svg (python docs/make_diagrams.py)."""
from pathlib import Path
D = Path(__file__).parent
INK, MUT, LINE = "#1f2933", "#52606d", "#7b8794"
C = {"ext": ("#f5f7fa", "#9aa5b1"), "ctl": ("#e3f2fd", "#4a90c2"), "cmp": ("#fff3e0", "#d98e2b"), "mem": ("#e8f5e9", "#4f9d5d"), "seq": ("#f3e8fd", "#9163b8")}
class Svg:
    def __init__(s, w, h, desc): s.w, s.h, s.o = w, h, [f'<title>{desc}</title><rect width="{w}" height="{h}" fill="#ffffff"/>']
    def text(s, x, y, t, size=13, color=INK, weight=400, anchor="middle"): s.o.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{t}</text>')
    def box(s, x, y, w, h, title, lines=(), kind="ctl"):
        f, b = C[kind]; s.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{f}" stroke="{b}" stroke-width="1.5"/>')
        y0 = y + (h - 18 * len(lines)) / 2 + 5; s.text(x + w / 2, y0, title, 14, weight=600)
        for i, l in enumerate(lines): s.text(x + w / 2, y0 + 18 * (i + 1), l, 12, MUT)
    def frame(s, x, y, w, h, t, color=LINE): s.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="none" stroke="{color}" stroke-width="1.5" stroke-dasharray="6 4"/>'); s.text(x + 14, y + 22, t, 14, MUT, 600, "start")
    def arrow(s, pts, dash=False, both=False): s.o.append(f'<polyline points="{" ".join(f"{a},{b}" for a, b in pts)}" fill="none" stroke="{LINE}" stroke-width="1.8" marker-end="url(#a)"' + (' marker-start="url(#b)"' if both else "") + (' stroke-dasharray="5 4"' if dash else "") + "/>")
    def save(s, n):
        m = "".join(f'<marker id="{i}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="{o}"><path d="M0 0L10 5L0 10z" fill="{LINE}"/></marker>' for i, o in (("a", "auto"), ("b", "auto-start-reverse")))
        (D / n).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s.w} {s.h}" width="{s.w}" height="{s.h}" font-family="Helvetica, Arial, sans-serif"><defs>{m}</defs>' + "\n".join(s.o) + "</svg>\n")

g = Svg(1240, 830, "Karl hardware architecture on the Basys 3")
# flash
g.text(640, 24, "4 MB QSPI flash", 14, weight=600, anchor="start")
for x, w, t, u, k in ((640, 300, "bitstream", "2.19 MB", "ext"), (940, 240, "int4 weights + vocabulary", "1.75 MB", "mem"), (1180, 40, "free", "", "ext")): g.box(x, 34, w, 54, t, (u,) if u else (), k)
g.frame(200, 130, 1025, 685, "FPGA: XC7A35T, 100 MHz")
# control column
g.box(230, 170, 260, 50, "UART", ("115200 8N1",)); g.box(230, 275, 260, 92, "terminal", ("line editor, echo, Ctrl-C", "tokenizer: text to tokens", "and tokens to text"))
g.box(230, 430, 260, 92, "agent", ("generation loop", "inserts the value read", "after a &lt;READ&gt;")); g.box(230, 580, 260, 100, "coprocessor", ("runs Karl's programs", "4 tasks, 64 tokens each", "one round every 1 ms"), "cmp")
g.box(230, 735, 110, 50, "7-seg driver"); g.box(355, 735, 135, 50, "GPU", ("320×240, 8 colours",), "cmp")
# outside
g.box(15, 170, 140, 50, "PC terminal", ("picocom",), "ext"); g.box(15, 560, 140, 50, "inputs", ("16 switches, 5 buttons",), "ext"); g.box(15, 630, 140, 44, "16 LEDs", (), "ext"); g.box(15, 705, 140, 44, "7-segment", (), "ext"); g.box(15, 765, 140, 44, "VGA monitor", (), "ext")
g.arrow([(155, 195), (230, 195)], both=True); g.arrow([(360, 220), (360, 275)], both=True); g.arrow([(360, 367), (360, 430)], both=True); g.text(370, 403, "tokens", 12, MUT, anchor="start")
g.arrow([(155, 595), (230, 595)]); g.arrow([(320, 522), (320, 580)]); g.text(310, 556, "program", 12, MUT, anchor="end"); g.arrow([(400, 580), (400, 522)]); g.text(410, 556, "value read", 12, MUT, anchor="start")
g.arrow([(230, 652), (155, 652)]); g.arrow([(285, 680), (285, 735)]); g.arrow([(422, 680), (422, 735)]); g.text(432, 712, "draw", 12, MUT, anchor="start"); g.arrow([(230, 750), (193, 750), (193, 727), (155, 727)]); g.arrow([(422, 785), (422, 797), (155, 797)])
# flash reader
g.box(760, 160, 260, 56, "qspi_stream", ("quad read, 25 MB/s, stalls SCK",)); g.arrow([(1000, 88), (1000, 160)])
g.arrow([(760, 188), (525, 188), (525, 321), (490, 321)], True); g.text(535, 180, "vocabulary, once at boot", 12, MUT, anchor="start")
# core
g.frame(565, 255, 640, 540, "karl_core: one token in, next token out", "#d98e2b")
g.arrow([(490, 461), (565, 461)]); g.arrow([(565, 491), (490, 491)]); g.text(528, 453, "token", 12, MUT); g.text(528, 508, "next", 12, MUT)
g.box(610, 330, 215, 80, "matvec", ("weights (int4) × activations", "2 DSP"), "cmp"); g.box(945, 330, 215, 80, "scalar unit", ("scale, norm, RoPE, ReLU²", "1 DSP"), "cmp")
g.box(610, 470, 215, 80, "attention", ("scores and weighted sum", "8 lanes, 8 DSP"), "cmp"); g.box(945, 470, 215, 80, "KV cache", ("6 layers × 128 tokens, int8", "24 BRAM, circular"), "mem")
g.box(610, 610, 215, 80, "vector RAMs", ("residual, norm and FFN, q",), "mem"); g.box(945, 610, 215, 80, "ROM tables", ("1/√x, 1/x, 2⁻ˣ, cos, Gumbel",), "mem")
g.box(610, 725, 550, 50, "sequencer and sampler", ("runs the steps in order; picks the best of 512 scores (Gumbel-max)",), "seq")
g.arrow([(890, 216), (890, 300), (717, 300), (717, 330)]); g.text(900, 244, "weights", 12, MUT, anchor="start")
g.arrow([(825, 355), (945, 355)]); g.text(885, 347, "int32", 12, MUT); g.arrow([(1052, 410), (1052, 470)]); g.text(1062, 445, "k, v", 12, MUT, anchor="start"); g.arrow([(945, 525), (825, 525)])
g.arrow([(825, 490), (860, 490), (860, 378), (945, 378)]); g.arrow([(960, 410), (960, 436), (905, 436), (905, 650), (825, 650)]); g.arrow([(717, 610), (717, 550)]); g.text(727, 585, "q", 12, MUT, anchor="start")
g.arrow([(610, 650), (588, 650), (588, 370), (610, 370)]); g.arrow([(1160, 650), (1182, 650), (1182, 370), (1160, 370)])
for i, (k, t) in enumerate((("ctl", "control and I/O"), ("cmp", "arithmetic"), ("mem", "memory"), ("seq", "sequencing"), ("ext", "outside the FPGA"))):
    y = 272 + 22 * i; g.o.append(f'<rect x="20" y="{y}" width="14" height="14" rx="3" fill="{C[k][0]}" stroke="{C[k][1]}"/>'); g.text(42, y + 12, t, 12, MUT, anchor="start")
g.save("architecture.svg")

m = Svg(1240, 250, "Karl model: one token through the network"); Y, H = 95, 70; mid = Y + H / 2
def b(x, w, t, l, k): m.box(x, Y, w, H, t, l, k)
m.frame(250, 25, 640, 200, "repeated 6 times")
b(95, 125, "embedding", ("512 × 256",), "mem"); b(280, 80, "RMSNorm", (), "cmp"); b(385, 150, "attention", ("4 heads, 1 KV head", "128-token window"), "cmp")
b(600, 80, "RMSNorm", (), "cmp"); b(705, 130, "feed-forward", ("256, 704, 256", "ReLU²"), "cmp"); b(915, 80, "RMSNorm", (), "cmp"); b(1020, 120, "output", ("same weights", "as embedding"), "mem")
m.text(40, mid + 5, "token", 14, weight=600); m.text(1203, mid - 3, "next", 14, weight=600); m.text(1203, mid + 15, "token", 14, weight=600)
for x in (567, 865): m.o.append(f'<circle cx="{x}" cy="{mid}" r="12" fill="#fff" stroke="{LINE}" stroke-width="1.5"/>'); m.text(x, mid + 5, "+", 16)
for a, c in ((65, 95), (220, 280), (360, 385), (535, 555), (579, 600), (680, 705), (835, 853), (877, 915), (995, 1020), (1140, 1175)): m.arrow([(a, mid), (c, mid)])
for a, c in ((265, 567), (590, 865)): m.arrow([(a, mid), (a, 195), (c, 195), (c, mid + 12)])
m.text(416, 213, "residual (int16)", 12, MUT); m.text(727, 213, "residual (int16)", 12, MUT)
m.save("model.svg")
