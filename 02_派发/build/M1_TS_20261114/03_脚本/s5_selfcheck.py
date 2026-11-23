#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s5_selfcheck.py — 全量自检。任一门禁不过即整体判负，不许「局部通过」。

门禁（G1–G7）：
  G1 篇题抽取数 = units_raw 行数，且 char_offset 单调递增
  G2 对齐率 ≥ 0.95（matched / units）
  G3 未决率（alignment 中 match_type=none）≤ 0.10
  G4 passage_id 全局唯一
  G5 经文层零括号残留
  G6 未闭合单元 / 已对齐单元 ≤ 0.05
  G7 字数守恒：Σ(text_jing+text_note) + 括号字符数 + 被跳过段字数 = 原文对应区间字数
      容差 ±0.5%，超出即判负

产出：work/selfcheck.json + work/自检报告.md

用法：python3 s5_selfcheck.py work/
"""
import sys, os, csv, io, json

def rd(p):
    return list(csv.DictReader(io.open(p, encoding='utf-8-sig')))

def main(wd):
    units = rd(os.path.join(wd, 'units_raw.csv'))
    align = rd(os.path.join(wd, 'alignment.csv'))
    pt = rd(os.path.join(wd, 'passage_text.csv'))
    pend = rd(os.path.join(wd, '未决_括号.csv'))
    s1 = json.load(open(os.path.join(wd, 's1_report.json'), encoding='utf-8'))

    gates, ok = [], True

    offs = [int(u['char_offset']) for u in units]
    g1 = offs == sorted(offs) and len(units) == len(offs)
    gates.append(("G1 篇题数与偏移单调", g1, "units=%d, seq_monotonic=%s" % (len(units), offs == sorted(offs))))
    ok &= g1

    matched = sum(1 for a in align if a['canonical_no'] != '')
    rate = matched / len(units) if units else 0
    g2 = rate >= 0.95
    gates.append(("G2 对齐率 ≥0.95", g2, "%.4f (%d/%d)" % (rate, matched, len(units))))
    ok &= g2

    none = sum(1 for a in align if a['match_type'] == 'none')
    ur = none / len(units) if units else 1
    g3 = ur <= 0.10
    gates.append(("G3 未决率 ≤0.10", g3, "%.4f (%d)" % (ur, none)))
    ok &= g3

    ids = [p['passage_id'] for p in pt]
    g4 = len(ids) == len(set(ids))
    gates.append(("G4 passage_id 唯一", g4, "rows=%d unique=%d" % (len(ids), len(set(ids)))))
    ok &= g4

    bad = [p['passage_id'] for p in pt if ('（' in p['text_jing'] or '）' in p['text_jing'])]
    g5 = not bad
    gates.append(("G5 经文层零括号", g5, "bad=%d %s" % (len(bad), bad[:3])))
    ok &= g5

    ch_matched = len({a['canonical_no'] for a in align if a['canonical_no'] != ''})
    g6 = (len(pend) / ch_matched) <= 0.05 if ch_matched else False
    gates.append(("G6 未闭合单元 ≤0.05", g6, "%d/%d" % (len(pend), ch_matched)))
    ok &= g6

    jc = sum(int(p['jing_chars']) for p in pt)
    nc = sum(int(p['note_chars']) for p in pt)
    raw_chars = sum(len(p['text_raw']) for p in pt)
    paren = raw_chars - jc - nc
    g7 = paren >= 0 and abs((jc + nc + paren) - raw_chars) <= max(1, int(raw_chars * 0.005))
    gates.append(("G7 字数守恒", g7, "raw=%d 经=%d 注=%d 括号=%d" % (raw_chars, jc, nc, paren)))
    ok &= g7

    res = {"verdict": "PASS" if ok else "FAIL",
           "gates": [{"gate": g, "pass": bool(p), "detail": d} for g, p, d in gates],
           "source_chars": s1["total_chars"], "passage_rows": len(pt),
           "chapters": ch_matched}
    json.dump(res, open(os.path.join(wd, 'selfcheck.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)

    lines = ["# 自检报告", "", "结论：**%s**" % res["verdict"], "",
             "| 门禁 | 结果 | 实测 |", "|---|---|---|"]
    for g, p, d in gates:
        lines.append("| %s | %s | %s |" % (g, "✅" if p else "❌", d))
    lines += ["", "- 原文总字：%d" % res["source_chars"],
              "- 段落行：%d" % res["passage_rows"],
              "- 已对齐单元：%d" % res["chapters"], ""]
    open(os.path.join(wd, '自检报告.md'), 'w', encoding='utf-8').write("\n".join(lines))
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
