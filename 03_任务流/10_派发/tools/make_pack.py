#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""出包工具：按整本页块生成补录包（页图 + 任务书 + 门禁 + 回执 + 委托语 + zip）。

设计要点（都是前面踩坑换来的）：
  1. 不推篇界——给页块，篇界由承接人按「○○篇第N」切。块可以多给，多给的页让他自己停。
  2. 包里不放底本文字——只放页图与篇号、字数区间。抄无可抄。
  3. 页图已切好、按阅读顺序编号（每叶先右半 x297–594，再左半 x0–297），不用对方猜版式。
  4. 字数区间用 W1 字数的 ±20%，不当作硬指标（75 篇实测 418 vs W1 419，但那是两版近乎全同的特例）。

用法：
  python3 tools/make_pack.py --pdf <整本pdf> --pages 340-357 --name 内经_03_01 \
      --chapters 76:677,77:692,78:390,79:714,80:693,81:627 \
      --title "素问熊本 76–81（示從容論至解精微論）" --out 10_派发
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, zipfile

SWIFT = "/Users/levi/Documents/医/共创/黄帝内经/02_书库/tools/pdfpage.swift"
HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.abspath(os.path.join(HERE, "..", "..", ".."))

TASK = """# {name} · {title}

包号：`{name}` ｜ 页块：整本 **p{lo}–p{hi}**（{npages} 叶 / {nimgs} 个半叶）

---

## 一、任务

转录本页块内的**第 {chlist} 篇**（{nch} 篇），一篇一个文件。

**篇界怎么定：看篇题。** 每篇开头刻「○○篇第N」，从篇题录起，录到下一个篇题出现前为止。
本页块首尾多给了几叶，多出来的页不用管；**页块里若出现清单之外的篇，跳过、不录**。

| 篇 | 参照字数（顾本，±20% 内都算正常） |
|---|---:|
{tbl}

## 二、输入

| 文件 | 说明 |
|---|---|
| `02_输入/pages/001.jpg …` | 页图，**已按阅读顺序编号**：每叶先右半叶、再左半叶。jpg，长边约 1900px，可放大看 |
| `02_输入/页序表.csv` | 序号 ↔ 整本页/半叶 对照 |

## 三、做法

1. **只录大字。** 注文一律不录：
   - 双行、字号约为大字一半的，是注；
   - **单行、字号比大字小一圈的，也是注**（刻本里王冰注常单行排，容易误认）。
2. 繁体照录，不加标点、不断句。篇题录在开头。
3. **按页分段**，每个半叶一段，段首写图号（三位，与文件名一致）：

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
| 分段 | 每个文件含至少 1 个 `[NNN]` 页标，且段不空 |
| 简体 | 零命中 |
| 标点 | 中文标点零命中 |
| 注文 | 「新校正」「王注」「注云」零命中 |

## 五、交回

`work/第NN篇.txt`（{nch} 个）+ 回执：

```
各篇字数：第76篇 ___、第77篇 ___ …
页标范围：第76篇 [___]–[___] …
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

SIMP = list("阴阳时与发药经脉问说国际图学实体气万无习乡书买乱争东车马鸟鱼龙龟见贝页风飞饮养专业丛丝两严临为丽举义乌乐乔")
HAN = re.compile(r"[\\u4e00-\\u9fff]")
PUNC = "，。、；：？！「」『』（）〈〉《》〔〕·…—"
NOTE = ["新校正", "王注", "注云", "次注"]
EXPECT = {expect}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="work")
    a = ap.parse_args()
    gates, errs = [], []
    def gate(n, ok, msg):
        gates.append({{"gate": n, "ok": bool(ok), "msg": msg}})
        if not ok: errs.append(f"[{{n}}] {{msg}}")

    detail = {{}}
    for n, w1 in EXPECT.items():
        p = os.path.join(a.work, f"第{{n:02d}}篇.txt")
        if not os.path.exists(p):
            gate(f"F{{n}}", False, f"缺 {{p}}"); continue
        t = open(p, encoding="utf-8").read()
        han = len(HAN.findall(t))
        lo, hi = int(w1 * 0.80), int(w1 * 1.20)
        gate(f"F{{n}} 字数", lo <= han <= hi, f"{{han}} 字（参照 {{w1}}，应 {{lo}}–{{hi}}）")
        tags = re.findall(r"\\[(\\d{{3}})\\]", t)
        gate(f"P{{n}} 分段", bool(tags), f"页标 {{tags[:3]}}… 共 {{len(tags)}} 个")
        simp = sorted({{c for c in t if c in SIMP}})
        gate(f"S{{n}} 无简体", not simp, f"简体 {{simp[:6]}}")
        pun = sorted({{c for c in t if c in PUNC}})
        gate(f"U{{n}} 无标点", not pun, f"标点 {{pun[:6]}}")
        hit = [k for k in NOTE if k in t]
        gate(f"N{{n}} 无注文", not hit, f"注文标记 {{hit}}")
        detail[n] = {{"chars": han, "segments": len(tags)}}

    verdict = "PASS" if not errs else "FAIL"
    os.makedirs(a.work, exist_ok=True)
    json.dump({{"pack": "{name}", "verdict": verdict, "chapters": detail, "gates": gates}},
              open(os.path.join(a.work, "gate.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for g in gates:
        print(("✓ " if g["ok"] else "✗ ") + g["gate"] + "：" + g["msg"])
    print(f"\\nverdict={{verdict}}")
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
`02_输入/页序表.csv` 是序号与整本页的对照。

任务：录**第 {chlist} 篇**（{nch} 篇）。**篇界看篇题**——每篇开头刻「○○篇第N」，
从篇题录到下一个篇题前。页块首尾多给了几叶，多出来的不用管；不在清单里的篇跳过。

判注：双行小字是注；**单行、字号比大字小一圈的也是注**（刻本里王冰注常单行排）。
繁体、不加标点、按页分段（每半叶一段，段首写三位图号 `[001]`）、一篇一个文件 `work/第76篇.txt`。
糊字写 `□` 并在本页注明个数——**判不了写 □ 不算错，猜才算出错**。

自检：`python3 03_脚本/s1_gate.py --work work`。
只交 `work/` 里的篇文件 + 回执，图不用回传。
"""


