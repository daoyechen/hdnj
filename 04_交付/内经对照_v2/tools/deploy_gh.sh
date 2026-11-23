#!/usr/bin/env bash
# 把交付源同步到仓库根（GitHub Pages 发布镜像）。
# 根级 index.html 与 data/ 是生成物，不要手改。
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$(cd ../.. && pwd)"
echo "源：$(pwd)"
echo "镜像：$ROOT"
/bin/cp -X index.html "$ROOT/index.html"
/bin/mkdir -p "$ROOT/data"
/bin/cp -X data/*.json "$ROOT/data/"
echo "已同步 index.html + $(ls data/*.json | wc -l | tr -d ' ') 个 json"
