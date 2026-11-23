# -*- coding: utf-8 -*-
"""生成 P3 灵枢 / P4 太素 / P6 境外书目 三个 MUSE 轻量包。"""
import os, json, hashlib, sqlite3, zipfile, shutil

WS = "/Users/levi/Documents/医/共创/黄帝内经"
OUT = os.path.join(WS, "派发")
BUILD = "/tmp/build3"
BUILT = "2026-11-07"

SPEC = {
    "spec/README.md": "README.md",
    "spec/PROMPT_EN.md": "PROMPT_EN.md",
    "spec/schema.sql": "schema.sql",
    "spec/00_review_notes.md": "00_审核意见_方案建议书.md",
    "spec/10_goal_p0.md": "10_GOAL_P0_素问贯通.md",
    "spec/20_facsimile_plan.md": "20_影印本获取与书影核验计划.md",
    "spec/40_dispatch_plan_v1.md": "40_分发主场方案_v1.md",
    "spec/45_range_D029.md": "45_范围裁定_N1出核心_D029.md",
    "spec/60_parallel_plan.md": "60_多包并行派工方案_v1.md",
    "spec/00_dispatch_index.md": "00_分派索引.md",
    "merge_spec.md": "merge_spec.md",
}
SKILL = "/Users/levi/Documents/医/共创/classic-edition-collation_skill_v1.0.zip"
IDGUARD = os.path.join(WS, "templates", "id_guard.py")

SELFCHECK = '''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""包内自检：sha256 / ASCII 名 / 体积 / 唯一 / 前缀守门。用法: python3 scripts/selfcheck.py"""
import os, sys, json, hashlib, sqlite3, zipfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(root)
m = json.load(open("manifest.json", encoding="utf-8"))
bad, miss, nonascii = [], [], []
for f in m["files"]:
    p = f["path"]
    if any(ord(c) > 127 for c in p): nonascii.append(p)
    if not os.path.exists(p): miss.append(p); continue
    if hashlib.sha256(open(p, "rb").read()).hexdigest() != f["sha256"]: bad.append(p)
paths = [f["path"] for f in m["files"]]
print("条目数:", len(paths), "| 唯一:", len(paths) == len(set(paths)))
print("缺文件:", len(miss), miss[:5])
print("sha256 不符:", len(bad), bad[:5])
print("非 ASCII 名:", len(nonascii), nonascii[:5])
total = sum(f["bytes"] for f in m["files"])
print("总体积: %d B (%.2f MB) | <25MB: %s" % (total, total / 1048576, total < 25 * 1048576))

ok = True
db = m.get("book_db")
if db and os.path.exists(db):
    con = sqlite3.connect(db)
    print("db integrity:", con.execute("pragma integrity_check").fetchone()[0])
    print("db foreign_key_check:", len(list(con.execute("pragma foreign_key_check"))))
    pre = m.get("id_prefix")
    if pre:
        bad_ids = []
        for t, c in [("witness","witness_id"),("chapter","chapter_id"),
                     ("chapter_map","witness_id"),("chapter_map","chapter_id"),
                     ("passage","passage_id"),("passage_text","passage_id"),
                     ("variant","variant_id"),("variant_reading","witness_id"),
                     ("review_queue","ref_id"),("fetch_log","witness_id")]:
            try:
                for (v,) in con.execute("select distinct %s from %s where %s is not null and %s<>''" % (c,t,c,c)):
                    s = str(v)
                    if c == "variant_id" and s.startswith("V-"): s = s[2:]
                    if not s.startswith(pre): bad_ids.append((t,c,v))
            except sqlite3.Error:
                pass
        print("ID 前缀越界:", len(bad_ids), bad_ids[:5])
        ok = ok and not bad_ids
    con.close()
print("RESULT:", "PASS" if (not (bad or miss or nonascii) and len(paths)==len(set(paths)) and ok) else "FAIL")
sys.exit(0 if (not (bad or miss or nonascii) and len(paths)==len(set(paths)) and ok) else 1)
'''

VERIFY = '''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""流式实算 sha256 与字节数（支持数百 MB）。用法: python3 scripts/verify_sha256.py <文件...>"""
import sys, hashlib, os
for p in sys.argv[1:]:
    if not os.path.exists(p):
        print("未找到:", p); continue
    h = hashlib.sha256(); n = 0
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk); n += len(blk)
    print("%s | 字节 %d | sha256 %s" % (os.path.basename(p), n, h.hexdigest()))
'''

RECEIPT = '''# 取件回执模板（逐件一份，不得合并成叙述）

件名：
代号：
口径等级：一级实体 / 二级部分件 / 三级书目+路径+已试步骤
来源 URL 或馆藏号：
本地路径：
字节（实测）：
sha256（实测）：
页数 / 卷数 / 册数：
卷首叶与篇题（照录繁体原文，不转简）：
已试步骤（逐条，含时间与返回码）：
卡点 / 未取得原因：
证据文件（图/日志，列出路径）：
本件用途边界（可作 witness / 仅结构登记 / 仅书影核验 / 仅反例）：
'''

