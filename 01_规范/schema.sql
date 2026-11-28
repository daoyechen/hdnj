-- ============================================================
-- 《黄帝内经》版本整理 · P0 数据结构
-- SQLite 3.35+  (JSON1 可选，不依赖)
-- 设计原则：
--   1. 版本实体（版刻）与藏品（印本/扫描/转录）分离
--   2. 异文是多值的：一条经文可有多个异文点，一个异文点可有多家读法
--   3. 引文证据（新校正所引他本）独立成表，不与本版读法混列
--   4. 所有坐标可回溯到 witness 原文偏移，禁止只存文本不存位置
-- ============================================================

PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- ------------------------------------------------------------
-- 1. witness —— 一个可处理的文本载体
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS witness (
  witness_id      TEXT PRIMARY KEY,           -- 如 'SS-LINYI-SJM'
  work            TEXT NOT NULL
                  CHECK (work IN ('素问','灵枢','太素','遗篇','难经')),
  label           TEXT NOT NULL,              -- 人类可读简称
  edition_name    TEXT,                       -- 版刻名
  edition_group   TEXT,                       -- 版片同一性组；同版片共用同一值
  imprint         TEXT,                       -- 刊刻年/刊刻者
  holding         TEXT,                       -- 藏地/藏家/ scan 来源
  carrier         TEXT NOT NULL
                  CHECK (carrier IN ('transcription','facsimile','manuscript')),
  script_profile  TEXT,                       -- 'trad_dominant' | 'simp_dominant' | 'mixed'
  has_annotation  INTEGER NOT NULL DEFAULT 0, -- 是否含注文
  has_xinzheng    INTEGER NOT NULL DEFAULT 0, -- 是否含新校正
  source_url      TEXT,
  local_path      TEXT,
  sha256          TEXT,
  bytes           INTEGER,
  text_verified   TEXT NOT NULL DEFAULT 'unverified'
                  CHECK (text_verified IN ('unverified','spot_checked','verified','rejected')),
  error_rate      REAL,                       -- 抽样核对得到的转录错误率
  is_skeleton     INTEGER NOT NULL DEFAULT 0, -- 是否为坐标骨架
  is_base         INTEGER NOT NULL DEFAULT 0, -- 是否为文字底本
  license_note    TEXT,
  notes           TEXT
);

-- ------------------------------------------------------------
-- 2. chapter —— 规范篇目（骨架层）
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS chapter (
  chapter_id       TEXT PRIMARY KEY,          -- 'SS-001' … 'SS-081'，遗篇 'SS-072'/'SS-073'
  work             TEXT NOT NULL,
  canonical_no     INTEGER NOT NULL,          -- 通行篇次
  title_norm       TEXT NOT NULL,             -- 归一化篇名（繁简统一后，不含"篇第X"）
  stratum          TEXT NOT NULL DEFAULT 'jing'
                   CHECK (stratum IN ('jing','yunqi','yipian','other')),
                                               -- 经文 / 运气七篇 / 遗篇 / 其他
  canonical_volume INTEGER,
  UNIQUE (work, canonical_no)
);

-- ------------------------------------------------------------
-- 3. chapter_map —— 各 witness 的篇如何对应规范篇
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS chapter_map (
  witness_id       TEXT NOT NULL REFERENCES witness(witness_id),
  chapter_id       TEXT NOT NULL REFERENCES chapter(chapter_id),
  witness_volume   TEXT,                      -- 本版卷次原字，如 '卷第二十一'
  witness_order    INTEGER,                   -- 本版内部篇序
  witness_title    TEXT,                      -- 本版篇题原字
  presence         TEXT NOT NULL
                   CHECK (presence IN ('present','absent','merged','appended','fragment')),
  anchor_evidence  TEXT,                      -- 判定依据：'toc_line' | 'title_tag' | 'body_head' | 'manual'
  source_page      TEXT,                      -- 来源页 URL 或 PDF 页码
  note             TEXT,
  PRIMARY KEY (witness_id, chapter_id)
);

-- ------------------------------------------------------------
-- 3b. passage_layer —— 经／注分层（只对有注文的书建行）
--   素问的注文层未入库，故此表在 neijing_ss.db 为空；
--   太素注占 72.9%，text_raw 存全文、本表存分层，两者字数须对得上。
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS passage_layer (
  passage_id      TEXT NOT NULL REFERENCES passage(passage_id),
  witness_id      TEXT NOT NULL REFERENCES witness(witness_id),
  layer           TEXT NOT NULL CHECK (layer IN ('jing','note')),
  text            TEXT,
  chars           INTEGER,
  PRIMARY KEY (passage_id, witness_id, layer)
);

