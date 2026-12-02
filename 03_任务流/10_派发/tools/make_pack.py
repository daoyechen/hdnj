#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""出包工具：按整本页块生成补录包（页图 + 任务书 + 门禁 + 回执 + 委托语 + zip）。

原则（都是踩坑换来的）：
  1. 不推篇界——给页块，篇界由承接人按「○○篇第N」切，块首尾多给几叶。
  2. 包里不放底本文字——只放页图、篇号、参照字数。抄无可抄。
  3. 页图已切好按阅读顺序编号（每叶先右半 x297–594，再左半 x0–297），批量一次进程渲染。
  4. 字数区间＝参照值 ±20%，任务书明写「参照值，不是硬指标」。

用法：
  python3 tools/make_pack.py --pdf <整本pdf> --pages 341-357 --name 内经_03_01 \
      --chapters 76:677,77:692 --title "…" [--scale 3.2] [--out 10_派发]
"""
import argparse, csv, hashlib, json, os, subprocess, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PDFBATCH = os.path.join(HERE, "pdfbatch.swift")

TASK = """# {name} · {title}

包号：`{name}` ｜ 页块：整本 **p{lo}–p{hi}**（{npages} 叶 / {nimgs} 个半叶）

---

## 一、任务

转录本页块内的**第 {chlist} 篇**（{nch} 篇），一篇一个文件。

**篇界看篇题**：每篇开头刻「○○篇第N」。从篇题录起，录到下一个篇题出现前为止。
页块首尾多给了几叶，多出来的不用管；**不在清单里的篇，跳过不录**。

| 篇 | 参照字数（顾本，±20% 内都算正常） |
|---|---:|
{tbl}

## 二、输入

| 文件 | 说明 |
|---|---|
| `02_输入/pages/001.jpg …` | 页图，**已按阅读顺序编号**：每叶先右半叶、再左半叶。可放大看 |
| `02_输入/页序表.csv` | 图号 ↔ 整本页/半叶 对照 |

## 三、做法

1. **只录大字。** 注文一律不录：
   - 双行、字号约为大字一半的，是注；
   - **单行、字号比大字小一圈的，也是注**（刻本里王冰注常单行排，最容易误认）。
2. 繁体照录，不加标点、不断句。篇题录在开头。
3. **按页分段**，每个半叶一段，段首写三位图号（与文件名一致）：

```
[001]…
[002]…
```

4. 糊字写 `□`，本页注明个数。**判不了写 □ 不算错，猜才算出错。**
5. 一篇一个文件：`work/第76篇.txt`。

## 四、自检

```bash
python3 03_脚本/s1_gate.py --work work
```

| # | 判据 |
|---|---|
| F | {nch} 个篇文件齐（{chlist}） |
| 字数 | 每篇汉字数在参照值的 0.80–1.20 倍（见上表） |
| 分段 | 每个文件至少 1 个 `[NNN]` 页标，段不空 |
| 简体 | 零命中 |
| 标点 | 中文标点零命中 |
| 注文 | 「新校正」「王注」「注云」零命中 |

## 五、交回

`work/第NN篇.txt`（{nch} 个）+ 回执：

```
各篇字数：{chline}
页标范围：第{first}篇 [___]–[___] …
□ 共 ___ 个
哪几个字拿不准（页号 + 你看到的形）：
```

## 六、不做的事

不对条号、不入库、不校旧 □。中间裁剪图不用回传。
"""

GATE = '''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自检：篇文件齐、字数区间、按页分段、无简体、无标点、无注文。包内无底本，不比对底本。"""
import argparse, json, os, re, sys

