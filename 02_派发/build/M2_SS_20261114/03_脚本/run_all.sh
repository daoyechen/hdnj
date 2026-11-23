#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."
echo "[1/4] 引文对账"; python3 03_脚本/r1_citation_map.py 02_输入/ 04_模板/claim_type_map.csv work/
echo "[2/4] 差异复算"; python3 03_脚本/r2_variant_recompute.py 02_输入/ work/
echo "[3/4] 合并预检"; python3 03_脚本/r3_merge_precheck.py 02_输入/ work/
echo "[4/4] 门禁";     python3 03_脚本/r4_gate.py work/ || true
echo "G3/G4/G6 未过属预期，见 00_任务书.md §五"