def render(pdf, page, half, out, scale):
    """half: R = 右半（先读），L = 左半。"""
    x = "297" if half == "R" else "0"
    subprocess.run(["swift", SWIFT, pdf, str(page), str(scale), out, x, "0", "297", "600"],
                   check=True, capture_output=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True, help="整本影印 PDF")
    ap.add_argument("--pages", required=True, help="整本页块，如 340-357")
    ap.add_argument("--name", required=True, help="包号，如 内经_03_01")
    ap.add_argument("--chapters", required=True, help="篇:参照字数，逗号分隔，如 76:677,77:692")
    ap.add_argument("--title", required=True)
    ap.add_argument("--scale", default="3.2")
    ap.add_argument("--out", default="10_派发")
    a = ap.parse_args()

    pdf = os.path.abspath(a.pdf)
    lo, hi = (int(x) for x in a.pages.split("-"))
    chapters = []
    for item in a.chapters.split(","):
        n, w = item.split(":")
        chapters.append((int(n), int(w)))
    build = os.path.join(HERE, "build", a.name)
    for sub in ("02_输入/pages", "03_脚本", "04_模板"):
        os.makedirs(os.path.join(build, sub), exist_ok=True)

    # 页图：每叶 右半→左半
    idx = 1
    rows = []
    for p in range(lo, hi + 1):
        for half in ("R", "L"):
            fn = f"{idx:03d}.jpg"
            png = os.path.join("/tmp", f"_pk_{a.name}_{idx}.png")
            render(pdf, p, half, png, a.scale)
            subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "85",
                            png, "--out", os.path.join(build, "02_输入/pages", fn)],
                           check=True, capture_output=True)
            os.remove(png)
            rows.append((fn, f"p{p}", "右半" if half == "R" else "左半"))
            idx += 1

    import csv
    with open(os.path.join(build, "02_输入/页序表.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(["图号", "整本页", "半叶"]); w.writerows(rows)

    chlist = "、".join(str(n) for n, _ in chapters)
    tbl = "\n".join(f"| {n} | {w} |" for n, w in chapters)
    open(os.path.join(build, "00_任务书.md"), "w", encoding="utf-8").write(TASK.format(
        name=a.name, title=a.title, lo=lo, hi=hi, npages=hi - lo + 1, nimgs=len(rows),
        chlist=chlist, nch=len(chapters), tbl=tbl))
    open(os.path.join(build, "03_脚本/s1_gate.py"), "w", encoding="utf-8").write(
        GATE.format(expect="{" + ", ".join(f"{n}: {w}" for n, w in chapters) + "}", name=a.name))
    open(os.path.join(build, "04_模板/回执.md"), "w", encoding="utf-8").write(
        RECEIPT.format(name=a.name, chline="、".join(f"第{n}篇 ___" for n, _ in chapters),
                       first=chapters[0][0]))
    open(os.path.join(build, "05_委托语.md"), "w", encoding="utf-8").write(
        LETTER.format(name=a.name, chlist=chlist, nch=len(chapters), first=chapters[0][0]))

    # 清单与 zip
    sums = []
    for root, dirs, files in os.walk(build):
        dirs.sort()
        for f in sorted(files):
            if f == "SHA256SUMS.txt":
                continue
            p = os.path.join(root, f)
            h = hashlib.sha256(open(p, "rb").read()).hexdigest()
            sums.append(f"{h}  {os.path.relpath(p, build)}")
    open(os.path.join(build, "SHA256SUMS.txt"), "w", encoding="utf-8").write("\n".join(sorted(sums, key=lambda x: x.split("  ")[1])) + "\n")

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
    print(json.dumps({"pack": a.name, "pages": f"p{lo}-p{hi}", "images": len(rows),
                      "size": os.path.getsize(out), "sha256": h}, ensure_ascii=False))


if __name__ == "__main__":
    main()
