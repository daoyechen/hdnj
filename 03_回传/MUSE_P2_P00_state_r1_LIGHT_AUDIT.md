# 验收报告 · MUSE_P2_P00_state_r1_LIGHT_RETURN

> 主场出具，2026-11-07。验收对象：`03_回传/MUSE_P2_P00_state_r1_LIGHT_RETURN.zip`
> 整包 sha256 `aaa6e82826eba934e8269764be99226cbfd53e0260935214a4eb6838144083c9`（1,015,377 B）
> 结论：**数据层通过，文档层不通过。不签收，发 r2 修复；但库本身可直接使用。**

---

## 1. 包校验（通过）

| 项 | 实测 |
|---|---|
| `testzip` / 条目 | OK / 15 条目，解压 4,934,950 B |
| 文件名 | **全 ASCII**，无中文条目，无未置 UTF-8 flag 项 |
| `manifest.json` | 14 条逐文件 sha256 + 字节数，独立复算 **0 不符、0 缺失、0 未登记、0 多余** |
| `version.md` | 源包 sha256 `fb68b5cc…5208c` 与主场派发包**完全一致** |
| `self_check.py` | 实跑 exit=0（14 files / 0 mismatch / db integrity ok / G3 passed=0） |

## 2. 数据层（通过，可直接使用）

以总包 `01_数据库/neijing.db` 为基线做全库 diff：

| 表 | 旧 → 新 |
|---|---|
| `qa_result` | 19 → 28（+9，新 run `p2-p00-20261107`） |
| `witness` | 6 → 10（+4，本机影印文件事实登记） |
| 其余 10 表 | **行数全未变**：chapter 81、chapter_map 486、passage 1930、passage_text 3969、variant 2840、variant_reading 5680、citation 785、fetch_log 63、review_queue 493、sqlite_sequence 2 |

- 原 6 行 `witness` 逐字段比对**未被改动**；新增 4 行 `chapter_map` 数为 0、无 `passage_text`，确为纯文件事实登记。
- 视图 / 索引 / 表结构：新旧 `sqlite_master.sql` 逐字一致（2 视图 / 14 索引 / 12 表结构全同）。**阈值与 `v_coverage` 定义确实没动。**
- `pragma integrity_check = ok`。
- 禁令守住：残差 83 / 暂缓 577 / 篇 77 未裁，1480 条落库结论未改，未宣布 P0 结项。

### 2.1 sha256 硬核验证（主场实算本机原件）

对 `任务1`–`任务4` 共 2.3 GB PDF 逐文件流式实算，**四个哈希与 `witness` 表登记全部一致**：

| 任务 | 字节 | sha256 前缀 | 结果 |
|---|---:|---|---|
| 1 杨守敬题记本 | 303,489,447 | `e37b5040…` | OK |
| 2 顾从德覆宋刊本 | 989,837,369 | `ad865150…` | OK |
| 3 影宋刊本 | 994,313,772 | `a87e3490…` | OK |
| 4 故宫第 1 册 | 43,218,012 | `cad3dca0…` | OK |

不是抄回执。四件版系一律标「待裁定」、`edition_group` 留空，禁核 W1 等约束都写进了 notes。

### 2.2 九道门禁独立复算（数值全部真实）

| 门禁 | 报告值 | 主场独立复算 |
|---|---:|---|
| G0 chapter | 81 | 81 |
| G1 孤儿 | 0 | 0 |
| G1b error_rate | 0.0779 | 0.0779 |
| G2 chapter_map | 486 / diff 0 | 486 |
| G3 min_coverage | 0.5625 / `passed=0` | **0.5625，`passed=0`**，`v_coverage <0.90` 返回 2 行（SS-072 0.5625、SS-073 0.8689，均 W3）；W2 最低 0.9545 |
| G4 守恒 | 0 | passage 1930 |
| G5 重截 | 10/10 | 抽样 10/10；**全量 2068/2264 = 91.3%** 复算一致 |
| G6 citation | 785 | 785 |
| SS-072 压 low | 非 low 0 | 全篇 **85** 条 variant，非 low **0** |

`G3` 保持判负、原始覆盖率保留、D023 规则执行到位。**唯一不利数字（G5 全量 91.3%）被主动写进《争议与疑难清单》，没有藏**，这一点值得肯定。

### 2.3 决策与台账

`decisions.json` 28 条，新增 **D026**（包4 结案，按用户裁决逐条落地，含「亡」字定答与三处前提纠错）、**D027**（书格后端可达、撤销人工标记、p2 直链已死 403）。`ledger.json` 已刷新：W1 error_rate 0.0779、W4 `acquired=true`、计数器全量实测、新增 `latest_gate_run` 与 `p2_p00` 段。缺书清单 v1 覆盖 12 部，三级口径齐全，**未写「不存在」**，并主动标出 N1《难经》的范围争议。

