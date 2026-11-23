#!/usr/bin/env bash
# M1 太素正文结构化包 · 一键跑通
set -e
cd "$(dirname "$0")/.."
echo "[1/5] 编码与清洗"; python3 03_脚本/s1_check_and_clean.py 02_输入/TS_全文_GB18030.txt work/
echo "[2/5] 篇题切分";   python3 03_脚本/s2_split.py work/clean.txt work/
echo "[3/5] 单元对齐";   python3 03_脚本/s3_align.py work/units_raw.csv 02_输入/ts_title_hint.csv work/
echo "[4/5] 经注分离";   python3 03_脚本/s4_emit.py work/clean.txt work/units_raw.csv work/alignment.csv work/
echo "[5/5] 自检门禁";   python3 03_脚本/s5_selfcheck.py work/
echo "完成。报告见 work/自检报告.md"
