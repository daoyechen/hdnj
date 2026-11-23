#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
r4_gate.py — M2 包门禁

G1 785 必须全含于 1539，且 in_existing_table 无冲突
G2 754 = writable + unmapped（一条不许丢）
G3 unmapped 必须为 0，否则映射表未签完，不得出库
G4 diff 复算必须写明口径，且与原报 3349 的差额已按 passage 归因
G5 跨库主键碰撞 = 0
G6 title 字形混用已检出；若混用存在而统一方向未裁定，判负

用法：python3 r4_gate.py work/
"""
import sys, os, csv, io, json

def j(p):
    return json.load(open(p, encoding='utf-8'))

def main(wd):
    r1 = j(os.path.join(wd, 'r1_report.json'))
    r2 = j(os.path.join(wd, 'r2_report.json'))
    r3 = j(os.path.join(wd, 'r3_report.json'))

    gates = []
    g1 = r1['p8_superset'] and r1['in_existing_flag_conflict'] == 0
    gates.append(("G1 785⊂1539 且标记无冲突", g1,
                  "missing=%d conflict=%d" % (r1['missing_in_p8'], r1['in_existing_flag_conflict'])))
    g2 = r1['writable'] + r1['unmapped'] == r1['new_rows']
    gates.append(("G2 754 条不丢", g2, "writable=%d unmapped=%d new=%d" % (
        r1['writable'], r1['unmapped'], r1['new_rows'])))
    g3 = r1['unmapped'] == 0
    gates.append(("G3 映射表已签完", g3, "unmapped=%d" % r1['unmapped']))
    g4 = r2['recomputed_blocks_text'] > 0 and abs(r2['delta_vs_page_claim']) <= 0
    gates.append(("G4 3349 已复现", g4, "复算=%d 原报=%d 差=%d" % (
        r2['recomputed_blocks_text'], r2['pages_claim'], r2['delta_vs_page_claim'])))
    g5 = r3['pk_collisions'] == 0
    gates.append(("G5 主键零碰撞", g5, "%d" % r3['pk_collisions']))
    g6 = not r3['form_mixed']
    gates.append(("G6 字形方向已统一", g6, "混用=%s 需裁定：%s" % (r3['form_mixed'], r3['decision_needed'])))

    ok = all(p for _, p, _ in gates)
    res = {"verdict": "PASS" if ok else "FAIL",
           "gates": [{"gate": g, "pass": bool(p), "detail": d} for g, p, d in gates],
           "note": "G3/G4/G6 未过属预期——它们等的正是承接人要交的判定，不是脚本缺陷"}
    json.dump(res, open(os.path.join(wd, 'gate.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)

    lines = ["# 门禁结果", "", "结论：**%s**" % res["verdict"], "",
             "| 门禁 | 结果 | 实测 |", "|---|---|---|"]
    for g, p, d in gates:
        lines.append("| %s | %s | %s |" % (g, "✅" if p else "❌", d))
    lines += ["", "> G3/G4/G6 未过是正常的：它们是本包要你交的判定，不是脚本 bug。", ""]
    open(os.path.join(wd, '门禁结果.md'), 'w', encoding='utf-8').write("\n".join(lines))
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main(sys.argv[1])
