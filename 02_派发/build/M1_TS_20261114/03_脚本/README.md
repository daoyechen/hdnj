# 脚本说明

按序执行，**不许改脚本**。改了脚本再交自检，等于自己出题自己判。

| 脚本 | 输入 | 输出 | 关键规则 |
|---|---|---|---|
| s1_check_and_clean.py | 02_输入/TS_全文_GB18030.txt | work/clean.txt, s1_report.json | 繁简只统计不转换 |
| s2_split.py | work/clean.txt | work/units_raw.csv, s2_report.json | 篇题≤8字无标点；照录不改 |
| s3_align.py | units_raw.csv + 02_输入/ts_title_hint.csv | alignment.csv, gaps.csv | 精确→包含→顺序插值→留空；强制单调 |
| s4_emit.py | clean.txt + units_raw + alignment | passage_text.csv, 未决_括号.csv | 注=全角括号内；「平按：」整段归注 |
| s5_selfcheck.py | work/ | selfcheck.json, 自检报告.md | G1–G7 全过才 PASS |

一键：`bash 03_脚本/run_all.sh`

依赖：Python 3.8+，**纯标准库，无第三方包**。不需要联网。