# 简体黑名单只是启发式：命中必须回原叶核。
# 不得为过门禁改字——门禁误判就改门禁，不改正文。
# 「脉」已移除：刻本普遍作「脉」，是版刻常用形，不是简体（2026-12-02 03_03 因此被逼改 4 处）。
SIMP = list("阴阳时与发药经问说国际图学实体气万无习乡书买乱争东车马鸟鱼龙龟见贝页风飞饮养专业丛丝两严临为丽举义乌乐乔")
HAN = re.compile(r"[\\u4e00-\\u9fff]")
PUNC = "，。、；：？！「」『』（）〈〉《》〔〕·…—"
NOTE = ["新校正", "王注", "注云", "次注"]
EXPECT = __EXPECT__


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="work")
    a = ap.parse_args()
    gates, errs = [], []

    def gate(n, ok, msg):
        gates.append({"gate": n, "ok": bool(ok), "msg": msg})
        if not ok:
            errs.append("[" + n + "] " + msg)

    detail = {}
    for n, w1 in EXPECT.items():
        p = os.path.join(a.work, "第%02d篇.txt" % n)
        if not os.path.exists(p):
            gate("F%d" % n, False, "缺 " + p)
            continue
        t = open(p, encoding="utf-8").read()
        han = len(HAN.findall(t))
        lo, hi = int(w1 * 0.80), int(w1 * 1.20)
        gate("F%d 字数" % n, lo <= han <= hi, "%d 字（参照 %d，应 %d–%d）" % (han, w1, lo, hi))
        tags = re.findall(r"\\[(\\d{3})\\]", t)
        gate("P%d 分段" % n, bool(tags), "页标 %d 个" % len(tags))
        simp = sorted(set(c for c in t if c in SIMP))
        gate("S%d 无简体" % n, not simp, "简体 %s" % simp[:6])
        pun = sorted(set(c for c in t if c in PUNC))
        gate("U%d 无标点" % n, not pun, "标点 %s" % pun[:6])
        hit = [k for k in NOTE if k in t]
        gate("N%d 无注文" % n, not hit, "注文标记 %s" % hit)
        detail[n] = {"chars": han, "segments": len(tags)}

    verdict = "PASS" if not errs else "FAIL"
    os.makedirs(a.work, exist_ok=True)
    json.dump({"pack": "__NAME__", "verdict": verdict, "chapters": detail, "gates": gates},
              open(os.path.join(a.work, "gate.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    for g in gates:
        print(("✓ " if g["ok"] else "✗ ") + g["gate"] + "：" + g["msg"])
    print("\\nverdict=" + verdict)
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
'''

RECEIPT = """# 回执 · {name}

```
各篇字数：{chline}
页标范围：第{first}篇 [___]–[___] …
□ 共 ___ 个
```

- 承接人：
- 日期：
- 哪几个字拿不准（页号 + 你看到的形）：
- 大字／小字还有分不清的地方（页号）：
"""

LETTER = """# 委托语（可直接发）

---

补录包 `{name}.zip`，解压先按 `SHA256SUMS.txt` 核文件。

**包里没有底本文字，只有页图。** 页图已切好、按阅读顺序编号（每叶先右半、再左半），
`02_输入/页序表.csv` 是图号与整本页的对照。

任务：录**第 {chlist} 篇**（{nch} 篇）。**篇界看篇题**——每篇开头刻「○○篇第N」，
从篇题录到下一个篇题前。页块首尾多给了几叶，多出来的不用管；不在清单里的篇跳过。

判注：双行小字是注；**单行、字号比大字小一圈的也是注**（刻本里王冰注常单行排）。
繁体、不加标点、按页分段（每半叶一段，段首写三位图号 `[001]`）、一篇一个文件。
糊字写 `□` 并在本页注明个数——**判不了写 □ 不算错，猜才算出错**。

自检：`python3 03_脚本/s1_gate.py --work work`。
只交 `work/` 里的篇文件 + 回执，图不用回传。
"""


def render_all(pdf, lo, hi, scale, pages_dir):
    spec, rows, idx = [], [], 1
    for p in range(lo, hi + 1):
        for half, x in (("R", 297), ("L", 0)):
            spec.append("%03d,%d,%d,0,297,600" % (idx, p, x))
            rows.append(("%03d.jpg" % idx, "p%d" % p, "右半" if half == "R" else "左半"))
            idx += 1
    r = subprocess.run(["swift", PDFBATCH, pdf, str(scale), pages_dir],
                       input="\n".join(spec), capture_output=True, text=True)
    print((r.stdout or r.stderr).strip())
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--pages", required=True, help="整本页块，如 341-357")
    ap.add_argument("--name", required=True)
    ap.add_argument("--chapters", required=True, help="篇:参照字数，逗号分隔")
    ap.add_argument("--title", required=True)
    ap.add_argument("--scale", default="3.2")
    ap.add_argument("--out", default="10_派发")
    a = ap.parse_args()

    pdf = os.path.abspath(a.pdf)
    lo, hi = (int(x) for x in a.pages.split("-"))
    chapters = [tuple(int(y) for y in c.split(":")) for c in a.chapters.split(",")]
    build = os.path.join(PROJ, "03_任务流", a.out, "build", a.name)
    for sub in ("02_输入/pages", "03_脚本", "04_模板"):
        os.makedirs(os.path.join(build, sub), exist_ok=True)

    rows = render_all(pdf, lo, hi, a.scale, os.path.join(build, "02_输入/pages"))
    with open(os.path.join(build, "02_输入/页序表.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(["图号", "整本页", "半叶"]); w.writerows(rows)

    chlist = "、".join(str(n) for n, _ in chapters)
    tbl = "\n".join("| %d | %d |" % (n, w) for n, w in chapters)
    chline = "、".join("第%d篇 ___" % n for n, _ in chapters)
    open(os.path.join(build, "00_任务书.md"), "w", encoding="utf-8").write(TASK.format(
        name=a.name, title=a.title, lo=lo, hi=hi, npages=hi - lo + 1, nimgs=len(rows),
        chlist=chlist, nch=len(chapters), tbl=tbl, first=chapters[0][0], chline=chline))
    gate = GATE.replace("__EXPECT__", "{" + ", ".join("%d: %d" % (n, w) for n, w in chapters) + "}")
    gate = gate.replace("__NAME__", a.name)
    open(os.path.join(build, "03_脚本/s1_gate.py"), "w", encoding="utf-8").write(gate)
    open(os.path.join(build, "04_模板/回执.md"), "w", encoding="utf-8").write(
        RECEIPT.format(name=a.name, first=chapters[0][0], chline=chline))
    open(os.path.join(build, "05_委托语.md"), "w", encoding="utf-8").write(
        LETTER.format(name=a.name, chlist=chlist, nch=len(chapters)))

    sums = []
    for root, dirs, files in os.walk(build):
        dirs.sort()
        for f in sorted(files):
            if f == "SHA256SUMS.txt":
                continue
            p = os.path.join(root, f)
            sums.append("%s  %s" % (hashlib.sha256(open(p, "rb").read()).hexdigest(),
                                    os.path.relpath(p, build)))
    open(os.path.join(build, "SHA256SUMS.txt"), "w", encoding="utf-8").write(
        "\n".join(sorted(sums, key=lambda x: x.split("  ")[1])) + "\n")

    out = os.path.join(PROJ, "03_任务流", a.out, a.name + ".zip")
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:
        for root, dirs, files in os.walk(build):
            dirs.sort()
            for f in sorted(files):
                p = os.path.join(root, f)
                z.write(p, os.path.relpath(p, build))
    h = hashlib.sha256(open(out, "rb").read()).hexdigest()
    print(json.dumps({"pack": a.name, "pages": "p%d-p%d" % (lo, hi), "images": len(rows),
                      "size": os.path.getsize(out), "sha256": h}, ensure_ascii=False))


if __name__ == "__main__":
    main()