GAPS = '''# 缺件与通道说明

| 代号 | 目标 | 已试路径 | 已试步骤 | 卡点 | 三级登记 | 建议通道 |
|---|---|---|---|---|---|---|

三级口径：一级＝实体已取得；二级＝部分件或件页/影像入口已实测、未取件；三级＝书目＋路径＋已试步骤。
**禁止写「不存在」「无此书」「已排除」**；未取得一律「本轮未取得＋路径＋已试步骤＋卡点」。
'''

DISPUTE = '''# 争议与疑难清单

| 编号 | 争议点 | 双方证据 | 涉及件 | 建议处置 | 需谁裁定 |
|---|---|---|---|---|---|

规则：疑问一律进本表并附证据；不得静默改任务书、不得自行放宽判据、不得自行裁定版系。
'''

FACTS = "id,代号,件名,来源URL,本地路径,字节,sha256,页数,卷数,卷首叶,status,用途边界,证据路径,备注\n"

# ---------------------------------------------------------------- P3 灵枢
TASK3 = '''# TASK · MUSE_P3_LS_find_r1_LIGHT

## 0. Identity, language, pack format
Executor: MUSE. Dispatcher: the hub workstation.
Instruction language: **English**. Every human-facing output MUST be in **Simplified Chinese**.
Quoted classical text must stay in traditional characters, with original punctuation intact.
**Never convert quotations to simplified.** Read `spec/PROMPT_EN.md` section 1 first.
All filenames in this archive are ASCII. Do not rename anything to Chinese.

## 1. What this pack is
**《灵枢》収书 + 篇目骨架**。与素问完全分开：素问已交接（D025），本包不碰素问。
No facsimile PDF shipped here; `links.md` carries direct URLs so large items are fetched on your side.

## 2. Write isolation (HARD — read `merge_spec.md` first)
- 只写 `state/neijing_ls.db`（已按 `spec/schema.sql` 建好空库）。**禁止触碰 `neijing.db`**。
- **ID 前缀 `LS-`**：`LS-001` / `LS-001-0007` / `V-LS-001-0007-01` / witness 如 `LS-SHUGE-24J`。
  提交前跑 `python3 scripts/id_guard.py state/neijing_ls.db LS-`，须 exit=0。
- **禁写** `decisions.json`、`ledger.json`、`schema.sql`、`spec/10_goal_p0.md`、门禁阈值、`v_coverage`。
- `review_queue.ref_id` 只许存带前缀文本 ID，禁存本包自增数字。
- `qa_result.run_id` 固定 `p3-ls-20261107`，禁用 `p0-*` / `p2-*`。

## 3. Targets（详见 `targets.md`、`links.md`）
- **L1** 新刊黃帝內經靈樞 二十四卷（丹波元堅舊藏，书格）— 优先，24 卷制
- **L2** 黃帝素問靈樞經 十二卷（明嘉靖刊，书格）— 优先，12 卷制
- **L3** 靈樞 电子本（书简目 book/1）— 机读，用于建骨架
- **镜像（只登记不裁定）**：内閣文庫 素問霊枢合註本（子021-0005）、京大 RMDA 灵枢写本（RB00002416）、NDL 靈樞註證發微（WA7-191）

## 4. 建什么
1. `chapter` 表 **81 篇**（`LS-001`…`LS-081`），`canonical_no` 1–81，`title_norm` 去「篇第X」。
2. 每个 witness 的 `chapter_map`：卷次、篇题（见证原字）、presence、依据。
3. `volume_map.csv`：卷制起页表（每 witness 一份），24 卷制与 12 卷制**分别记，不合并**。
4. 骨架门禁：见 §5。

## 5. Gates（只跑本书）
| 门禁 | 判据 | 阈值 |
|---|---|---|
| G-LS-0 | `chapter` 行数 | = 81 |
| G-LS-1 | 每 witness 的 `chapter_map` 行数与实际抽得篇题数 | 差 = 0 |
| G-LS-2 | `id_guard.py` 越界数 | = 0 |
| G-LS-3 | `integrity_check` / `foreign_key_check` | ok / 0 |

任一门禁不过：逐条列出差异，**禁止整批覆盖**。

## 6. Deliverables
`receipt.md`（逐件，用 `templates/receipt_template.md`）· `file_facts.csv`（**实测**字节与 sha256，不得抄 `links.md`）· `gaps.md` · `dispute_log.md` · `chapter_skeleton.csv` · `volume_map.csv` · `state/neijing_ls.db` · `PACK_VERSION.md`

## 7. Prohibitions
- **不得判定版系**（24 卷 vs 12 卷两支的关系属 P03，本包只登记卷制与篇题）。
- 不得把「文件已取得」写成「已完成校勘」；不得宣布 P3 结项。
- 不得跨书：题名含「素問」的件、素问遗篇、太素、难经一律不碰（N1 已出核心，D029）。
- 书简目 book/1 **繁体为主混简体**（实测 問86/问9、經219/经37）：必须做繁简混排检测，
  **禁止按「全简」归一化**，否则产生大量伪异文。
- 不编造数字；对齐失败不得静默丢弃；不写「不存在」。
- 不改公共地基；疑问进 `dispute_log.md` 并附证据。
- 单文件 > 25 MB 不上传；回传包全 ASCII 名。

## 8. Return naming
Dispatch : `MUSE_P3_LS_find_r1_LIGHT.zip`
Return   : `MUSE_P3_LS_find_r1_LIGHT_RETURN.zip`
Audit    : `MUSE_P3_LS_find_r1_LIGHT_AUDIT.md`（主场出，非 MUSE）
修订只升 `_rN`，禁止同名覆盖。

## 9. If this pack did not arrive (text fallback)
    按纪律做灵枢：只写 state/neijing_ls.db，ID 一律 LS- 前缀；先取书格 24 卷本与 12 卷本、
    书简目 book/1，建 81 篇骨架与卷制起页表；卷制差异只登记不裁版系；书简目文本繁简混排，
    禁止按全简归一化；不碰素问与太素；不改 decisions/ledger/阈值；不结项。
    回传包名 MUSE_P3_LS_find_r1_LIGHT_RETURN.zip，人可读输出简体中文，古籍引文繁体不转简。
'''

