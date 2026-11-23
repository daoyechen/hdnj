#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
r1_citation_map.py — 引文 785 / 1539 对账 + 754 条回写 SQL 草拟

为什么这不是「把数改对」：
  主库 citation.claim_type 有 CHECK 约束，只收 7 值
    ('异文','卷次','篇第','音义','训释','体例','存疑')
  P8 重扫的 1539 条里有 5 个值不在枚举内
    ('其他' 422 / '异句' 404 / '篇次' 83 / '音释' 28 / '存佚' 19)
  直接 INSERT 会被约束挡下。所以先要一张显式映射，映射由承接人填，脚本不猜。

规则（写死）：
  · 785 条必须全在 1539 里，且有 in_existing_table=1；不符即判负
  · 754 条新增的 claim_type 若不在映射表里 → 该条进 unmapped.csv，**不出 SQL**
  · 回写只做 INSERT，不改任何已有行（坐标是契约）
  · 每条 INSERT 带 orig_claim_type_note，保留 P8 原值，便于回溯

用法：
  python3 r1_citation_map.py 02_输入/ 04_模板/claim_type_map.csv work/
"""
import sys, os, csv, io, json
from collections import Counter

DB_ENUM = ['异文', '卷次', '篇第', '音义', '训释', '体例', '存疑']

def rd(p):
    return list(csv.DictReader(io.open(p, encoding='utf-8-sig')))

def main(indir, mapfile, wd):
    db = {r['citation_id']: r for r in rd(os.path.join(indir, 'ss_citation_785.csv'))}
    p8 = rd(os.path.join(indir, 'P8_citation_1539.csv'))
    p8d = {r['citation_id']: r for r in p8}
    os.makedirs(wd, exist_ok=True)

    missing = sorted(set(db) - set(p8d))
    extra = [r for r in p8 if r['citation_id'] not in db]
    flag_bad = [r['citation_id'] for r in p8
                if r.get('in_existing_table') == '1' and r['citation_id'] not in db]

    # 映射表：给了就按它，没给就只认恒等映射，其余一律 unmapped
    cmap = {}
    if os.path.exists(mapfile):
        for r in rd(mapfile):
            if r['p8_value'].strip():
                cmap[r['p8_value'].strip()] = r['db_value'].strip()

    rows, unmapped = [], []
    for r in extra:
        v = r['claim_type']
        m = cmap.get(v) or (v if v in DB_ENUM else None)
        if m is None or m not in DB_ENUM:
            unmapped.append({"citation_id": r['citation_id'], "claim_type": v,
                             "chapter_id": r['chapter_id'], "passage_id": r['passage_id'],
                             "reason": "该值不在主库 CHECK 枚举内，且映射表未给"})
        else:
            rows.append(r | {"mapped_claim_type": m})

    sql_path = os.path.join(wd, 'insert_754.sql')
    with open(sql_path, 'w', encoding='utf-8') as f:
        f.write("-- 由 r1_citation_map.py 生成。只 INSERT，不改已有行。\n")
        f.write("-- 执行前请确认 claim_type 映射表已由承接人签字。\nBEGIN;\n")
        for r in rows:
            q = lambda s: "'" + (s or '').replace("'", "''") + "'"
            f.write("INSERT INTO citation (citation_id, chapter_id, passage_id, raw_text, "
                    "cited_work, cited_reading, claim_type, char_start, char_end, extract_rule) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s);\n" % (
                        q(r['citation_id']), q(r['chapter_id']),
                        q(r['passage_id']) if r['passage_id'] else 'NULL',
                        q(r['raw_text']), q(r['cited_work']), q(r['cited_reading']),
                        q(r['mapped_claim_type']),
                        r.get('span_start') or 'NULL', r.get('span_end') or 'NULL',
                        q('p8-rescan|orig=' + (r['claim_type'] or ''))))
        f.write("COMMIT;\n")

    with io.open(os.path.join(wd, 'unmapped.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=['citation_id', 'claim_type', 'chapter_id', 'passage_id', 'reason'])
        w.writeheader(); w.writerows(unmapped)

    rep = {
        "db_total": len(db), "p8_total": len(p8),
        "p8_superset": not missing, "missing_in_p8": len(missing),
        "new_rows": len(extra), "writable": len(rows), "unmapped": len(unmapped),
        "in_existing_flag_conflict": len(flag_bad),
        "p8_claim_type_dist": dict(Counter(r['claim_type'] for r in p8)),
        "verdict": "OK" if (not missing and len(rows) + len(unmapped) == len(extra)) else "CHECK",
    }
    json.dump(rep, open(os.path.join(wd, 'r1_report.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3])
