#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抗抄检查：判断交回正文是否照抄 W1 骨架。

用法：python3 tools/check_copy.py --work <work目录> --input <含第NN篇_W1骨架.txt 的目录>

判负规则（任一命中即 FAIL）：
  C1  W1 骨架去掉空白后，是交回件的**子串**——不同版本不可能整篇原文包含另一版本；
      抄完加几段再交，照样命中。
  C2  两文相似率 ≥ 0.99 且差异块 ≤ 3——等同改写。
  C3  只换字不换文：长度与 W1 相等、插入=删除=0、差异块 ≥5
      （不同版本不可能整篇一字不增不减；合格件 71 篇是 265 替换 + 81 插入 + 107 删除）
  C4  高频版本用字与 W1 完全同分布：大/太、岐/歧 两组的计数**逐项相等**，
      而熊本与顾本在这两组上系统性不同（熊本多「大」、岐歧混用）。

输出一张表；退出码 0=PASS，1=FAIL。
"""
import argparse, difflib, os, re, sys

WS = re.compile(r"\s+")

def load(p):
    return WS.sub("", open(p, encoding="utf-8").read().replace("\ufeff", ""))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--input", required=True)
    a = ap.parse_args()

    rows, fails = [], []
    for f in sorted(os.listdir(a.work)):
        m = re.match(r"第(\d+)篇\.txt$", f)
        if not m:
            continue
        n = int(m.group(1))
        out = load(os.path.join(a.work, f))
        w1p = os.path.join(a.input, f"第{n:02d}篇_W1骨架.txt")
        if not os.path.exists(w1p):
            rows.append((n, "—", "—", "无 W1 骨架，跳过", ""))
            continue
        w1 = load(w1p)
        sm = difflib.SequenceMatcher(None, out, w1, autojunk=False)
        ratio = sm.ratio()
        blocks = sum(1 for t, i1, i2, j1, j2 in sm.get_opcodes() if t != "equal")
        sub = w1 in out
        ins = sum(j2 - j1 for t, i1, i2, j1, j2 in sm.get_opcodes() if t == "insert")
        dele = sum(i2 - i1 for t, i1, i2, j1, j2 in sm.get_opcodes() if t == "delete")
        pure = (len(out) == len(w1)) and ins == 0 and dele == 0 and blocks >= 5
        # 四项全为 0 时「相等」没有意义，不算信号
        # 只在「太」或「岐/歧」确有出现时才作信号：熊本这两个字与顾本系统性不同；
        # 「大」单字太常见（大小、大夫），不单独作依据。
        signal = (w1.count("太") > 0) or (w1.count("岐") + w1.count("歧") > 0)
        same_counts = signal and all(out.count(c) == w1.count(c) for c in "大太岐歧")
        verdict = []
        if sub:
            verdict.append("W1 整段含于件内")
        if ratio >= 0.99 and blocks <= 3:
            verdict.append(f"相似率 {ratio:.4f}、差异块 {blocks}")
        if pure:
            verdict.append(f"长度相同·零增删·差异块 {blocks}（换字不换文）")
        if same_counts:
            verdict.append("大/太·岐/歧 计数与 W1 逐项相等")
        if verdict:
            fails.append(n)
        rows.append((n, len(out), len(w1), f"{ratio:.4f}", "；".join(verdict) or "ok"))

    print(f"{'篇':>3} {'件字':>5} {'W1':>5} {'相似':>7}  判定")
    for n, lo, lw, r, v in rows:
        print(f"{n:>3} {lo:>5} {lw:>5} {r:>7}  {v}")
    print(f"\nverdict={'PASS' if not fails else 'FAIL'}" + (f"  抄 W1：{fails}" if fails else ""))
    return 0 if not fails else 1

if __name__ == "__main__":
    sys.exit(main())
