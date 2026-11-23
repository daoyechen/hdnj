#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s2_split.py — 卷标记 / 篇题行抽取

输入：work/clean.txt（s1 产出，一行一段，UTF-8）
输出：work/units_raw.csv
  seq         篇题在文中的出现序（从 1 起）
  line_no     在 clean.txt 中的行号（1 起，= 段落号）
  char_offset 该行在全文中的字符偏移（可回溯）
  volume      最近的卷标记原字（如「卷第九·经脉之二」），无则空
  title_raw   篇题原字（不改写、不转换、不补字）
  para_from   该篇正文起始段号（篇题行 +1）
  para_to     该篇正文结束段号（下一个篇题行 -1，末篇到文件尾）
  body_chars  正文段合计字数

规则（写死，不许放宽）：
  R1 卷标记：整行以「卷第」开头，且不含句读
  R2 篇题行：整行长度 ≤ 8 字，不含句读与括注符号，非卷标记，非文件头尾的序跋行
  R3 序跋排除：位于全文前 3 段或后 3 段、且含「序」「遗文」「后序」者不计为篇题
  R4 不改写：title_raw 一律照录，繁简不转，异体不并

用法：python3 s2_split.py work/clean.txt work/
"""
import sys, os, re, csv, io, json

PUNCT = set('，。：；？！、（）《》〈〉「」『』“”‘’…—·')
SENT = set('。，：；？！、')
VOL_RE = re.compile(r'^卷第\S*')

def is_punct_free(s):
    return not any(c in PUNCT for c in s)

def main(clean, outdir):
    paras = [l.rstrip('\n') for l in open(clean, encoding='utf-8') if l.strip()]
    offsets, acc = [], 0
    for p in paras:
        offsets.append(acc)
        acc += len(p) + 1

    marks = []          # (idx, kind, text)
    for i, p in enumerate(paras):
        s = p.strip()
        # R1 卷标记：以「卷第」开头、不含句读。· 是卷与类名的分隔符，不算句读。
        if VOL_RE.match(s) and not any(c in SENT for c in s) and len(s) <= 20:
            marks.append((i, 'vol', s)); continue
        if len(s) <= 8 and is_punct_free(s):
            if (i < 3 or i >= len(paras) - 3) and re.search(r'序|遗文|遺文', s):
                continue
            marks.append((i, 'title', s))

    units = [(i, t) for i, k, t in marks if k == 'title']
    volof, volline = {}, {}
    cur = ''
    curline = None
    mi = 0
    for i in range(len(paras)):
        while mi < len(marks) and marks[mi][0] == i:
            if marks[mi][1] == 'vol':
                cur = marks[mi][2]
                curline = i
            mi += 1
        volof[i] = cur
        volline[i] = curline

    rows = []
    for n, (i, t) in enumerate(units, 1):
        nxt = units[n][0] if n < len(units) else len(paras)
        body = paras[i + 1:nxt]
        # 卷归属为「最近上溯卷标记」，距标记超过 150 段即标 suspect，交人抽验
        lag = (i - volline[i]) if volline[i] is not None else None
        rows.append({
            "seq": n, "line_no": i + 1, "char_offset": offsets[i],
            "volume": volof[i], "volume_line_no": volline[i],
            "volume_lag": lag,
            "volume_suspect": 1 if (lag is not None and lag > 150) else 0,
            "title_raw": t,
            "para_from": i + 2, "para_to": nxt,
            "body_chars": sum(len(x) for x in body),
        })

    os.makedirs(outdir, exist_ok=True)
    with io.open(os.path.join(outdir, 'units_raw.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

    rep = {"paragraphs": len(paras), "volume_marks": sum(1 for _, k, _ in marks if k == 'vol'),
           "title_lines": len(units), "total_body_chars": sum(r["body_chars"] for r in rows),
           "volume_suspect": sum(r["volume_suspect"] for r in rows),
           "rule": "R1 卷标记 / R2 篇题≤8字无标点 / R3 首尾序跋排除 / R4 照录不改"}
    json.dump(rep, open(os.path.join(outdir, 's2_report.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