TARGETS3 = '''# 灵枢 · 目标登记

口径：一级＝实体已取得；二级＝部分件或件页/影像入口已实测、未取件；三级＝书目＋路径＋已试步骤。

## 主目标

| 代号 | 版本 | 卷制 | 来源 | 载体 |
|---|---|---|---|---|
| L1 | 新刊黃帝內經靈樞 二十四卷（丹波元堅舊藏） | 24 卷 | 书格（路径见 links.md） | 影印 |
| L2 | 黃帝素問靈樞經 十二卷（明嘉靖刊） | 12 卷 | 书格（路径见 links.md） | 影印 |
| L3 | 靈樞（书简目 book/1） | 待核 | `shujianmu.com/book/1` | 机读电子 |

## 镜像（只登记，不裁定，不立 witness）

| 代号 | 件 | 馆藏 | 著录要点 |
|---|---|---|---|
| L-镜像1 | 黄帝内経素問霊枢経合註 | 国立公文書館（内閣文庫）子021-0005 | 张志聪注、清康熙刊、20 册、公开；灵枢 9 卷为合注本后半，**非单行本** |
| L-镜像2 | 黄帝内経霊枢（写本） | 京都大学富士川文庫 レ/18（RB00002416） | 24 巻首 1 巻、涩江抽斋、13 册、弘化 2 年；**写本系统，非刊本** |
| L-镜像3 | 黄帝内經靈樞註證發微 9 巻 | NDL WA7-191（马莳注） | 官方解题一览著录确证，件页未开 |

## 硬约束

1. **不判版系**：24 卷制与 12 卷制的关系是 P03 的活，本包只记卷次、篇题、行款等**可观察事实**。
2. 同版系不互校：若两件版片特征一致，只登记，不算「异本」，不产出异文。
3. 「灵枢 81 篇」为骨架基准；若某见证实际篇数不等于 81，**登记差异并写依据，不许改基准**。
4. book/1 繁简混排必须检测；归一化前先出繁简字对统计表。
'''

LINKS3 = '''# 灵枢 · 直链与路径

书格后端：`POST https://shuge.hanjihebi.com/api/fs/get`，JSON `{"path":"<路径>"}`，取返回 `raw_url`。
已实测公开可达（D027）。注意：该服务端会忽略 Range 直接返回 200 整文件，分段下载须逐块确认状态码。
`p2.shuge.org` 旧直链已死（403），不要再用。

| 代号 | 书格路径（`/书格网站资源/医学类/` 下） | 备注 |
|---|---|---|
| L1 | 新刊黃帝內經靈樞.二十四卷.丹波元堅舊藏（题名以 API 目录返回为准） | 本轮须先用 API 列目录定位精确文件名，**不得猜路径** |
| L2 | 黃帝素問靈樞經.十二卷.明嘉靖刊（同上，先列目录） | 同上 |
| L3 | `http://shujianmu.com/book/1` | 需 UA + Referer，无 UA 直接 403 |

镜像著录页（不取本体）：

- 内閣文庫：`https://www.digital.archives.go.jp/file/1079546`（子０２１－０００５）
- 京大 RMDA：`https://rmda.kulib.kyoto-u.ac.jp/item/rb00002416`
- NDL 解题一览：`https://ndlsearch.ndl.go.jp/rnavi/oldmaterials/commentaries`

**禁止**：ctext.org 脚本抓取（ToS 禁止，且对爬虫返回损坏数据）；需登录转存的网盘链。
'''

HEAD_SKEL = "chapter_id,canonical_no,title_norm,stratum,note\n"
HEAD_VOL = "witness_id,volume_raw,volume_no,start_page,end_page,evidence,note\n"