---

## 3. 不通过项（r2 必修）

### 【P0-1】三处文档仍是「加增补段、正文不回改」——第三次复发

TASK 第 5 项写的是**回改**，交付的是**追加**「以本段为准」。同一文件内自相矛盾：

| 文件 | 正文残留（行号） | 与增补段冲突 |
|---|---|---|
| `deliver/06_quality_report_fixed.md` | :54「**P0 未结项**：G3 判负待用户最终处置」 | 增补段称 D025 流程层结项 |
| `deliver/audit_landing_fixed.md` | :34「12 篇低覆盖…**待用户决定**」、:46「**P0 未结项**」 | 增补段称仅余 W3 两篇、D025 已签 |
| `deliver/pkg_readme_fixed.md` | :3「**P0 未结项**」、:14「G3 不通过（**12 篇** <0.90）」、:36「**P0 未结项**」 | 同上 |

`pkg_readme_fixed.md:47` 甚至自己写「已发出的修复包 zip 为历史快照，其包内 README **未回改**」。上一轮打回的正是这个，本次 TASK 也明确要求「不许自相矛盾」。

**改法**：直接改正文句子，不是再追加一段。正文保留 `p0-20261105` 旧门禁表作审计轨迹可以，但必须在该表标题或表下注明「历史快照，已作废」，且不得再出现「P0 未结项 / 12 篇 <0.90 / 待用户决定」作为当前状态。

### 【P0-2】`scripts/p2p00_gates.py` 在包内跑不起来

第 8 行 `DB = BASE / "data/neijing.db"` 硬编码了工作区布局；包内实际库在 `state/neijing.db`。解包实跑报 `sqlite3.OperationalError: unable to open database file`。门禁数值虽经主场独立复算为真，但**包内没有可复跑的入口**，与 GOAL §2.1「可复现」不符。

**改法**：改为按候选路径探测（`state/neijing.db` → `data/neijing.db` → 环境变量），并允许 `--db` 参数；在 `INDEX.md` 写明复跑命令。

### 【P0-3】D027 与 `dispatch/pkg4_index_row.md` 正文冲突

D027 已「撤销包 1/2/3 的必须人工标记」，但该索引 :15 正文仍写「本机（VM）对该后端**仍不可达**，包 2/3 **继续人工通道**」，开篇也仍写「本机（自动化环境）做不到、需人工执行」。只把包 4 那一行改成 done。**决策落库了、文档没同步。**

**改法**：正文改为「书格后端公开 API 可达（D027），包 1/2/3 已由脚本通道取得，历史人工标记为旧域名时期遗留、已撤销」；保留 p2 直链已死的事实。

### 【P1-4】增补段引用了包内不存在的路径

三份 fixed 文档的增补段都指向 `deliver/门禁实测值表_P2-P00_20261107.md`，包内实际文件是 `deliver/gates_table_p2p00.md`。而且这是中文名，与本包「全 ASCII 名」纪律相反。**改法**：统一改为包内实际 ASCII 路径。

### 【P1-5】SS-072 的 13 条错误数字仍在

`06_quality_report_fixed.md:35`、`pkg_readme_fixed.md:39` 仍写「全篇 variant 共 13 条」。实测**全篇 85 条**，13 只是原本非 low 被压低的那部分。上一轮复核已指出，本次仍未改。**改法**：改为「全篇 85 条 variant，其中 13 条原 medium 已压 low，复查非 low 0 条」。

### 【P1-6】`witness` 计数口径需一条 D 记录

`witness` 从 6 → 10，其中 4 件是文件事实登记（含故宫件，D026 规定「不新增独立 witness」）。承接方已在争议第 2 条主动请示，**处置可接受**（无 chapter_map、无对校、notes 已声明非独立 witness），但必须补 **D028** 口径声明：

> `witness` 表 10 行 = 6 个校勘见证（有 chapter_map）+ 4 件文件事实登记（无 chapter_map，非独立 witness）。所有按 witness 计数、门禁、覆盖率、版本覆盖率的统计，**一律以 6 个校勘见证为准**；不得把 10 读作「已收 10 本」。不改 schema。

否则下游必然把登记量误读成校勘量——这是本项目反复出现的风险点。

---

## 4. 争议清单主场裁决（6 条）

