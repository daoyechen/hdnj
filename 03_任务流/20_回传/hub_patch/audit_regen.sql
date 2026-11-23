-- 交付 CSV 再生 SQL（GOAL §2.1 硬规定：每份交付 CSV 必须能由本文件的一条 SQL 重生成）
-- 适用库：state/neijing.db（工作区布局为 data/neijing.db），二者结构一致
-- 复原说明：本文件在 2026-11-07 总包中缺失（回归），2026-11-07 P2-P00 r2 验收时由主场从
--           `交付/muse/素问贯通_P0审计修复包_20261106.zip` 复原，并修正 04 的缺列缺陷：
--           原 SQL 末列为 confidence_basis（11 列），实际 CSV 有 12 列，缺 v.review_status，
--           按原 SQL 生成不出 04 报表。本版已补 v.review_status。
-- 实测（2026-11-07，对 state/neijing.db）：04/05/07 三份均可逐字重生成，行数 2840 / 785 / 493。

-- ── 04_L3_异文候选表.csv（12 列 / 2840 行，逐字一致已验）
SELECT v.variant_id, v.passage_id, CAST(substr(v.passage_id,4,3) AS INTEGER) AS chapter_no,
       v.base_char_start, v.base_char_end, v.base_reading,
       vr.witness_id AS other_witness, vr.reading AS other_reading,
       v.kind, v.confidence, v.confidence_basis, v.review_status
FROM variant v JOIN variant_reading vr ON vr.variant_id = v.variant_id
 AND vr.witness_id <> 'SS-LINYI-SJM'
ORDER BY v.variant_id;

-- ── 05_L4_新校正引文表.csv（10 列 / 785 行，逐字一致已验）
SELECT citation_id, chapter_id, passage_id, cited_work, claim_type, cited_reading, raw_text,
       char_start, char_end, extract_rule
FROM citation ORDER BY citation_id;

-- ── 07_待人工确认.tsv（8 列 / 493 行，制表符分隔，逐字一致已验）
SELECT item_id, kind, ref_id, witness_id, reason, status, created_at, resolution
FROM review_queue ORDER BY item_id;

-- ── 08_卷次起页表.csv（源文件即 data/meta/volume_page_map.csv，非数据库投影）
--    见 P0/08 与 data/meta/volume_page_map.csv（25 行数据 + 表头）

-- ── G3 判据（GOAL §8 原文）：返回 0 行才算通过
SELECT chapter_id, witness_id, coverage_rate FROM v_coverage WHERE coverage_rate < 0.90;

-- ── G1 孤儿查询（GOAL §8 原文）：必须为 0
SELECT count(*) FROM variant v
LEFT JOIN passage p USING(passage_id)
LEFT JOIN passage_text pt ON pt.passage_id = v.passage_id AND pt.witness_id <> 'SS-LINYI-SJM'
WHERE p.passage_id IS NULL OR pt.passage_id IS NULL;

-- ── G6 口径：785 条 vs distinct 段数（应得 785 / 551）
SELECT COUNT(*), COUNT(DISTINCT raw_text) FROM citation;