# ---------------------------------------------------------------- P4 太素
TASK4 = '''# TASK · MUSE_P4_TS_find_r1_LIGHT

## 0. Identity, language, pack format
Executor: MUSE. Dispatcher: the hub workstation.
Instruction language: **English**. Human-facing output MUST be **Simplified Chinese**.
Quoted classical text stays traditional, never converted. Read `spec/PROMPT_EN.md` §1.
All filenames ASCII.

## 1. What this pack is
**《太素》収书 + 类编结构登记**。太素**不是《素问》的另一刻本**：它是杨上善按十九类重组的
类编注解本。本包只做**类编结构登记**，不建同书异文矩阵。

## 2. Write isolation (HARD — read `merge_spec.md`)
- 只写 `state/neijing_ts.db`（已建空库）。**禁止触碰 `neijing.db`**。
- **ID 前缀 `TS-`**：`TS-001` / `TS-001-0007` / `V-TS-...` / witness 如 `TS-KYOTO-YC`。
  提交前跑 `python3 scripts/id_guard.py state/neijing_ts.db TS-`，须 exit=0。
- 禁写 `decisions.json` / `ledger.json` / `schema.sql` / 阈值 / `v_coverage`。
- `qa_result.run_id` 固定 `p4-ts-20261107`。

## 3. Targets
- **T1** 黃帝內經太素 三十卷（书简目 `book/6`，存 25 缺 5）— 机读本体，优先
- **T-镜像1** 京都大学 RMDA 影抄本（`rb00013384`，25 册）— 已实测件页，影像入口公开
- **T-镜像2** 仁和寺国宝原件（文化厅 201/669，23 巻，仁安二年三年书写）— 仅著录，无公开全文影像
- **T-镜像3** 早稲田 / NDL / 内閣文庫 / HOLLIS — 只登记

## 4. 建什么
1. `chapter` 表：**按类编单元登记**，不以《素问》篇序强套。`canonical_no` 用太素自身次第。
2. `chapter_map`：每 witness 的卷次、类名、子目、presence。
3. `class_index.csv`：十九类清单与本包实际所见类的对应关系（见不到就写「本轮未见」）。
4. `volume_map.csv`：30 卷存缺表（现存 25、缺 5），逐卷标存/缺/未见，须给依据。
5. `structure_note.md`：说明本库为何不能与素问做篇级对齐（类编 vs 篇序）。

## 5. Gates
| 门禁 | 判据 | 阈值 |
|---|---|---|
| G-TS-0 | 存卷登记 = 25 卷、缺卷 = 5 卷 | 与书简目一致 |
| G-TS-1 | 每 witness 的 `chapter_map` 与其实际类目数 | 差 = 0 |
| G-TS-2 | `id_guard.py` 越界 | = 0 |
| G-TS-3 | `integrity_check` / `foreign_key_check` | ok / 0 |

## 6. Deliverables
`receipt.md` · `file_facts.csv`（实测）· `gaps.md` · `dispute_log.md` · `class_index.csv` · `volume_map.csv` · `structure_note.md` · `state/neijing_ts.db` · `PACK_VERSION.md`

## 7. Prohibitions
- **不得**把太素当作《素问》的另一刻本；**不得**建素问×太素篇级异文矩阵。
- 不得把京大**影抄本**说成仁和寺**国宝原件**；二者须分开登记。
- 不得判定版系；不得宣布 P4 结项。
- 不得跨书（素问、灵枢、难经一律不碰；N1 已出核心 D029）。
- 不编造数字；不写「不存在」；不改公共地基。
- 单文件 > 25 MB 不上传；回传包全 ASCII。

## 8. Return naming
Dispatch : `MUSE_P4_TS_find_r1_LIGHT.zip`
Return   : `MUSE_P4_TS_find_r1_LIGHT_RETURN.zip`
Audit    : `MUSE_P4_TS_find_r1_LIGHT_AUDIT.md`（主场出）

## 9. Text fallback
    按纪律做太素：只写 state/neijing_ts.db，ID 一律 TS- 前缀；取书简目 book/6 与京大
    rb00013384 影像；按类编单元登记，不强套素问卷次；建 30 卷存缺表（现存 25 缺 5）；
    太素不得当素问刻本、不建篇级异文矩阵；不改 decisions/ledger/阈值；不结项。
    回传包名 MUSE_P4_TS_find_r1_LIGHT_RETURN.zip，人可读输出简体中文。
'''

