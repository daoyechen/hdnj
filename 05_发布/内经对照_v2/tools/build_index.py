#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""黄帝内经 · 三书对照站点数据编译器

产出 GitHub Pages / 静态服务器可直接 fetch 的 data/：
    data/suwen.json     素问   1930 条 × 2 版（W1 底本 + W2 白文，W3 遗篇仅二篇）
    data/lingshu.json   灵枢    839 段 × 单版正文 + 3 影印见证篇级矩阵
    data/taisu.json     太素   1461 段 × 经文/注文两层 + 与素问同文 123 段
    data/zones.json     三区合并（index.html 取这个）
    data/manifest.json  统计 / sha256 / 生成时间

index.html 是静态模板，本工具只产数据，不改模板。

用法：
    python3 tools/build_index.py --check    只检查，需重编时退出码 2
    python3 tools/build_index.py            有变化才编译
    python3 tools/build_index.py --force    强制重编

设计约束（与项目规程一致）：
  · 素问：直接取 04_数据/viewer/suwen_src.json（由旧单文件版 DATA 抽出的对齐结果），
          不重新对齐——那套对齐已通过 1275 条渲染零误差复核。
  · 灵枢：从 03_任务流/30_待验/20261114_收件/B_文本源可直接转录/B2_灵枢_白文81篇.txt 切分。
          包内第 0–99 行为目录，第 100 行起为正文，篇题独占一行。**只此一版正文**，
          故该区不设多版对照，只给单版阅读 + 篇级见证矩阵。
  · 太素：从 B1_太素_杨上善注_萧延平校_全文.txt 切分并做经注分离（全角括号内为注，
          段首「平按：」整段归注）。**只此一版正文**，对照轴是经/注两层与跨书同文。

每条都带来源标记，页面「体例说明」逐项写明，不假装有校勘。
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sqlite3
import sys

B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(B))          # 项目根
DB = os.path.join(ROOT, "04_数据", "db")
VIEWER = os.path.join(ROOT, "04_数据", "viewer")
DAIYAN = os.path.join(ROOT, "03_任务流", "30_待验", "20261114_收件", "B_文本源可直接转录")
DATA = os.path.join(B, "data")
MANIFEST = os.path.join(DATA, "manifest.json")
BUILDER_VERSION = "1.0"

B2 = os.path.join(DAIYAN, "B2_灵枢_白文81篇.txt")
B1 = os.path.join(DAIYAN, "B1_太素_杨上善注_萧延平校_全文.txt")
SUWEN_SRC = os.path.join(VIEWER, "suwen_src.json")
TAISU_PT = os.path.join(VIEWER, "taisu_passages.csv")


# ───────────────────────── 通用 ─────────────────────────
def digest(obj):
    s = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def fsha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def load_txt(p):
    raw = open(p, "rb").read()
    for enc in ("utf-8-sig", "gb18030", "utf-8"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    raise RuntimeError("编码无法识别：" + p)


def q(sql, db="neijing_ss.db"):
    con = sqlite3.connect(os.path.join(DB, db))
    con.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in con.execute(sql)]
    finally:
        con.close()


