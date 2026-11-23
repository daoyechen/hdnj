#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
r3_merge_precheck.py — 三库合并前置检查

三件事，全部可复算：
  1 字形：ss 用简体、ls/ts 用繁体，title_norm 不可直接 JOIN。本脚本只**检出**混用，
    不自动转换（转换表不可靠，会静默改字）。输出混用清单交主场裁定统一方向。
  2 已知错字：LS-001 title_norm 作「九锗十二原」，各影印本作「九針十二原」。
  3 主键碰撞：三库 chapter_id / witness_id 前缀是否越界；同名主键跨库是否重复。

产出：
  work/title_form.csv     每篇：work, chapter_id, title_norm, 是否含繁体形
  work/known_errors.csv   已登记错字清单
  work/pk_collision.csv   主键碰撞
  work/r3_report.json

用法：python3 r3_merge_precheck.py 02_输入/ work/
"""
import sys, os, csv, io, json
from collections import Counter

# 只收繁简形确有差异的字
TRAD = set("順氣陰陽臟腑經脈絡論說雜調養壽節應連環別異喬帶衛營補瀉傷熱風證診決穀從會際開關竅頭項頸脅脛維標變腸虛實針湯藥諸繆瘧腎膽癲癰嘔噦癥痙癇瘲腫脹滿積堅軟強遲數緩緊濇動勞損溫涼晝臥寢夢覺視聽聞聲鹹濃輕長後間處無為與於則謂遺敘髒癘頜聾爍療嗶蠱蟲傳類狀宮齒煩極亂黃楊驚衝結時內")

PREFIX = {'SS': '素问', 'LS': '灵枢', 'TS': '太素'}

def rd(p):
    return list(csv.DictReader(io.open(p, encoding='utf-8-sig')))

def main(indir, wd):
    os.makedirs(wd, exist_ok=True)
    forms, errs, pks = [], [], []

    for fn, work in (('ss_chapter.csv', '素问'), ('ls_chapter.csv', '灵枢'), ('ts_chapter.csv', '太素')):
        p = os.path.join(indir, fn)
        if not os.path.exists(p):
            continue
        rows = rd(p)
        for r in rows:
            t = r['title_norm']
            has_trad = any(c in TRAD for c in t)
            forms.append({"work": work, "chapter_id": r['chapter_id'],
                          "canonical_no": r['canonical_no'], "title_norm": t,
                          "has_trad_form": 1 if has_trad else 0,
                          "prefix_ok": 1 if r['chapter_id'].startswith(
                              {'素问': 'SS', '灵枢': 'LS', '太素': 'TS'}[work]) else 0})

    for r in forms:
        if r['chapter_id'] == 'LS-001' and '锗' in r['title_norm']:
            errs.append({"id": "LS-001", "field": "chapter.title_norm",
                         "current": r['title_norm'], "expected": "九針十二原",
                         "basis": "L1/L2 目录及 L1 卷一首叶作「九針十二原」；「锗」为「鍼/針」转录误",
                         "action": "改 title_norm 为 九針十二原，原值入 note，不静默覆盖"})

    # 主键碰撞：跨库同名
    ids = {}
    for fn, work in (('ss_chapter.csv', '素问'), ('ls_chapter.csv', '灵枢'), ('ts_chapter.csv', '太素')):
        p = os.path.join(indir, fn)
        if not os.path.exists(p):
            continue
        for r in rd(p):
            ids.setdefault(r['chapter_id'], set()).add(work)
    for k, v in sorted(ids.items()):
        if len(v) > 1:
            pks.append({"pk": k, "tables": ";".join(sorted(v)), "reason": "跨库同名主键"})
    bad_prefix = [f["chapter_id"] for f in forms if not f["prefix_ok"]]
    for b in bad_prefix:
        pks.append({"pk": b, "tables": "prefix_mismatch", "reason": "前缀与书不符"})

    with io.open(os.path.join(wd, 'title_form.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=list(forms[0].keys())); w.writeheader(); w.writerows(forms)
    with io.open(os.path.join(wd, 'known_errors.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=['id', 'field', 'current', 'expected', 'basis', 'action'])
        w.writeheader(); w.writerows(errs)
    with io.open(os.path.join(wd, 'pk_collision.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=['pk', 'tables', 'reason']); w.writeheader(); w.writerows(pks)

    by_work = Counter(f["work"] for f in forms)
    trad_by = Counter(f["work"] for f in forms if f["has_trad_form"])
    rep = {
        "chapters": dict(by_work),
        "chapters_with_trad_form": dict(trad_by),
        "form_mixed": len({1 for f in forms if f["has_trad_form"]}) == 1 and len(trad_by) > 1,
        "known_errors": len(errs),
        "pk_collisions": len(pks),
        "decision_needed": "title_norm 统一到简体还是繁体，须书面裁定后再合并；本脚本不转",
    }
    json.dump(rep, open(os.path.join(wd, 'r3_report.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