| # | 争议 | 主场裁决 |
|---|---|---|
| 1 | G5 全量重截 91.3%，196 条偏移口径不一 | **挂账，不在 P0 修**。已落库 1480 条裁定依据是双判文本、非偏移，不受影响；但立项清理前，下游不得把这 196 条用于字级定位。列 P3 待办 |
| 2 | 故宫件登记进 witness vs D026 | **接受本轮处置**，按 P1-6 补 D028 口径声明，不改 schema |
| 3 | S3 熊宗立标二级（依据同版 W6，书格本体未定位） | **保留二级**，但注记「依据为同版另一藏件且已结构登记，非书格本体」；不写猜测路径 |
| 4 | N1《难经》是否留在核心 12 部 | **留给用户拍板**。审核意见 §二.6 已指出其非《内经》版本；清单先保留并加注，主场不擅改范围 |
| 5 | 书格后端可达性波动 | **接受**，D027 已记；单次超时不得改判「必须人工 / 不可达」 |
| 6 | 两件新影印缺逐卷起页表 | **挂账**。升结构登记前须由持 PDF 一侧导出书签页码表，另次入账 |

---

## 5. r2 修复指令（可直接回传）

**范围**：只改 4 份文档 + 1 个脚本 + 新增 D028。**不许动 `state/neijing.db`、不许改 `qa_result`、不许改门禁数值与阈值、不许改 `decisions.json` 中 D001–D027 的任何字段。**

```
English operator prompt:

You are fixing the P2-P00 RETURN pack. All human-facing output: Simplified Chinese.
Quoted classical text stays traditional, never converted. All filenames ASCII.

Scope: 4 documents + 1 script + one new decision record. The database is FROZEN.

1. Edit the MAIN BODY of deliver/06_quality_report_fixed.md,
   deliver/audit_landing_fixed.md, deliver/pkg_readme_fixed.md. Remove or rewrite
   every stale current-state claim in the body: "P0 未结项", "12 篇 <0.90",
   "待用户决定", "G3 不通过（12 篇）". Do NOT append another 增补 section. Replace the
   sentences in place. Label the p0-20261105 gate table explicitly as a void historical
   snapshot. Keep the append section only as a dated changelog, not as a competing truth.
2. Replace the reference to deliver/门禁实测值表_P2-P00_20261107.md with the actual
   in-pack ASCII path deliver/gates_table_p2p00.md in all three files.
3. Fix SS-072: 全篇 85 条 variant；其中 13 条原 medium 已压 low；复查非 low 0 条.
   Current text wrongly says 全篇共 13 条.
4. Update dispatch/pkg4_index_row.md body to match D027: the shuge.hanjihebi.com
   public API is reachable, packs 1/2/3 are no longer "must be human", the old
   p2.shuge.org direct link is dead. Keep the 403 fact. Do not only change the 包4 row.
5. Fix scripts/p2p00_gates.py: resolve the DB by probing state/neijing.db then
   data/neijing.db, and accept a --db argument. It must run successfully after
   extraction. Document the rerun command in INDEX.md.
6. Add D028 to state/decisions.json (append only; do not edit D001-D027):
   "witness 表 10 行 = 6 校勘见证（有 chapter_map）+ 4 件文件事实登记（无 chapter_map、
   非独立 witness）。所有按 witness 计数、门禁、覆盖率统计一律以 6 为准；不得读作已收 10 本。
   不改 schema。" basis: 主场验收报告 2026-11-07；reversible: True.
7. Do NOT touch state/neijing.db, qa_result, gate thresholds, v_coverage,
   schema, GOAL, the 1480 landed decisions, hold 577, residue 83, or 篇 77.
   Do NOT announce completion of P0.

Return name: MUSE_P2_P00_state_r1_LIGHT_RETURN_r2.zip
(Revision suffix _r2; NEVER overwrite the r1 RETURN pack.)
Include manifest.json, version.md (with source pack sha256), self_check.py,
and a short 修复对照.md listing before/after for each of the 6 items.
```

中文一句话版（上传卡住时）：

> 只改正文不改库：三份 fixed 文档把「P0 未结项 / 12 篇 / 待用户决定」直接改掉、不再追加增补段；增补段里的中文路径改成 `deliver/gates_table_p2p00.md`；SS-072 改「全篇 85 条、13 条原 medium 压 low」；包4 索引正文同步 D027；`p2p00_gates.py` 改成能解包即跑（探测 `state/neijing.db`，支持 `--db`）；补 D028 声明 witness 10 行 ≠ 10 本。回传 `_r2`，不许覆盖 r1。

---

## 6. 一句话结论

**这一轮真正把库修对了**：只动了该动的两张表，四个 sha256 经主场实算 2.3 GB 原件验证，九道门禁数值逐条可复算，G3 判负诚实保留，连 91.3% 这个不利数字都主动上报。

**没做对的是「改文档」这件事**——第三次用追加段落代替回改正文，导致同一文件里两种状态并存。加上门禁脚本在包内跑不起来，复现链断了一环。修完 P0-1～P0-3 与 D028 即可签收；库不必再动。