# ───────────────────────── 素问 ─────────────────────────
def build_suwen():
    d = json.load(open(SUWEN_SRC, encoding="utf-8"))
    # 旧版 it: {i, ch, sq, a, b, tt, d[{a0,a1,b0,b1,k}], m2, q}
    # 新版: {n, pian, s(=a), v{W2:{ok,cf,t,d}}, _id}
    CF = {"exact": "高置信", "fuzzy": "中置信", "missing": "低置信", "ambiguous": "低置信"}
    chmap = {c["id"]: c for c in d["chs"]}
    items = []
    for k, it in enumerate(d["it"], 1):
        a, b = it.get("a") or "", it.get("b") or ""
        blocks = it.get("d") or []
        db_marks = b
        # 在 b 上插入【】：按 b0/b1 从后往前插，避免位移
        if blocks:
            arr = list(b)
            for bl in sorted(blocks, key=lambda x: -int(x.get("b0", 0))):
                b0, b1 = int(bl.get("b0", 0)), int(bl.get("b1", 0))
                if b0 >= 0 and b1 >= b0 and b1 <= len(arr):
                    arr[b0:b1] = ["【"] + arr[b0:b1] + ["】"]
            db_marks = "".join(arr)
        ch = chmap.get(it.get("ch"), {})
        traw = (it.get("tt") or "").strip()          # W1 篇题原文
        # 分组键一律取章节表 title_norm：各见证篇题有繁简/异写差异，
        # 用原文分组会把同一篇拆成两组（旧版踩过）。
        ttl = ch.get("t") or re.sub(r"篇第[一二三四五六七八九十百]+$", "", traw)
        # 59 条为篇题行：W1 在此条只存篇题，正文为空。底本栏应显示篇题原文，
        # 不能留空——留空会让人以为「本版无此条」，实际是「此条即篇题」。
        head = 0
        if not a.strip() and traw:
            a, head = traw, 1
        cf = CF.get(it.get("m2") or "", "中置信")
        cell = {"ok": 1, "cf": cf if blocks else "高置信",
                "t": b, "d": db_marks if blocks else b}
        if it.get("m2") == "missing":
            cell = {"ok": 0, "rs": "本版脱此条", "ev": "W2 白文本在此条位置无对应文本（对齐结果 missing）"}
        # 遗篇：仅 2 篇有正文
        yp = "present" if it.get("ch") in ("SS-072", "SS-073") else "absent"
        v3 = ({"ok": 1, "cf": "高置信", "t": "", "d": ""} if yp == "present"
              else {"ok": 0, "rs": "遗篇仅存二篇", "ev": "W3 只涵盖刺法论、本病论二篇，其余七十九篇无此本"})
        items.append({
            "n": k, "id": it.get("i"), "ch": it.get("ch"), "sq": it.get("sq"),
            "pian": ttl, "s": a,
            "v": {"W2 白文本": cell, "W3 遗篇": v3},
            "nb": len(blocks), "head": head,
        })
    # W3 正文回填（遗篇二篇逐条）
    try:
        w3 = q("select passage_id, text_raw from passage_text where witness_id='SS-YIPIAN-SJM'", "neijing_ss.db")
        w3m = {r["passage_id"]: r["text_raw"] for r in w3}
        for it in items:
            if it["id"] in w3m:
                it["v"]["W3 遗篇"] = {"ok": 1, "cf": "高置信", "t": w3m[it["id"]],
                                     "d": w3m[it["id"]]}
    except Exception:
        pass

    # 注文层：passage_layer note（王冰注 + 新校正），2026-11-27 入库，5,974 段按条拼成 1,466 条
    notes = {}
    try:
        nt = q("select passage_id, text from passage_layer where layer='note' and witness_id='SS-LINYI-SJM'",
               "neijing_ss.db")
        ntm = {r["passage_id"]: r["text"] for r in nt}
        for it in items:
            if it["id"] in ntm:
                notes[str(it["n"])] = {"王冰注 · 新校正": ntm[it["id"]]}
    except Exception:
        notes = {}

    vers = ["W2 白文本", "W3 遗篇"]
    stats = {}
    for v in vers:
        hit = sum(1 for it in items if it["v"][v]["ok"])
        dif = sum(1 for it in items if it["v"][v]["ok"] and "【" in (it["v"][v].get("d") or ""))
        stats[v] = {"hit": hit, "diff": dif, "miss": len(items) - hit}
    diff_items = sum(1 for it in items if "【" in (it["v"]["W2 白文本"].get("d") or ""))
    return {
        "id": "SS", "name": "素问", "title": "《素问》多版本对照",
        "sub": f"{len(items)} 条 × {len(vers)} 版",
        "data": {
            "vers": vers,
            "baseLabel": "W1 王冰注本（林亿校本转录）",
            "items": items,
            "notes": notes,
            "chapters": [{"id": c["id"], "no": c["no"], "t": c["t"], "vol": c.get("vol"), "st": c.get("st")}
                         for c in d["chs"] if c["w"] == "素问"],
            "cm": d.get("cm", {}),
            "cits": d.get("ci", []),
            "wshort": {w["id"]: w.get("short") or w["id"] for w in d.get("ws", [])},
            "tv": d.get("tv", []),
            "vols": d.get("st", []),
            "tp": d.get("tp", []),
            "cov": d.get("cov", []),
            "review": d.get("bl", []),
            "stats": stats,
            "expect": len(items),
            "diffItems": diff_items,
            "skel": {"id": "suwen", "名称": "素问 81 篇 1930 条", "编号空间": "SS",
                     "条数": len(items), "分层": True, "子层": "段落（发言标记/句读切分）"},
            "caveat": "素问是本项目唯一做出逐字对照的一书：底本 W1（王冰注本转录）对 W2（白文本）。"
                      "两位见证的原字皆为繁体，页面照录不转简体。"
                      "W3 遗篇只涵盖刺法论、本病论二篇，故其余七十九篇一律标「此版无」。",
        },
    }


