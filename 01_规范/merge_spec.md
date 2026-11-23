# 合库规格 · merge_spec v1（2026-11-07）

适用于 P3 灵枢、P4 太素 及后续按书切分的所有包。**这是主场合并的唯一依据，包内不得自行改写。**

---

## 1. 命名空间（硬约定）

| 书 | 前缀 | chapter_id | passage_id | variant_id | witness_id |
|---|---|---|---|---|---|
| 素问 | `SS-` | `SS-001` | `SS-001-0007` | `V-SS-001-0007-01` | `SS-LINYI-SJM` |
| **灵枢** | **`LS-`** | `LS-001` | `LS-001-0007` | `V-LS-001-0007-01` | `LS-XXX-YYYY` |
| **太素** | **`TS-`** | `TS-001` | `TS-001-0007` | `V-TS-001-0007-01` | `TS-XXX-YYYY` |

- `witness_id` 格式：`<书前缀><来源简称>-<载体码>`，例：`LS-SHUGE-24J`、`TS-KYOTO-YC`。
- 前缀一经分配不得修改；外包不得新造前缀（除 `SS-`/`LS-`/`TS-` 外一律拒收）。
- `chapter.canonical_no` 在本书内连续，不跨书。

## 2. 一包一库

- 每包只写自己那本书的库：`state/neijing_ls.db` 或 `state/neijing_ts.db`。
- **禁止触碰 `neijing.db`**（素问真源，在 MUSE 主工作区）。
- 库由包内 `spec/schema.sql` 建，**不得改表结构**（新增表/列一律拒收）。
- 提交前必须 `PRAGMA integrity_check` = ok、`PRAGMA foreign_key_check` 0 行。

## 3. 整数主键（合并时由主场重编号）

`review_queue.item_id` 与 `fetch_log.id` 是 `AUTOINCREMENT`，各库都从 1 起。**包内不要手动指定这两个值**，交给 SQLite。

合库时主场按包顺序重编号，并生成映射表：

```
merge/item_id_map.csv   old_item_id, new_item_id, package
merge/fetch_id_map.csv  old_id,      new_id,      package
```

**前提条件**：`review_queue.ref_id` 只允许存 **带前缀的文本 ID**（如 `LS-001-0007`），**禁止存本包内的自增数字**。存数字的一律退回。

## 4. 门禁 run_id

`qa_result` 主键是 `(run_id, gate, scope)`，多包同 run_id 会互相覆盖。

- 必须带书包前缀：`p3-ls-20261107`、`p4-ts-20261107`。
- **禁止使用 `p0-*`、`p2-*` 等素问 run_id。**
- 门禁只跑自己那本书，不得对全书库做全局断言。

## 5. 允许与禁止

**允许写入**：`witness`、`chapter`、`chapter_map`、`passage`、`passage_text`、`variant`、`variant_reading`、`citation`、`fetch_log`、`review_queue`、`qa_result`（本书前缀内）。

**一律禁止**：

- 改 `schema.sql`、`spec/10_goal_p0.md`、门禁阈值、`v_coverage` 视图定义
- 写 `decisions.json`、`ledger.json`（决策与台账由主场单点维护）
- 跨书写数据；题名相同也不行
- 把「文件已取得」写成「已完成校勘」
- 自行宣布阶段完成或 P0/P3/P4 结项
- 未取得项写「不存在」「无此书」「已排除」

## 6. 回传包必备

`TASK.md` 要求的全部交付件 + `PACK_VERSION.md`（含本包 sha256 与源派发包 sha256）+ `manifest.json`（逐文件 sha256）+ 自检脚本可跑（exit=0）+ **全 ASCII 文件名** + **< 25 MB**。

修订只升 `_rN`，禁止同名覆盖。

## 7. 主场合并检查项（收到包后必跑）

1. 前缀检查：`scripts/id_guard.py` 通过（无越界前缀）。
2. `integrity_check` = ok、`foreign_key_check` = 0。
3. `review_queue.ref_id` 全为带前缀文本。
4. `qa_result.run_id` 带本书前缀。
5. 行数与回执自述一致（不允许「约」「左右」）。
6. 无跨书 `witness_id`、无素问 run_id。

任一项不过 → 退回该包，不合库。
