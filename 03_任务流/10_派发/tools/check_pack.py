#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""派发包自检：抓「输入写明了、没送到」这类缺陷。

用法：python3 tools/check_pack.py <包目录或zip路径>

检查项：
  P1  有 SHA256SUMS.txt 且能对上包内文件（输入文件必须登记）。
  P2  不含 work/ 产物（派发包不带承接人目录；回传包请勿用本工具）。
  P3  包内若有 .md 提到「影印 / PDF / 你手里那份 / 另传」：
      - 包内有 *.pdf → 过；
      - 包内无 *.pdf → 说明里必须出现「随包另传」「同批」字样，否则 FAIL
        （AGENTS 第 13 条：输入是送到，不是写明）。
退出码 0=PASS，1=FAIL。
"""
import io, os, re, sys, zipfile

def iter_files(path):
    if path.endswith(".zip"):
        z = zipfile.ZipFile(path)
        for n in z.namelist():
            if n.endswith("/"):
                continue
            yield n, z.read(n)
    else:
        for root, dirs, files in os.walk(path):
            for f in sorted(files):
                p = os.path.join(root, f)
                yield os.path.relpath(p, path), open(p, "rb").read()

def main():
    path = sys.argv[1]
    names = []
    blobs = {}
    for n, b in iter_files(path):
        names.append(n)
        blobs[n] = b
    gates = []
    def gate(g, ok, msg):
        gates.append((g, ok, msg))

    # P1 SHA256SUMS
    sums = blobs.get("SHA256SUMS.txt")
    if not sums:
        gate("P1 清单", False, "缺 SHA256SUMS.txt")
    else:
        txt = sums.decode("utf-8", "ignore")
        reg = {}
        for line in txt.splitlines():
            m = re.match(r"^([0-9a-f]{64})\s+(.+)$", line.strip())
            if m:
                reg[m.group(2).strip()] = m.group(1)
        bad = []
        for n in names:
            if n == "SHA256SUMS.txt":
                continue
            import hashlib
            h = hashlib.sha256(blobs[n]).hexdigest()
            if n not in reg:
                bad.append(n + "（未登记）")
            elif reg[n] != h:
                bad.append(n + "（哈希不符）")
        gate("P1 清单", not bad, f"{len(reg)} 条登记，问题 {len(bad)}：{bad[:4]}")

    # P2 无 work/
    wk = [n for n in names if n.startswith("work/") or "/work/" in n]
    gate("P2 无产物", not wk, f"包内混入承接人目录：{wk[:4]}" if wk else "干净")

    # P3 影印是否送到
    # 原件可以是 PDF，也可以是切好的页图（PNG/JPG）——都算「送到」
    IMG = (".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff")
    has_pdf = any(n.lower().endswith(IMG) for n in names)
    md = {n: blobs[n].decode("utf-8", "ignore") for n in names if n.endswith(".md")}
    mentions = {n: t for n, t in md.items()
                if re.search(r"影印|PDF|你手里那份|熊本_p|另传", t)}
    if not mentions:
        gate("P3 输入自足", True, "说明未涉及影印/PDF")
    elif has_pdf:
        orig = [n for n in names if n.lower().endswith(IMG)]
        gate("P3 输入自足", True, f"包内含 {len(orig)} 个原件（PDF/页图）：{[os.path.basename(p) for p in orig][:4]}")
    else:
        ok = all(re.search(r"随包另传|同批", t) for t in mentions.values())
        miss = [n for n, t in mentions.items() if not re.search(r"随包另传|同批", t)]
        gate("P3 输入自足", ok,
             f"包内无 PDF，且 {miss} 只写明未注明「随包另传/同批」——第 13 条不达标"
             if not ok else "包内无 PDF，但说明均注明随包另传/同批（记得真的送到）")

    verdict = "PASS" if all(g[1] for g in gates) else "FAIL"
    for g, ok, msg in gates:
        print(("✓ " if ok else "✗ ") + g + "：" + msg)
    print(f"\n{os.path.basename(path)}  verdict={verdict}")
    return 0 if verdict == "PASS" else 1

if __name__ == "__main__":
    sys.exit(main())
