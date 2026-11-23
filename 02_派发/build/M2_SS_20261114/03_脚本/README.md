# 脚本说明

| 脚本 | 输入 | 输出 | 关键约束 |
|---|---|---|---|
| r1_citation_map.py | ss_citation_785 / P8_citation_1539 / 04_模板/claim_type_map.csv | insert_754.sql, unmapped.csv | 映射未填则**不出 SQL** |
| r2_variant_recompute.py | ss_passage_text_w1w2 / ss_variant_2840 | diff_recompute.csv, reconcile_variant.csv | 比 text_norm 不比 text_raw；标点单列 |
| r3_merge_precheck.py | 三库 chapter | title_form.csv, known_errors.csv, pk_collision.csv | 只检出混用，不转换 |
| r4_gate.py | work/ | gate.json, 门禁结果.md | G3/G4/G6 等承判 |

一键：`bash 03_脚本/run_all.sh`
依赖 Python 3.8+，纯标准库，不联网。
