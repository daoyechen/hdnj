#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""剥离灵枢 57 条正文字段（text_raw）里残留的行间小字括号。

背景：P11/P12 入库时 57 条的 text_raw 用了「含括号原文」（clean.txt 行），
      而小字已另存 passage_layer(note) 与 passage_note_site(86 处)。
      结果同一批小字在库里存了两份，站点正文里也带着「（音低）」。

做法：把「（…）」连同内容从 text_raw 删掉；删下的内容必须与 note 层逐字相等，
      否则不动该条（判不了就不改）。

用法：
    python3 04_数据/tools/strip_ls_inline_notes.py --dry-run
    python3 04_数据/tools/strip_ls_inline_notes.py --apply
"""
import argparse
import os
import re
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DB = os.path.join(ROOT, "04_数据", "db", "neijing.db")
WIT = "LS-JIAJING-TXT"
PAREN = re.compile(r"（([^（）]*)）")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    if not (a.dry_run or a.apply):
        ap.print_help()
        return 1

    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    rows = con.execute(
        "SELECT passage_id, text_raw FROM passage_text WHERE witness_id=? ORDER BY passage_id",
        (WIT,)).fetchall()
    note = {r["passage_id"]: (r["text"] or "") for r in con.execute(
        "SELECT passage_id, text FROM passage_layer WHERE witness_id=? AND layer='note'", (WIT,))}

    ok, skip = [], []
    for r in rows:
        raw = r["text_raw"] or ""
        if "（" not in raw:
            continue
        inner = "".join(PAREN.findall(raw))
        new = PAREN.sub("", raw)
        want = (note.get(r["passage_id"]) or "").strip()
        if inner.strip() != want:
            skip.append((r["passage_id"], inner, want))
            continue
        ok.append((r["passage_id"], raw, new, inner))

    print(f"待剥 {len(ok)} 条；跳过 {len(skip)} 条（小字与 note 层不符）")
    for pid, inner, want in skip[:5]:
        print(f"  SKIP {pid}: 正文字段={inner!r} note={want!r}")
    total_inner = sum(len(i) for _, _, _, i in ok)
    total_paren = sum(r.count("（") + r.count("）") for _, r, _, _ in ok)
    print(f"剥下小字 {total_inner} 字 + 括号 {total_paren} 个; 正文总减 {total_inner + total_paren} 字符")
    if a.dry_run:
        return 0

    for pid, raw, new, inner in ok:
        con.execute("UPDATE passage_text SET text_raw=? WHERE passage_id=? AND witness_id=?",
                    (new, pid, WIT))
    con.commit()
    left = con.execute("SELECT COUNT(*) FROM passage_text WHERE witness_id=? AND text_raw LIKE '%（%'",
                       (WIT,)).fetchone()[0]
    print(f"已更新 {len(ok)} 条；仍含括号 {left} 条")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
