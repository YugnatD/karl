#!/usr/bin/env bash
# -nodsp : l inference DSP de Yosys a produit une netlist fausse sur bringup.vhd (etoile deformee,
# reproduit en simulation post-synthese) ; instancier les DSP48E1 explicitement.
# Usage : rtl/build.sh <top> <fichiers.vhd...>   -> rtl/build/<top>.bit (flot 100 % open source)
set -euo pipefail
R=$(cd "$(dirname "$0")/.." && pwd); B=$R/rtl/build; X=$R/tools/openxc7; DB=$X/share/nextpnr/prjxray-db/artix7
PART=xc7a35tcpg236-1; TOP=$1; shift
mkdir -p "$B"
if [ ! -f "$B/xc7a50t.bin" ]; then   # le 35T partage la puce du 50T
  python3 "$X/share/nextpnr/himbaechel/uarch/xilinx/gen/xilinx_gen.py" --xray "$DB" --device xc7a50t --bba "$B/chip.bba"
  "$X/bin/bbasm" -l "$B/chip.bba" "$B/xc7a50t.tmp" && mv "$B/xc7a50t.tmp" "$B/xc7a50t.bin"; rm -f "$B/chip.bba"
fi
( source "$R/tools/oss-cad-suite/environment"
  yosys -m ghdl -l "$B/$TOP.yosys.log" -q -p "ghdl --std=08 $* -e $TOP; synth_xilinx -nodsp -flatten -abc9 -arch xc7 -top $TOP; tee -o $B/$TOP.util stat; write_json $B/$TOP.json" )
"$X/bin/nextpnr-himbaechel" --chipdb "$B/xc7a50t.bin" --device $PART --json "$B/$TOP.json" \
  -o xdc="${XDC:-$R/rtl/basys3.xdc}" -o fasm="$B/$TOP.fasm" --freq 100 ${PNR_ARGS:-} > "$B/$TOP.pnr.log" 2>&1 || { tail -30 "$B/$TOP.pnr.log"; exit 1; }
"$X/bin/fpga-as" --prjxray_db_path="$DB" --part $PART "$B/$TOP.fasm" > "$B/$TOP.bit"
grep -E 'Max frequency' "$B/$TOP.pnr.log" | tail -1; ls -l "$B/$TOP.bit"
