"""Delais de routage des signaux flash (SCK -> STARTUPE2, DQ -> registres) dans le SDF/rapport : io_delay.py <top>"""
import re, sys
log = open(f"rtl/build/{sys.argv[1]}.pnr.log").read()
for part in re.split(r"Info: Critical path report for ", log)[1:]:
    print(part.splitlines()[0]); print("\n".join("   " + l[6:150] for l in part.splitlines()[1:60] if re.search(r"Source|Sink|logic|routing|clk-to-q|setup", l))[:1500])
