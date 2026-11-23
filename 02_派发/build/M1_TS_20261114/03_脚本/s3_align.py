#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s3_align.py — 把 B1 抽出的 173 个篇题对到库内 180 个 canonical_no

匹配规则（写死，按优先级）：
  A 精确：title_raw == title_simp_hint            → exact
  B 包含：title_raw 是 hint 的子串或反之（长度差≤1）→ contains
  C 顺序：无字面对应时，按前后已确定锚点做单调插值 → seq_infer
  D 其余：留空，进 gaps.csv                        → none

硬约束：输出的 canonical_no 必须单调递增，否则整条作废进 gaps。

产出：
  work/alignment.csv   每个 unit 一行：seq, canonical_no, match_type, note
  work/gaps.csv        canonical_no 无对应 unit 的行（缺篇清单）
  work/s3_report.json

用法：python3 s3_align.py work/units_raw.csv 02_输入/ts_title_hint.csv work/
"""
import sys, os, csv, io, json

def read_csv(p):
    return list(csv.DictReader(io.open(p, encoding='utf-8-sig')))

def main(units_p, hint_p, outdir):
    units = read_csv(units_p)
    hint = read_csv(hint_p)
    hint_by_simp = {r['title_simp_hint']: int(r['canonical_no']) for r in hint}
    hint_nos = sorted(int(r['canonical_no']) for r in hint)

    # A/B 字面匹配
    cand = []
    for u in units:
        raw = u['title_raw']
        if raw in hint_by_simp:
            cand.append((int(u['seq']), hint_by_simp[raw], 'exact', ''))
            continue
        hit = None
        for s, no in hint_by_simp.items():
            if raw and (raw in s or s in raw) and abs(len(raw) - len(s)) <= 1:
                hit = no; break
        cand.append((int(u['seq']), hit, 'contains' if hit else None, ''))

    # C 单调插值：在两个已定锚点之间，按 order 平均分配
    anchored = [(i, c[1]) for i, c in enumerate(cand) if c[1] is not None]
    seqs = [c[0] for c in cand]

    def infer(idx):
        prev = next(((i, n) for i, n in reversed(anchored) if i < idx), None)
        nxt = next(((i, n) for i, n in anchored if i > idx), None)
        if prev and nxt:
            span_u = nxt[0] - prev[0]
            span_c = nxt[1] - prev[1]
            if span_c == span_u and span_c > 0:
                return prev[1] + (idx - prev[0])
        if prev and not nxt:
            return prev[1] + (idx - prev[0])
        if nxt and not prev:
            return nxt[1] - (nxt[0] - idx)
        return None

    rows = []
    for i, (sq, no, how, note) in enumerate(cand):
        if no is None:
            g = infer(i)
            if g is not None and g in hint_nos:
                no, how = g, 'seq_infer'
        rows.append({"seq": sq, "canonical_no": "" if no is None else no,
                     "match_type": how or "none", "title_raw": units[i]['title_raw'],
                     "note": note})

    # 单调性校验：违反者一律降为 none
    last = 0
    for r in rows:
        if r['canonical_no'] == "":
            continue
        if int(r['canonical_no']) <= last:
            r['note'] = "单调性冲突，降为未定"
            r['canonical_no'] = ""
            r['match_type'] = 'none'
        else:
            last = int(r['canonical_no'])

    used = {int(r['canonical_no']) for r in rows if r['canonical_no'] != ""}
    gaps = [{"canonical_no": n, "title_norm_trad": h['title_norm_trad'],
             "title_simp_hint": h['title_simp_hint'], "reason": "无对应篇题"}
            for h in hint for n in [int(h['canonical_no'])] if n not in used]

    os.makedirs(outdir, exist_ok=True)
    with io.open(os.path.join(outdir, 'alignment.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    with io.open(os.path.join(outdir, 'gaps.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=['canonical_no', 'title_norm_trad', 'title_simp_hint', 'reason'])
        w.writeheader(); w.writerows(gaps)

    from collections import Counter
    stat = Counter(r['match_type'] for r in rows)
    rep = {"units": len(rows), "canonical_total": len(hint),
           "matched": len(used), "gaps": len(gaps),
           "by_type": dict(stat),
           "undetermined_rate": round(stat.get('none', 0) / len(rows), 4) if rows else None}
    json.dump(rep, open(os.path.join(outdir, 's3_report.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3])