TARGETS4 = '''# 太素 · 目标登记

太素是**类编注解本**（杨上善按十九类重组，30 卷），有独立卷篇结构，不是《素问》的刻本。
这一点决定：它与素问的关系是「同源文本的类编重排」，**不能做篇级一一对照**。

## 主目标

| 代号 | 版本 | 存缺 | 来源 | 载体 |
|---|---|---|---|---|
| T1 | 黃帝內經太素 三十卷 | 存 25 缺 5 | `shujianmu.com/book/6` | 机读电子 |
| T-镜像1 | 黄帝内経太素 影抄本 | 存卷 2–3、5–6、8–17、19、23–30（欠 1、4、7、18、20–22） | 京大 RMDA `rb00013384`（請求記号 7-02/コ/4貴） | 影像（Free license, attribution） |
| T-镜像2 | 黄帝内経太素（国宝） | 23 巻（个别二手页作 24 巻，以文化厅为准） | 仁和寺；文化厅 `201/669`；国宝 1952.11.22 | 无公开全文影像 |
| T-镜像3 | 早稲田 / NDL / 内閣文庫 / HOLLIS | 未见件页 | 各馆检索 | 未取 |

## 硬约束

1. **不得**把太素当《素问》另一刻本；**不得**建素问×太素篇级异文矩阵。
2. 京大**影抄本**（仁安二年三年丹波赖基寄校古抄本的影写本）≠ 仁和寺**国宝原件**，分开登记。
3. 存卷数两说（25 vs 23 vs 24）：**并记来源，不取舍**，以中国所存与日本所存分别注。
4. 类名以杨上善十九类为准；实际所见类若不足十九，登记「本轮未见」并给依据。
5. 若后续要与素问做对应，须另立「类—篇映射规则」并报主场批准，**本包不得自行建映射**。
'''

LINKS4 = '''# 太素 · 直链与路径

| 代号 | 入口 | 备注 |
|---|---|---|
| T1 | `http://shujianmu.com/book/6` | 需 UA + Referer，无 UA 直接 403 |
| T-镜像1 | `https://rmda.kulib.kyoto-u.ac.jp/item/rb00013384`（英文版 `/en/item/...`） | 件页公开，影像逐页；2019 国文学研究资料馆计划电子化 |
| T-镜像2 | `https://kunishitei.bunka.go.jp/heritage/detail/201/669` | 文化厅著录；`https://ninnaji.jp/about_culturalassets/list/` 仁和寺所藏一览 |
| 断简 | `https://online.bunka.go.jp/heritages/detail/214199` | 卷第二十一、第二十七（仁安 3 年丹波赖基书写） |
| 影印出版 | 东洋医学善本丛书第 1–3 册（筑地书馆，以仁和寺本为底本模写、萧延平本补） | 仅著录，无公开电子 |

**禁止**：ctext.org 脚本抓取；需登录转存的网盘链；把影抄本影像标成仁和寺原件。
'''

HEAD_CLASS = "class_no,class_name,zheng_lei,source_note,witness_id,presence,evidence\n"

# ---------------------------------------------------------------- P6 书目
TASK6 = '''# TASK · MUSE_P6_BIB_oversea_r1_LIGHT

## 0. Identity, language, pack format
Executor: MUSE. Dispatcher: the hub workstation.
Instruction language: **English**. Human-facing output MUST be **Simplified Chinese**.
Quoted titles and imprints stay in traditional characters, never converted.

## 1. What this pack is
**境外汉籍著录调研。零写入。** 把 P01 已得到的线索做成一张**可复核的著录表**，
供主场决定「值得派人取哪一件」，而不是由本包去取。

**本包不下载、不入库、不建库、不裁版系。**

## 2. Write isolation (HARD)
- **本包不含任何数据库，也不得创建数据库。**
- 不得写 `decisions.json` / `ledger.json` / `schema.sql` / 任何 D 记录。
- 不得新增 witness、不得产出版系结论、不得宣布任何阶段完成。

## 3. 要产出的唯一主交付：`bib_register.csv`
字段固定（见 `templates/bib_register.csv`），逐件一行：

`id, 书名(繁体原题), 著者/注者, 版本类型刊/抄/影/丛, 馆藏机构, 請求記号或馆藏号,
卷数, 册数, 存缺, 数字化状态, 件级URL, URL实测状态码, 影像授权, 可获取性等级, 依据, 备注`

规则：
1. **每条 URL 必须实测并记录返回码**（不得写「应可访问」）。
2. 件级 URL 拿不到就留空并在 `依据` 写「仅检索页/馆级页，件页未定位」，**不许编**。
3. 可获取性等级只许三档：`A 可直接取件` / `B 需人工浏览器` / `C 仅著录无公开影像`。

## 4. 覆盖范围（10 组，见 `targets.md`）
灵枢 3 组、太素 3 组、素问补充 1 组（敦煌 P.3287）、难经 1 组（**仅关联文献存档**）、
四馆通用卡点 2 组。**N1《难经》已于 2026-11-07 出核心（D029）**，只作关联文献登记，
不得列为待取目标、不得计入核心覆盖率。

## 5. 另两份交付
- `access_notes.md`：逐馆写「用什么检索式能进、什么进不去、卡在 JS 还是登录还是 WAF」，附实测。
- `dispute_log.md`：与 `targets.md` 冲突的事实，附证据。

## 6. Prohibitions
- 不下大件、不传大件；单文件 > 25 MB 不传。
- 不得用脚本抓 ctext.org（ToS 禁止，且对爬虫返回损坏数据）。
- 不得把「检索索引里有一行」当成「件页已确证」。
- 不得把 S.3287（Stein，英图）与 P.3287（Pelliot，法图）混为一物。
- 不得写「不存在」「无此书」「已排除」。
- 不得自行裁定版系或年代；著录冲突并记，不取舍。

## 7. Return naming
Dispatch : `MUSE_P6_BIB_oversea_r1_LIGHT.zip`
Return   : `MUSE_P6_BIB_oversea_r1_LIGHT_RETURN.zip`
Audit    : `MUSE_P6_BIB_oversea_r1_LIGHT_AUDIT.md`（主场出）

## 8. Text fallback
    按纪律做境外书目：零写入，不下载大件，不建库。把灵枢 3 组、太素 3 组、敦煌 P.3287、
    难经（仅关联文献，D029 已出核心）、四馆卡点做成 bibliographic register，逐条实测 URL
    返回码，件页拿不到就留空并写依据，不许编。输出 bib_register.csv / access_notes.md /
    dispute_log.md。回传包名 MUSE_P6_BIB_oversea_r1_LIGHT_RETURN.zip，人可读输出简体中文。
'''