-- ------------------------------------------------------------
-- 4. passage —— 骨架条（坐标单元）
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS passage (
  passage_id       TEXT PRIMARY KEY,          -- 'SS-001-0007'
  chapter_id       TEXT NOT NULL REFERENCES chapter(chapter_id),
  seq              INTEGER NOT NULL,
  base_witness_id  TEXT NOT NULL REFERENCES witness(witness_id),
  anchor_type      TEXT NOT NULL
                   CHECK (anchor_type IN ('speaker','topic','punct','manual')),
                                               -- 发言标记 / 主题句 / 句读 / 人工
  char_start       INTEGER NOT NULL,          -- 在 base_witness 抽取文本中的字符偏移
  char_end         INTEGER NOT NULL,
  text_len         INTEGER GENERATED ALWAYS AS (char_end - char_start) VIRTUAL,
  note             TEXT,
  UNIQUE (chapter_id, seq)
);

-- ------------------------------------------------------------
-- 5. passage_text —— 每条在各 witness 的对应文本
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS passage_text (
  passage_id       TEXT NOT NULL REFERENCES passage(passage_id),
  witness_id       TEXT NOT NULL REFERENCES witness(witness_id),
  text_raw         TEXT,                      -- 原字，不改
  text_norm        TEXT,                      -- 归一化后，仅比对用
  char_start       INTEGER,                   -- 在 witness 全文中的偏移，可回溯
  char_end         INTEGER,
  match_status     TEXT NOT NULL
                   CHECK (match_status IN ('exact','fuzzy','missing','ambiguous','na')),
  match_score      REAL,                      -- 0..1
  method           TEXT,                      -- 'anchor' | 'dp_align' | 'manual'
  note             TEXT,
  PRIMARY KEY (passage_id, witness_id)
);

-- ------------------------------------------------------------
-- 6. variant —— 异文点（以底本为坐标）
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS variant (
  variant_id       TEXT PRIMARY KEY,          -- 'V-SS-001-0007-01'
  passage_id       TEXT NOT NULL REFERENCES passage(passage_id),
  base_char_start  INTEGER NOT NULL,          -- 相对 passage 的偏移
  base_char_end    INTEGER NOT NULL,
  base_reading     TEXT NOT NULL,             -- 底本在此处的字（可能为空 = 脱文）
  kind             TEXT NOT NULL
                   CHECK (kind IN ('衍','脱','倒','通假','异体','注家改','篇次移位','阙文','转录疑误','待判')),
  confidence       TEXT NOT NULL
                   CHECK (confidence IN ('high','medium','low')),
  confidence_basis TEXT,                      -- 判定为该档的具体理由，禁止空填
  evidence         TEXT,                      -- 相关 citation_id 列表 / 上下文摘要
  review_status    TEXT NOT NULL DEFAULT 'auto'
                   CHECK (review_status IN ('auto','human_ok','human_fix','rejected')),
  created_by       TEXT                       -- 脚本名+版本
);

CREATE INDEX IF NOT EXISTS idx_variant_passage ON variant(passage_id);

-- ------------------------------------------------------------
-- 7. variant_reading —— 各 witness 在该异文点的读法
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS variant_reading (
  variant_id       TEXT NOT NULL REFERENCES variant(variant_id),
  witness_id       TEXT NOT NULL REFERENCES witness(witness_id),
  reading          TEXT,                      -- 可为空字符串，表示该本无此字（脱）
  support          TEXT NOT NULL DEFAULT 'direct'
                   CHECK (support IN ('direct','cited','inferred')),
                                               -- 亲见 / 由引文推得 / 推断
  citation_id      TEXT REFERENCES citation(citation_id),
  note             TEXT,
  PRIMARY KEY (variant_id, witness_id, support)
);

-- ------------------------------------------------------------
-- 8. citation —— 新校正中的引文证据（L4 层）
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS citation (
  citation_id      TEXT PRIMARY KEY,
  chapter_id       TEXT NOT NULL REFERENCES chapter(chapter_id),
  passage_id       TEXT REFERENCES passage(passage_id),
  raw_text         TEXT NOT NULL,             -- 新校正原文
  cited_work       TEXT,                      -- '全元起本' | '太素' | '甲乙经' | '脉经' | '千金' | '一本' …
  cited_reading    TEXT,                      -- 所引异文
  claim_type       TEXT
                   CHECK (claim_type IN ('异文','卷次','篇第','音义','训释','体例','存疑')),
  char_start       INTEGER,                   -- 在骨架全文中的偏移
  char_end         INTEGER,
  extract_rule     TEXT                       -- 命中的正则 ID
);