# ───────────────────────── 灵枢 ─────────────────────────
def build_lingshu():
    lines = [l.strip() for l in load_txt(B2).splitlines() if l.strip()]
    first = lines.index("九针十二原第一法天") if "九针十二原第一法天" in lines else 100
    start = first
    chapters = q("select chapter_id, canonical_no, title_norm from chapter order by canonical_no",
                 "neijing_ls.db")
    # 篇题行：名 + 第X + 至多 3 字的小注（如「九针十二原第一法天」）
    ttl_re = re.compile(r"^([\u4e00-\u9fa5]{2,7})第([一二三四五六七八九十百]+)(.{0,3})$")
    marks = [(i, lines[i]) for i in range(start, len(lines))
             if ttl_re.match(lines[i]) and len(lines[i]) <= 12]
    # 目录（用于核对缺篇）
    toc = [l for l in lines[4:start] if ttl_re.match(l) and len(l) <= 12]

    items, chap_list = [], []
    for k, (li, ttl) in enumerate(marks):
        nxt = marks[k + 1][0] if k + 1 < len(marks) else len(lines)
        body = [l for l in lines[li + 1:nxt] if l]
        name = ttl_re.match(ttl).group(1)
        ch = chapters[k] if k < len(chapters) else {"chapter_id": "LS-%03d" % (k + 1),
                                                    "canonical_no": k + 1, "title_norm": name}
        chap_list.append({"id": ch["chapter_id"], "no": ch["canonical_no"],
                          "t": ch["title_norm"], "vol": None, "st": "jing",
                          "title_witness": ttl, "paras": len(body)})
        for j, para in enumerate(body, 1):
            items.append({
                "n": len(items) + 1, "id": "%s-%03d" % (ch["chapter_id"], j),
                "ch": ch["chapter_id"], "sq": j,
                "pian": ch["title_norm"], "s": para, "v": {}, "nb": 0,
            })
    # 缺篇：目录有、正文篇题行没有
    got = {re.match(r"^(.+?)第", m[1]).group(1) for m in marks}
    gaps = [{"t": re.match(r"^(.+?)第", t).group(1), "toc": t,
             "reason": "该篇篇题在转录件正文中未独立成行，无法机械定位边界；其段落已并入前一单元"}
            for t in toc if re.match(r"^(.+?)第", t).group(1) not in got]

    fac = [
        ("明刊二十四卷（丹波元堅舊藏）", "影印在库（464 MB），未转录"),
        ("明嘉靖十二卷（史崧校释）", "影印在库（122 MB），未转录"),
        ("灵枢电子本（書簡目）", "库内登记 3 行见证，正文未入库"),
    ]
    for it in items:
        it["v"] = {nm: {"ok": 0, "rs": "无转录文本", "ev": ev} for nm, ev in fac}
    return {
        "id": "LS", "name": "灵枢", "title": "《灵枢》正文与篇级",
        "sub": f"{len(chap_list)} / 81 篇 × {len(items)} 段",
        "data": {
            "vers": [nm for nm, _ in fac],
            "baseLabel": "灵枢白文本（待验区 B2，未验收）",
            "items": items, "notes": {}, "chapters": chap_list,
            "cm": {}, "cits": [], "tv": [], "vols": [], "tp": [], "cov": [],
            "review": q("select * from review_queue", "neijing_ls.db"),
            "stats": {nm: {"hit": 0, "diff": 0, "miss": len(items)} for nm, _ in fac},
            "expect": len(items), "diffItems": 0, "gaps": gaps,
            "skel": {"id": "lingshu", "名称": "灵枢 81 篇", "编号空间": "LS",
                     "条数": len(items), "分层": True, "子层": "段落（原书分段）"},
            "caveat": "本区只有一版正文（B2 白文本，来源待验区，未经验收）。"
                      "三个影印见证在库但未转录，故不构成多版对照。"
                      f"目录 81 篇中 {len(gaps)} 篇的篇题在转录件里未独立成行，"
                      "无法机械定位，已在「篇级」页单列。",
        },
    }


