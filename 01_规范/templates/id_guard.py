#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ID 前缀守门：检查库内所有文本 ID 是否落在本书命名空间内。

用法:
    python3 scripts/id_guard.py <db路径> <前缀>      # 前缀如 LS- / TS-
    python3 scripts/id_guard.py state/neijing_ls.db LS-

退出码: 0 全通过 / 1 发现越界 / 2 用法错误
规则见包内 merge_spec.md §1、§7。
"""
import sys
import sqlite3

# 表 -> 需要检查前缀的列
ID_COLUMNS = {
    "witness": ["witness_id"],
    "chapter": ["chapter_id"],
    "chapter_map": ["witness_id", "chapter_id"],
    "passage": ["passage_id", "chapter_id", "base_witness_id"],
    "passage_text": ["passage_id", "witness_id"],
    "variant": ["variant_id", "passage_id", "base_witness_id"],
    "variant_reading": ["variant_id", "witness_id"],
    # citation_id 用全局 C- 计数（跨书共用），不属书内命名空间，故不检查；
    # 但 chapter_id / passage_id 是外键，仍须查。
    "citation": ["chapter_id", "passage_id"],
    "review_queue": ["ref_id", "witness_id"],
    "fetch_log": ["witness_id"],
}

# variant_id 形如 V-LS-001-0007-01，前缀前多一个 V-
VARIANT_PREFIXED = {"variant_id", "citation_id"}


def check(db_path: str, prefix: str) -> int:
    con = sqlite3.connect(db_path)
    bad = []
    total = 0
    for table, cols in ID_COLUMNS.items():
        try:
            existing = {r[1] for r in con.execute(f"PRAGMA table_info({table})")}
        except sqlite3.Error:
            continue
        for col in cols:
            if col not in existing:
                continue
            q = f"SELECT DISTINCT {col} FROM {table} WHERE {col} IS NOT NULL AND {col} <> ''"
            for (val,) in con.execute(q):
                total += 1
                v = str(val)
                if col == "variant_id" and v.startswith("V-"):
                    v = v[2:]
                # review_queue.ref_id 历史上有非 ID 的自由文本（如「卷第十六」），不属命名空间，跳过
                if col == "ref_id" and not v.startswith(("SS-", "LS-", "TS-")):
                    continue
                if not v.startswith(prefix):
                    bad.append((table, col, str(val)))

    print(f"db        : {db_path}")
    print(f"前缀      : {prefix}")
    print(f"检查 ID 数: {total}")
    print(f"越界      : {len(bad)}")
    for t, c, v in bad[:30]:
        print(f"  BAD  {t}.{c} = {v}")
    if len(bad) > 30:
        print(f"  ... 另有 {len(bad) - 30} 条未列出")
    con.close()
    return 0 if not bad else 1


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    sys.exit(check(sys.argv[1], sys.argv[2]))