TARGETS6 = '''# 境外书目 · 10 组覆盖

| # | 组 | 件 | 馆藏 / 入口 | P01 已得线索 |
|---|---|---|---|---|
| 1 | 灵枢 | 黄帝内経素問霊枢経合註 | 国立公文書館 子021-0005 | 件页已开，20 册，张隐庵注，清康熙刊 |
| 2 | 灵枢 | 黄帝内経霊枢（写本） | 京大 RMDA RB00002416 | 24 巻首 1 巻、涩江抽斋、13 册、弘化 2 年 |
| 3 | 灵枢 | 黄帝内經靈樞註證發微 9 巻 | NDL WA7-191 | 官方解题一览著录，件页未开 |
| 4 | 太素 | 黄帝内経太素（影抄本） | 京大 RMDA RB00013384 | 25 册，存卷见 targets |
| 5 | 太素 | 黄帝内経太素（国宝） | 仁和寺 / 文化厅 201/669 | 23 巻（另说 24），无公开全文影像 |
| 6 | 太素 | 四馆单件 | 早稲田 / NDL / 内閣 / HOLLIS | 均未见件页 |
| 7 | 素问 | 敦煌 P.3287（Pelliot chinois 3287） | BnF / IDP | IDP 集合检索有著录；BnF 件页未定位 |
| 8 | 难经 | 新刊勿聴子俗解八十一難経 等 | 福井县立 / 筑波 / 丛书第 26 册 | **已出核心（D029），仅关联文献存档** |
| 9 | 通用 | HOLLIS（哈佛）卡点 | hollis.harvard.edu | JS 发现系统，件页须站内检索 |
| 10 | 通用 | dl.ndl.go.jp 卡点 | NDL | 古典籍件页不被搜索引擎索引，须站内 JS 检索 |

## 硬约束

- 第 8 组只存档，**不列待取目标、不计入核心覆盖率**（D029）。
- P.3287 与 S.3287 是两件东西，混了整条线索作废。
- 每条 URL 实测返回码；`仅检索页` ≠ `件页确证`。
'''

LINKS6 = '''# 境外书目 · 入口清单

| 馆 | 入口 | 已知卡点 |
|---|---|---|
| 国立公文書館（内閣文庫） | `https://www.digital.archives.go.jp/` | 件页可达；fond 页 `fonds/2308962` 无太素件页 |
| 京都大学 RMDA | `https://rmda.kulib.kyoto-u.ac.jp/` | 件页与影像公开 |
| NDL | `https://dl.ndl.go.jp/`、`https://ndlsearch.ndl.go.jp/rnavi/oldmaterials/commentaries` | 古典籍件页不进搜索引擎索引，须站内 JS 检索 |
| 早稲田古典籍 | `https://www.wul.waseda.ac.jp/kotenseki/` | 仅检得素问件（ヤ09 00549） |
| 哈佛 HOLLIS | `https://hollis.harvard.edu/` | JS 发现系统，无实活浏览器难取件页 |
| 仁和寺 | `https://ninnaji.jp/about_culturalassets/list/` | 所藏一览，无影像 |
| 文化厅 | `https://kunishitei.bunka.go.jp/`、`https://online.bunka.go.jp/` | 著录确证，影像另见 |
| BnF / Gallica | `https://gallica.bnf.fr/`、`https://archivesetmanuscrits.bnf.fr/` | 站内检索 JS 驱动，cote 检索需人工 |
| IDP | `https://idp.bl.uk/` | 集合检索可达，件级影像页另取 |
| 福井县立 | `https://www.library-archives.pref.fukui.lg.jp/tosyo/category/shirukityou/192.html` | 贵重图书页可达 |

**禁止**：ctext.org 脚本抓取。
'''

