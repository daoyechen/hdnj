#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s4_emit.py — 经注分离 + 段落级结构化

规则（写死）：
  · 注文 = 全角圆括号「（…）」之内的全部文字；括号本身不计入任一层
  · 括号可跨段续；以 depth 计数，depth≠0 的段标 paren_open，单元末仍不为 0 则整单元进未决
  · 「平按：」是萧延平按语，属注文层，随注走，不单独提层
  · 经文层剥注后为空、且原文全是注的段，标 note_only=1，仍保留行但不计为经文条
  · 偏移一律指 clean.txt 全文偏移，可回溯

产出：
  work/passage_text.csv  passage_id, chapter_id, seq, text_raw, text_jing, text_note,
                         char_start, char_end, jing_chars, note_chars, paren_balanced, note_only
  work/未决_括号.csv      unit_seq, chapter_id, paragraph_no, reason, snippet

用法：python3 s4_emit.py work/clean.txt work/units_raw.csv work/alignment.csv work/
"""
import sys, os, csv, io, json

OPEN, CLOSE = '（', '）'
VOL_RE = __import__('re').compile(r'^卷第\S*')
SENT = set('。，：；？！、')

def is_vol_marker(s):
    s = s.strip()
    return bool(VOL_RE.match(s)) and not any(c in SENT for c in s) and len(s) <= 25

def split_note(s, depth):
    jing, note = [], []
    for ch in s:
        if ch == OPEN:
            depth += 1; continue
        if ch == CLOSE:
            depth = max(0, depth - 1); continue
        (note if depth else jing).append(ch)
    return ''.join(jing), ''.join(note), depth

def main(clean_p, units_p, align_p, outdir):
    paras = [l.rstrip('\n') for l in open(clean_p, encoding='utf-8') if l.strip()]
    offs, acc = [], 0
    for p in paras:
        offs.append(acc); acc += len(p) + 1

    units = {(int(r['seq'])): r for r in csv.DictReader(io.open(units_p, encoding='utf-8-sig'))}
    align = {int(r['seq']): r for r in csv.DictReader(io.open(align_p, encoding='utf-8-sig'))}

    rows, pend = [], []
    for sq in sorted(units):
        u, a = units[sq], align.get(sq)
        if not a or a['canonical_no'] == '':
            continue
        ch = "TS-%03d" % int(a['canonical_no'])
        p0, p1 = int(u['para_from']) - 1, int(u['para_to'])
        depth, seq = 0, 0
        open_at, open_snip = None, ''
        for pi in range(p0, p1):
            s = paras[pi]
            if is_vol_marker(s):
                continue                      # 卷标记是结构行，不入正文，也不影响括号配对
            prev_depth = depth
            j, n, depth = split_note(s, depth)
            if prev_depth == 0 and depth > 0:
                open_at, open_snip = pi + 1, s[:60]
            # 独立成段的「平按：」是萧延平按语，整段归注文层
            if s.strip().startswith('平按：'):
                n, j = n + j, ''
            seq += 1
            rows.append({
                "passage_id": "%s-%04d" % (ch, seq), "chapter_id": ch, "seq": seq,
                "text_raw": s, "text_jing": j, "text_note": n,
                "char_start": offs[pi], "char_end": offs[pi] + len(s),
                "jing_chars": len(j), "note_chars": len(n),
                "paren_balanced": 0 if depth else 1,
                "note_only": 1 if (len(j.strip()) == 0 and n.strip()) else 0,
            })
        if depth:
            pend.append({"unit_seq": sq, "chapter_id": ch, "paragraph_no": seq,
                         "open_para_no": open_at or "",
                         "reason": "括号在本单元内未闭合，depth=%d" % depth,
                         "snippet": open_snip})

    os.makedirs(outdir, exist_ok=True)
    with io.open(os.path.join(outdir, 'passage_text.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    with io.open(os.path.join(outdir, '未决_括号.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=['unit_seq', 'chapter_id', 'paragraph_no', 'open_para_no', 'reason', 'snippet'])
        w.writeheader(); w.writerows(pend)

    jc = sum(r['jing_chars'] for r in rows)
    nc = sum(r['note_chars'] for r in rows)
    rep = {"paragraphs": len(rows), "chapters": len({r['chapter_id'] for r in rows}),
           "jing_chars": jc, "note_chars": nc,
           "note_only_paragraphs": sum(r['note_only'] for r in rows),
           "unbalanced_units": len(pend),
           "unbalanced_rate": round(len(pend) / max(1, len({r['chapter_id'] for r in rows})), 4)}
    json.dump(rep, open(os.path.join(outdir, 's4_report.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
