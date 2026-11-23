-- 太素库相关表（摘自 01_规范/schema.sql，仅取本包涉及部分）
CREATE TABLE chapter (
  chapter_id TEXT PRIMARY KEY, canonical_no INTEGER NOT NULL,
  title_norm TEXT NOT NULL, stratum TEXT NOT NULL DEFAULT 'jing',
  canonical_volume INTEGER, work TEXT NOT NULL, UNIQUE (work, canonical_no));
CREATE TABLE passage (
  passage_id TEXT PRIMARY KEY, chapter_id TEXT NOT NULL REFERENCES chapter(chapter_id),
  seq INTEGER NOT NULL, base_witness_id TEXT NOT NULL,
  anchor_type TEXT NOT NULL CHECK (anchor_type IN ('speaker','topic','punct','manual')),
  char_start INTEGER NOT NULL, char_end INTEGER NOT NULL, note TEXT);
CREATE TABLE passage_text (
  passage_id TEXT NOT NULL REFERENCES passage(passage_id),
  witness_id TEXT NOT NULL, text_raw TEXT, text_norm TEXT,
  char_start INTEGER, char_end INTEGER,
  match_status TEXT NOT NULL CHECK (match_status IN ('exact','fuzzy','missing','ambiguous','na')),
  match_score REAL, method TEXT, note TEXT,
  PRIMARY KEY (passage_id, witness_id));