HEAD_BIB = ("id,书名,著者注者,版本类型,馆藏机构,请求记号,卷数,册数,存缺,数字化状态,"
            "件级URL,URL实测状态码,影像授权,可获取性等级,依据,备注\n")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def build_empty_db(path, prefix):
    src = open(os.path.join(WS, "schema.sql"), encoding="utf-8").read()
    if os.path.exists(path):
        os.remove(path)
    con = sqlite3.connect(path)
    con.executescript(src)
    con.commit()
    con.close()


def pack(name, task, index, extra):
    extra = dict(extra)
    meta_extra = extra.pop("_meta", {})
    entries = {}
    for arc, rel in SPEC.items():
        entries[arc] = open(os.path.join(WS, rel), "rb").read()
    entries["skill/classic-edition-collation_skill_v1.0.zip"] = open(SKILL, "rb").read()
    entries["scripts/selfcheck.py"] = SELFCHECK.encode()
    entries["scripts/verify_sha256.py"] = VERIFY.encode()
    if meta_extra.get("book_db"):
        entries["scripts/id_guard.py"] = open(IDGUARD, "rb").read()
    entries["templates/receipt_template.md"] = RECEIPT.encode()
    entries["templates/file_facts.csv"] = FACTS.encode()
    entries["templates/gaps.md"] = GAPS.encode()
    entries["templates/dispute_log.md"] = DISPUTE.encode()
    entries["TASK.md"] = task.encode()
    entries["INDEX.md"] = index.encode()
    entries.update(extra)

    meta = {
        "package": name,
        "version": "r1",
        "target": "MUSE",
        "built": BUILT,
        "entry_point": "TASK.md",
        "return_name": name.replace(".zip", "_RETURN.zip"),
        "audit_name": name.replace(".zip", "_AUDIT.md"),
        "language": {"instruction": "en", "output": "zh-CN",
                     "quoted_classical_text": "keep traditional, never convert"},
        "constraints": {"max_upload_mb": 25, "ascii_filenames_only": True,
                        "merge_spec": "merge_spec.md",
                        "decisions_ledger_writes": "forbidden"},
        "siblings": ["MUSE_P3_LS_find_r1_LIGHT.zip", "MUSE_P4_TS_find_r1_LIGHT.zip",
                     "MUSE_P6_BIB_oversea_r1_LIGHT.zip"],
    }
    meta.update(meta_extra)

    files = [{"path": k, "bytes": len(v), "sha256": sha(v)} for k, v in sorted(entries.items())]
    meta["files"] = files
    out = os.path.join(OUT, name)
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for k, v in sorted(entries.items()):
            z.writestr(k, v)
        z.writestr("manifest.json", json.dumps(meta, ensure_ascii=False, indent=2).encode())

    z = zipfile.ZipFile(out)
    names = z.namelist()
    bad = [f["path"] for f in files if sha(z.read(f["path"])) != f["sha256"]]
    nonascii = [n for n in names if any(ord(c) > 127 for c in n)]
    sz = os.path.getsize(out)
    print("%-42s %8d B (%.2f MB) | 条目%3d | testzip=%s | 非ASCII=%d | sha不符=%d | 唯一=%s"
          % (name, sz, sz / 1048576, len(names), z.testzip(), len(nonascii), len(bad),
             len(names) == len(set(names))))
    print("   sha256:", sha(open(out, "rb").read()))
    z.close()
    return out, sha(open(out, "rb").read()), sz


INDEX3 = """# 包内索引 · P3 灵枢

读取顺序：`TASK.md` → `merge_spec.md`（**写权限与 ID 前缀**）→ `targets.md` → `links.md` → `spec/PROMPT_EN.md` §1。

| 路径 | 用途 |
|---|---|
| `TASK.md` | 英文指令，输出简体中文 |
| `merge_spec.md` | 合库规格：`LS-` 前缀、一包一库、整数主键规则、门禁 run_id |
| `targets.md` | L1/L2/L3 + 3 组镜像，含「不判版系」边界 |
| `links.md` | 书格后端 API、书简目入口、镜像著录页 |
| `state/neijing_ls.db` | **空库**，已按 schema 建好，只写这一个 |
| `scripts/id_guard.py` | 前缀守门，提交前必跑：`python3 scripts/id_guard.py state/neijing_ls.db LS-` |
| `scripts/selfcheck.py` | 包内自检 |
| `scripts/verify_sha256.py` | 大件哈希流式实算 |
| `templates/` | 回执、文件事实、缺件、争议、篇目骨架、卷次起页表 |
| `spec/` | 公共地基（schema / GOAL / PROMPT_EN / 审核意见 / 分发方案 / D029 / 并行方案 / 索引快照） |
| `skill/` | classic-edition-collation skill 原样 |
| `manifest.json` | 逐文件 sha256 |
"""

