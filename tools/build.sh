#!/bin/sh
# Проверка и экспорт схемы и платы INA3.
# Нужны KiCad 9, Python 3, reportlab и zip.
set -e
cd "$(dirname "$0")/.."
if [ "$#" -ne 0 ]; then
    echo "Использование: $0" >&2
    exit 2
fi
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
mkdir -p doc fab
kicad-cli sch erc --severity-all --exit-code-violations -o doc/erc.rpt INA3.kicad_sch
kicad-cli sch export netlist -o "$T/ina3.net" INA3.kicad_sch
python3 tools/verify.py "$T/ina3.net"
kicad-cli pcb drc --schematic-parity --severity-all --exit-code-violations -o doc/drc.rpt INA3.kicad_pcb
kicad-cli sch export pdf --black-and-white --no-background-color -o doc/INA3_E3.pdf INA3.kicad_sch
${PY_RL:-python3} tools/gen_pe3.py doc/INA3_PE3.pdf
kicad-cli pcb export pdf --layers F.Fab,F.Silkscreen,Edge.Cuts --mode-single -o doc/INA3_assembly.pdf INA3.kicad_pcb
kicad-cli pcb render -o doc/INA3_3d_top.png --side top --width 1600 --height 1100 --quality high INA3.kicad_pcb
kicad-cli pcb export gerbers -o fab/ --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts INA3.kicad_pcb
kicad-cli pcb export drill -o fab/ --format excellon --excellon-separate-th --generate-map --map-format pdf INA3.kicad_pcb
kicad-cli pcb export pos -o fab/INA3-pos.csv --format csv --units mm --side front --exclude-dnp INA3.kicad_pcb
kicad-cli sch export bom -o fab/INA3-bom.csv --fields 'Reference,Value,Footprint,Manufacturer_Part_Number,Наименование,${QUANTITY},${DNP}' --group-by 'Value,Footprint,Manufacturer_Part_Number,Наименование,${DNP}' INA3.kicad_sch
(cd fab && zip -q "$T/INA3_gerber.zip" INA3-*.g* INA3-*.drl)
mv "$T/INA3_gerber.zip" fab/
echo "ГОТОВО: ERC и DRC без нарушений"