# ───────────────────────── 太素 ─────────────────────────
OPEN, CLOSE = "（", "）"
VOL_RE = re.compile(r"^卷第\S*")
SENT = set("。，：；？！、")


def is_vol(s):
    s = s.strip()
    return bool(VOL_RE.match(s)) and not any(c in SENT for c in s) and len(s) <= 25


def split_note(s, depth):
    j, n = [], []
    for ch in s:
        if ch == OPEN:
            depth += 1
            continue
        if ch == CLOSE:
            depth = max(0, depth - 1)
            continue
        (n if depth else j).append(ch)
    return "".join(j), "".join(n), depth


def build_taisu():
    """太素取自 M1 包（m1-ts-20261114）主场参考跑：经注分离已过 7 道门禁，
    不在本工具里另写一套口径，直接读其 passage_text.csv。"""
    import csv
    import io
    rows = list(csv.DictReader(io.open(TAISU_PT, encoding="utf-8-sig")))
    chapters = q("select chapter_id, canonical_no, title_norm from chapter order by canonical_no",
                 "neijing_ts.db")
    chname = {c["chapter_id"]: c["title_norm"] for c in chapters}
    chno = {c["chapter_id"]: c["canonical_no"] for c in chapters}
    chap_list, items, notes = [], [], {}
    seen = set()
    for r in rows:
        chid = r["chapter_id"]
        if chid not in seen:
            seen.add(chid)
            chap_list.append({"id": chid, "no": chno.get(chid),
                              "t": chname.get(chid, ""), "vol": None, "st": "other"})
        jing = (r["text_jing"] or "").strip()
        note = (r["text_note"] or "").strip()
        if not (jing or note):
            continue
        n = len(items) + 1
        items.append({"n": n, "id": r["passage_id"], "ch": chid, "sq": int(r["seq"]),
                      "pian": chname.get(chid, ""), "s": jing, "v": {}, "nb": 0,
                      "no": 1 if r["note_only"] == "1" else 0})
        if note:
            notes[str(n)] = {"杨上善注 · 萧延平按": note}
    tp = []
    pp = os.path.join(ROOT, "04_数据", "raw_tables", "P9_parallel_passages.csv")
    if os.path.exists(pp):
        for r in csv.DictReader(io.open(pp, encoding="utf-8-sig")):
            tp.append(r)
    return {
        "id": "TS", "name": "太素", "title": "《太素》经文与注",
        "sub": f"{len(chap_list)} 单元 × {len(items)} 段",
        "data": {
            "vers": [],
            "baseLabel": "经文层（B1 萧延平校本，待验区；经注分离见 M1 包）",
            "items": items, "notes": notes, "chapters": chap_list,
            "cm": {}, "cits": [], "tv": [], "vols": [], "tp": tp, "cov": [],
            "review": q("select * from review_queue", "neijing_ts.db"),
            "stats": {}, "expect": len(items), "diffItems": 0, "gaps": [],
            "skel": {"id": "taisu", "名称": "太素 30 卷 180 子目", "编号空间": "TS",
                     "条数": len(items), "分层": True, "子层": "段落（转录件分段）"},
            "caveat": "本区只有一版正文，且来自待验区文本（未验收）。对照轴不是版本，"
                      "而是经文层与注文层；另有与素问的高置信同文段可查。"
                      "注文 295,990 字 vs 经文 110,129 字 —— 太素本就是注本体。",
        },
    }


# ───────────────────────── 主流程 ─────────────────────────
def assemble():
    zones = [build_suwen(), build_lingshu(), build_taisu()]
    zones[0]["title"] = "《黄帝内经》三书对照"
    return zones