INDEX4 = """# 包内索引 · P4 太素

读取顺序：`TASK.md` → `merge_spec.md` → `targets.md` → `links.md` → `spec/PROMPT_EN.md` §1。

| 路径 | 用途 |
|---|---|
| `TASK.md` | 英文指令，输出简体中文 |
| `merge_spec.md` | 合库规格：`TS-` 前缀、一包一库 |
| `targets.md` | T1 + 3 组镜像；**太素是类编注解本，不是素问刻本** |
| `links.md` | 书简目 book/6、京大 RMDA、文化厅、仁和寺 |
| `state/neijing_ts.db` | **空库**，只写这一个 |
| `scripts/id_guard.py` | 前缀守门：`python3 scripts/id_guard.py state/neijing_ts.db TS-` |
| `templates/` | 回执、文件事实、缺件、争议、十九类表、存缺卷表 |
| `spec/` `skill/` `manifest.json` | 公共地基、skill 原样、逐文件哈希 |
"""

INDEX6 = """# 包内索引 · P6 境外书目

读取顺序：`TASK.md` → `targets.md` → `links.md` → `spec/PROMPT_EN.md` §1。

| 路径 | 用途 |
|---|---|
| `TASK.md` | 英文指令，输出简体中文；**零写入** |
| `targets.md` | 10 组覆盖与边界（难经仅存档，D029） |
| `links.md` | 10 个馆的入口与已知卡点 |
| `templates/bib_register.csv` | 著录表表头（唯一主交付） |
| `templates/receipt_template.md` | 逐件回执 |
| `templates/gaps.md` / `dispute_log.md` | 缺件与争议 |
| `scripts/contract_notes.md` | 与主场的数据契约：字段、三档可获取性、禁止项 |
| `spec/` `skill/` `manifest.json` | 公共地基、skill 原样、逐文件哈希 |

**本包含无数据库，也不建数据库。**
"""

CONTRACT = """# 数据契约 · P6 → 主场

## 主交付
`bib_register.csv`，UTF-8 with BOM，逗号分隔，16 列固定，逐件一行。

| 列 | 取值要求 |
|---|---|
| `id` | `BIB-<组号>-<序号>`，如 `BIB-01-001` |
| `书名` | 繁体原题照录，不转简；无题名时写著录页原写 |
| `著者注者` | 照录，多入并列用「、」 |
| `版本类型` | 只许：刊本 / 抄本 / 影抄本 / 影印本 / 丛书本 / 写本 |
| `卷数` `册数` | 数字；不确定写「未详」 |
| `存缺` | 如「存卷2-3,5-6…欠1,4,7」 |
| `数字化状态` | 未数字化 / 部分 / 全 / 未详 |
| `件级URL` | 拿不到**留空**，不得填馆级页凑数 |
| `URL实测状态码` | 实测 HTTP 码，如 200/403/超时写 `timeout` |
| `影像授权` | 照录馆方标示（如 Free license attribution / 公开 / 未标注） |
| `可获取性等级` | **只许 A / B / C**：A 可直接取件、B 需人工浏览器、C 仅著录无公开影像 |
| `依据` | 该行的证据来源；「仅检索页」必须写明 |
| `备注` | 冲突、异说、坑 |

## 三条红线
1. 状态码必实测，不许推。
2. 件页 ≠ 检索页，混了整行作废。
3. 难经组（第 8 组）只存档，**不进任何「待取」统计**（D029）。
"""


def main():
    if os.path.isdir(BUILD):
        shutil.rmtree(BUILD)
    os.makedirs(BUILD, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)

    # P3
    db3 = os.path.join(BUILD, "neijing_ls.db")
    build_empty_db(db3, "LS-")
    e3 = {
        "state/neijing_ls.db": open(db3, "rb").read(),
        "targets.md": TARGETS3.encode(),
        "links.md": LINKS3.encode(),
        "templates/chapter_skeleton.csv": HEAD_SKEL.encode(),
        "templates/volume_map.csv": HEAD_VOL.encode(),
        "_meta": {"book": "灵枢", "id_prefix": "LS-", "book_db": "state/neijing_ls.db"},
    }
    pack("MUSE_P3_LS_find_r1_LIGHT.zip", TASK3, INDEX3, e3)

    # P4
    db4 = os.path.join(BUILD, "neijing_ts.db")
    build_empty_db(db4, "TS-")
    e4 = {
        "state/neijing_ts.db": open(db4, "rb").read(),
        "targets.md": TARGETS4.encode(),
        "links.md": LINKS4.encode(),
        "templates/class_index.csv": HEAD_CLASS.encode(),
        "templates/volume_map.csv": HEAD_VOL.encode(),
        "_meta": {"book": "太素", "id_prefix": "TS-", "book_db": "state/neijing_ts.db"},
    }
    pack("MUSE_P4_TS_find_r1_LIGHT.zip", TASK4, INDEX4, e4)

    # P6
    e6 = {
        "targets.md": TARGETS6.encode(),
        "links.md": LINKS6.encode(),
        "templates/bib_register.csv": HEAD_BIB.encode(),
        "scripts/contract_notes.md": CONTRACT.encode(),
        "_meta": {"book": "境外书目", "writes": "none", "book_db": None},
    }
    pack("MUSE_P6_BIB_oversea_r1_LIGHT.zip", TASK6, INDEX6, e6)


if __name__ == "__main__":
    main()
