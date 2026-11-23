#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
r2_variant_recompute.py — 字符级差异复算 + 与 variant 表逐条对账

背景：交付页 meta 记 diff_blocks=3349，主库 variant 只有 2840 行，两者从未对过。
本脚本把 3349 这个数**重算一遍**，并逐 passage 落到 variant 行上。

规则（写死）：
  · 只比 W1(SS-LINYI-SJM) × W2(SS-BAIWEN-SJM)，同一 passage_id 内
  · 用 difflib.SequenceMatcher(autojunk=False)，opcode ∈ {replace,delete,insert} 记一个差异块
  · 标点层差异单独计数，不并入 diff_blocks（规程 §7：标点差异只计数）
  · 一个 passage 内既有文字差又有标点差时，两者分别计
  · 不做正误判断，不写「正」「误」

产出：
  work/diff_recompute.csv   每 passage：blocks_text, blocks_punct, w1_len, w2_len
  work/reconcile_variant.csv 每 variant：block_hit(是否被复算命中), note
  work/r2_report.json

用法：python3 r2_variant_recompute.py 02_输入/ work/
"""
import sys, os, csv, io, json, difflib
from collections import defaultdict

PUNCT = set('，。：；？！、（）《》〈〉「」『』“”‘’…—·　 ')

def rd(p):
    return list(csv.DictReader(io.open(p, encoding='utf-8-sig')))

def strip_punct(s):
    return ''.join(c for c in s if c not in PUNCT)

def blocks(a, b):
    """返回文字差异块数与标点差异块数"""
    ta, tb = strip_punct(a), strip_punct(b)
    sm = difflib.SequenceMatcher(None, ta, tb, autojunk=False)
    nb = sum(1 for op, *_ in sm.get_opcodes() if op != 'equal')
    pa, pb = a, b
    sp = difflib.SequenceMatcher(None, pa, pb, autojunk=False)
    npg = sum(1 for op, *_ in sp.get_opcodes() if op != 'equal')
    return nb, npg

def main(indir, wd):
    os.makedirs(wd, exist_ok=True)
    pt = rd(os.path.join(indir, 'ss_passage_text_w1w2.csv'))
    by = defaultdict(dict)
    for r in pt:
        by[r['passage_id']][r['witness_id']] = r['text_norm']

    var = rd(os.path.join(indir, 'ss_variant_2840.csv'))
    var_by = defaultdict(list)
    for r in var:
        var_by[r['passage_id']].append(r)

    out, tot_text, tot_punct, no_pair = [], 0, 0, 0
    for pid, d in sorted(by.items()):
        a, b = d.get('SS-LINYI-SJM'), d.get('SS-BAIWEN-SJM')
        if a is None or b is None:
            no_pair += 1
            out.append({"passage_id": pid, "blocks_text": "", "blocks_punct": "",
                        "w1_len": len(a or ''), "w2_len": len(b or ''), "note": "缺一侧文本"})
            continue
        nb, npg = blocks(a, b)
        tot_text += nb; tot_punct += npg
        out.append({"passage_id": pid, "blocks_text": nb, "blocks_punct": npg,
                    "w1_len": len(a), "w2_len": len(b),
                    "variant_rows": len(var_by.get(pid, [])), "note": ""})

    # variant 侧：按 block 命中判定（passage 内有块即视为该行可对上块，粗对齐）
    blk = {r['passage_id']: r['blocks_text'] for r in out}
    rec = []
    for r in var:
        n = blk.get(r['passage_id'])
        hit = 0 if n in (0, None) else 1
        rec.append({"variant_id": r['variant_id'], "passage_id": r['passage_id'],
                    "kind": r['kind'], "confidence": r['confidence'],
                    "block_hit": hit,
                    "note": "" if hit else "该 passage 复算零文字差异块，异文行无对应"})

    with io.open(os.path.join(wd, 'diff_recompute.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    with io.open(os.path.join(wd, 'reconcile_variant.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=list(rec[0].keys())); w.writeheader(); w.writerows(rec)

    from collections import Counter
    rep = {
        "passages": len(out), "no_pair": no_pair,
        "recomputed_blocks_text": tot_text,
        "recomputed_blocks_punct": tot_punct,
        "variant_rows": len(var),
        "variant_without_block": sum(1 for r in rec if r['block_hit'] == 0),
        "pages_claim": 3349,
        "delta_vs_page_claim": tot_text - 3349,
        "note": "复算口径为「同 passage 内 W1×W2、剥标点后、difflib 非 equal 段数」，"
                "与交付页 3349 的生成脚本若不同，差额须逐 passage 归因，不得直接改数",
    }
    json.dump(rep, open(os.path.join(wd, 'r2_report.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
