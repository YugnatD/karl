#!/usr/bin/env bash
# Synthese de karl_top puis placement avec plusieurs graines ; garde la meilleure dans rtl/build/karl_top.bit si elle tient 100 MHz.
# Usage : rtl/seeds.sh [premiere] [derniere] [en parallele]
set -euo pipefail
export R=$(cd "$(dirname "$0")/.." && pwd); export B=$R/rtl/build S=$R/rtl/build/seeds X=$R/tools/openxc7; rm -rf "$S"; mkdir -p "$S"; cd "$R"
( source tools/oss-cad-suite/environment; yosys -m ghdl -l "$S/yosys.log" -q -p "ghdl --std=08 $(cat rtl/core_files.txt rtl/top_files.txt | tr '\n' ' ') rtl/top/karl_top.vhd -e karl_top; synth_xilinx -nodsp -flatten -abc9 -arch xc7 -top karl_top; tee -o $S/karl_top.util stat; write_json $S/karl_top.json" ) > "$S/synth.out" 2>&1
seq "${1:-1}" "${2:-12}" | xargs -P "${3:-5}" -I{} sh -c 'nice "$X/bin/nextpnr-himbaechel" --chipdb "$B/xc7a50t.bin" --device xc7a35tcpg236-1 --json "$S/karl_top.json" -o xdc=rtl/top/karl_top.xdc -o fasm="$S/{}.fasm" --freq 100 --seed {} > "$S/{}.log" 2>&1; echo "$(grep "Max frequency" "$S/{}.log" | tail -1 | grep -oE "[0-9.]+ MHz" | head -1) graine {}"' | tee "$S/resultats.txt"
best=$(sort -rn "$S/resultats.txt" | head -1); echo "meilleure : $best"; n=${best##* }
[ "$(echo "${best%% *} >= 100" | bc)" = 1 ] || { echo "aucune graine a 100 MHz"; exit 1; }
"$X/bin/fpga-as" --prjxray_db_path="$X/share/nextpnr/prjxray-db/artix7" --part xc7a35tcpg236-1 "$S/$n.fasm" > "$B/karl_top_v2.bit"; cp "$S/$n.log" "$B/karl_top.pnr.log"; cp "$S/karl_top.json" "$S/karl_top.util" "$B/"; ls -l "$B/karl_top_v2.bit"