CREATE INDEX IF NOT EXISTS idx_citation_work ON citation(cited_work);

-- ------------------------------------------------------------
-- 9. fetch_log —— 取件可复现记录
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS fetch_log (
  id               INTEGER PRIMARY KEY AUTOINCREMENT,
  witness_id       TEXT REFERENCES witness(witness_id),
  url              TEXT NOT NULL,
  http_status      INTEGER,
  bytes            INTEGER,
  sha256           TEXT,
  ok               INTEGER NOT NULL DEFAULT 0,
  attempts         INTEGER NOT NULL DEFAULT 1,
  fetched_at       TEXT NOT NULL,             -- ISO8601
  error            TEXT
);

-- ------------------------------------------------------------
-- 10. review_queue —— 人工兜底队列（禁止静默丢弃）
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS review_queue (
  item_id          INTEGER PRIMARY KEY AUTOINCREMENT,
  kind             TEXT NOT NULL
                   CHECK (kind IN ('chapter_align','passage_align','variant_kind','source_check','edition_id')),
  ref_id           TEXT,                      -- chapter_id / passage_id / variant_id
  witness_id       TEXT,
  reason           TEXT NOT NULL,
  context          TEXT,                      -- 上下文 200 字
  candidates       TEXT,                      -- JSON: [{loc,score,snippet}]
  status           TEXT NOT NULL DEFAULT 'open'
                   CHECK (status IN ('open','resolved','wontfix')),
  resolution       TEXT,
  created_at       TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_rq_status ON review_queue(status, kind);

-- ------------------------------------------------------------
-- 11. qa_result —— 门禁结果
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS qa_result (
  run_id           TEXT NOT NULL,
  gate             TEXT NOT NULL,             -- 'G1'…'G6'
  scope            TEXT NOT NULL,             -- 'global' 或 chapter_id
  metric           TEXT NOT NULL,
  value            REAL,
  threshold        REAL,
  passed           INTEGER NOT NULL,
  detail           TEXT,
  checked_at       TEXT NOT NULL,
  PRIMARY KEY (run_id, gate, scope)
);

-- ------------------------------------------------------------
-- 12. 便捷视图
-- ------------------------------------------------------------
CREATE VIEW IF NOT EXISTS v_chapter_matrix AS
SELECT c.work, c.canonical_no, c.title_norm, c.stratum,
       cm.witness_id, cm.presence, cm.witness_volume, cm.witness_title,
       cm.anchor_evidence
FROM chapter c
LEFT JOIN chapter_map cm ON cm.chapter_id = c.chapter_id
ORDER BY c.work, c.canonical_no, cm.witness_id;

CREATE VIEW IF NOT EXISTS v_coverage AS
SELECT p.chapter_id,
       pt.witness_id,
       COUNT(*)                                                   AS n_passages,
       SUM(CASE WHEN pt.match_status IN ('exact','fuzzy') THEN 1 ELSE 0 END) AS n_matched,
       ROUND(1.0 * SUM(CASE WHEN pt.match_status IN ('exact','fuzzy') THEN 1 ELSE 0 END) / COUNT(*), 4)
                                                                  AS coverage_rate
FROM passage p
JOIN passage_text pt ON pt.passage_id = p.passage_id
GROUP BY p.chapter_id, pt.witness_id;

-- ------------------------------------------------------------
-- 13. 行间小字位点（条级以下第一层）
--     2026-11-28 起用于灵枢：一条经文内可出现多处小字，passage_layer 只能存连写态，
--     本表按「一处一行」存，带影印页位。与 passage_layer 互不覆盖。
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS passage_note_site (
  passage_id    TEXT NOT NULL REFERENCES passage(passage_id),
  witness_id    TEXT NOT NULL REFERENCES witness(witness_id),
  site_no       INTEGER NOT NULL,              -- 条内第几处，1 起
  anchor_before TEXT,                          -- 定位锚：该处前 10 字
  anchor_after  TEXT,
  text          TEXT NOT NULL,                 -- 该处小字（照录）
  page          TEXT,                          -- 影印页位 p###r / p###l
  note_kind     TEXT CHECK (note_kind IN ('直音','反切','义训','校记','未定')),
  verdict       TEXT CHECK (verdict IN ('ok','filled','illegible','retype')),
  evidence      TEXT,
  source_pack   TEXT,
  PRIMARY KEY (passage_id, witness_id, site_no)
);
