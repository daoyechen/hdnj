#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 P14 r1.2 的 86 处行间小字位点入库（passage_note_site）。

来源：MUSE_P14_PATCH_r1_2_交付.zip → work/yinshi_sites_fixed.csv
      sha256 1802ab9da14e538a7efe79ecf6fb53af38725a2562aa990a780542c674c4c49f

做法：
  1. 新表 passage_note_site 存「一处一行」（条级以下的第一层）。
  2. passage_layer 的 note 行**不动**——它存的是连写态（音低音低），是历史真源；
     新表存位点，两者互不覆盖。校验：按条拼接 site.text 必须等于 passage_layer.text。
  3. 逐行校验 page 格式、note_kind/verdict 枚举。

用法：
    python3 04_数据/tools/load_p14_sites.py --csv <yinshi_sites_fixed.csv>
    python3 04_数据/tools/load_p14_sites.py --csv ... --dry-run
"""
import argparse
import csv
import os
import re
import sqlite3
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DB = os.path.join(ROOT, "04_数据", "db", "neijing.db")
WIT = "LS-JIAJING-TXT"
PAGE = re.compile(r"^p\d{3}[rl]?$")
KINDS = {"直音", "反切", "义训", "校记", "未定"}
VERDICTS = {"ok", "filled", "illegible", "retype"}

DDL = """
CREATE TABLE IF NOT EXISTS passage_note_site (
  passage_id    TEXT NOT NULL REFERENCES passage(passage_id),
  witness_id    TEXT NOT NULL REFERENCES witness(witness_id),
  site_no       INTEGER NOT NULL,              -- 条内第几处，1 起
  anchor_before TEXT,                          -- 定位锚：该处前 10 字
  anchor_after  TEXT,
  text          TEXT NOT NULL,                 -- 该处小字（照录）
  page          TEXT,                          -- 影印页位 p###r / p###l
  note_kind     TEXT CHECK (note_kind IN ('直音','反切','义训','校记','未定')),
  verdict       TEXT CHECK (verdict IN ('ok','filled','illegible','retype')),
  evidence      TEXT,
  source_pack   TEXT,                          -- 出处包号
  PRIMARY KEY (passage_id, witness_id, site_no)
);
CREATE INDEX IF NOT EXISTS ix_pns_page ON passage_note_site(page);
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    rows = list(csv.DictReader(open(a.csv, encoding="utf-8-sig")))
    errs = []
    if len(rows) != 86:
        errs.append(f"行数 {len(rows)} ≠ 86")
    by = defaultdict(list)
    for r in rows:
        if not PAGE.match((r["page"] or "").strip()):
            errs.append(f"{r['passage_id']}#{r['site_no']} page 非法 {r['page']!r}")
        if (r["note_kind"] or "").strip() not in KINDS:
            errs.append(f"{r['passage_id']}#{r['site_no']} note_kind 非法")
        if (r["verdict"] or "").strip() not in VERDICTS:
            errs.append(f"{r['passage_id']}#{r['site_no']} verdict 非法")
        by[r["passage_id"]].append((int(r["site_no"]), r["text_now"]))
    if errs:
        print("校验失败：", *errs[:10], sep="\n  ")
        return 1

    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    # 与 passage_layer 连写态逐条比对
    bad = []
    for pid, arr in by.items():
        got = "".join(t for _, t in sorted(arr))
        want = con.execute(
            "SELECT text FROM passage_layer WHERE passage_id=? AND witness_id=? AND layer='note'",
            (pid, WIT)).fetchone()
        if not want or got != (want["text"] or "").strip():
            bad.append(pid)
    if bad:
        print(f"拼接与 passage_layer 不一致 {len(bad)} 条：{bad[:5]}")
        return 1
    print(f"拼接校验：{len(by)} 条 / 86 处，与 passage_layer 逐字一致")

    if a.dry_run:
        print("dry-run，未写库")
        return 0

    con.executescript(DDL)
    src = "P14_LS_YINSHI_20261127_r1.2"
    con.execute("DELETE FROM passage_note_site WHERE witness_id=? AND source_pack=?", (WIT, src))
    for r in rows:
        con.execute(
            "INSERT INTO passage_note_site (passage_id,witness_id,site_no,anchor_before,anchor_after,"
            "text,page,note_kind,verdict,evidence,source_pack) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (r["passage_id"], WIT, int(r["site_no"]), r["anchor_before"], r["anchor_after"],
             r["text_now"], r["page"].strip(), r["note_kind"], r["verdict"], r["evidence"], src))
    con.commit()
    n = con.execute("SELECT COUNT(*) FROM passage_note_site WHERE witness_id=?", (WIT,)).fetchone()[0]
    pages = con.execute("SELECT COUNT(DISTINCT page) FROM passage_note_site WHERE witness_id=?", (WIT,)).fetchone()[0]
    print(f"已入库：{n} 处 / {pages} 个页位")
    for r in con.execute("""SELECT note_kind, COUNT(*) c FROM passage_note_site
                            WHERE witness_id=? GROUP BY note_kind ORDER BY c DESC""", (WIT,)):
        print(f"  {r['note_kind']}: {r['c']}")
    for r in con.execute("""SELECT verdict, COUNT(*) c FROM passage_note_site
                            WHERE witness_id=? GROUP BY verdict""", (WIT,)):
        print(f"  {r['verdict']}: {r['c']}")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