def stat_of(z):
    d = z["data"]
    return {"条数": len(d["items"]), "篇章": len(d["chapters"]),
            "版本": len(d["vers"]), "注文": len(d.get("notes") or {}),
            "异文条": d.get("diffItems", 0)}


def load_manifest():
    return json.load(open(MANIFEST, encoding="utf-8")) if os.path.exists(MANIFEST) else None


def assess():
    zones = assemble()
    old = load_manifest()
    files = {}
    for z in zones:
        k = FN[z["id"]]
        files[k] = {"path": os.path.join(DATA, k + ".json"), "zone": z}
    files["zones"] = {"path": os.path.join(DATA, "zones.json"), "zone": None}

    changed, rows = [], []
    for k, f in files.items():
        cur = (digest(f["zone"]) if f["zone"] else digest(zones))
        prev = ((old or {}).get("packages", {}).get(k) or {}).get("sha256")
        ok = os.path.exists(f["path"]) and (old or {}).get("packages", {}).get(k, {}).get("file_sha256") == fsha(f["path"])
        ch = (old is None) or (prev != cur) or (not ok)
        if ch:
            changed.append(k)
        rows.append({"key": k, "name": (f["zone"]["name"] if f["zone"] else "三区合并"),
                     **(stat_of(f["zone"]) if f["zone"] else {"条数": "—", "篇章": "—",
                                                              "版本": "—", "注文": "—", "异文条": "—"}),
                     "sha": cur[:12] if f["zone"] else "—", "changed": ch})
    return bool(changed), rows, zones


FN = {"SS": "suwen", "LS": "lingshu", "TS": "taisu"}


def build(zones):
    os.makedirs(DATA, exist_ok=True)
    # 站点模板用 data.name 显示「当前区」，但 name 只在 zone 顶层，补一份进 data
    for _z in zones:
        if isinstance(_z.get("data"), dict):
            _z["data"]["name"] = _z.get("name", "")
    for z in zones:
        k = FN[z["id"]]
        json.dump(z["data"], open(os.path.join(DATA, k + ".json"), "w", encoding="utf-8"),
                  ensure_ascii=False, separators=(",", ":"))
    json.dump(zones, open(os.path.join(DATA, "zones.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    man = {"builder": "tools/build_index.py v" + BUILDER_VERSION, "generated": now,
           "packages": {}}
    for z in zones:
        k = FN[z["id"]]
        p = os.path.join(DATA, k + ".json")
        man["packages"][k] = {"name": z["name"], **stat_of(z), "sha256": digest(z),
                              "file": "data/" + k + ".json", "file_sha256": fsha(p),
                              "file_bytes": os.path.getsize(p)}
    p = os.path.join(DATA, "zones.json")
    man["packages"]["zones"] = {"name": "三区合并", "sha256": digest(zones),
                                "file": "data/zones.json", "file_sha256": fsha(p),
                                "file_bytes": os.path.getsize(p)}
    json.dump(man, open(MANIFEST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return man


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    for p in (SUWEN_SRC, B2, TAISU_PT):
        if not os.path.exists(p):
            print("缺少源数据：" + p, file=sys.stderr)
            return 1
    need, rows, zones = assess()
    if a.json:
        print(json.dumps({"need_build": need, "packages": rows}, ensure_ascii=False, indent=1))
    else:
        print(f"{'包':<10}{'条数':>7}{'篇章':>6}{'版本':>5}{'注文':>6}{'异文':>6}  {'sha':<13}状态")
        for r in rows:
            print(f"{r['name']:<10}{str(r['条数']):>7}{str(r['篇章']):>6}{str(r['版本']):>5}"
                  f"{str(r['注文']):>6}{str(r['异文条']):>6}  {r['sha']:<13}"
                  f"{'★ 需编译' if r['changed'] else '未变'}")
        print("\n结论：" + ("需要编译" if need else "已是最新"))
    if a.check:
        return 2 if need else 0
    if not need and not a.force:
        return 0
    man = build(zones)
    tot = sum(v["file_bytes"] for v in man["packages"].values())
    print(f"\n已编译：data/ 共 {tot/1048576:.1f} MB")
    for k, v in man["packages"].items():
        print(f"  {v['file']:<20}{v['file_bytes']/1024:>9.0f} KB  {v['file_sha256'][:16]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
