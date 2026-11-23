#!/usr/bin/env bash
# 把 NAS 书库挂到 02_书库/NAS。
# 软链不入库（.gitignore 有 /02_书库/NAS），换机器或重装后跑这一句即可重建。
set -euo pipefail
cd "$(dirname "$0")"

MOUNT="/Volumes/189XXXX8728/学习/02医"
VAULT="$MOUNT/黄帝内经"

if [ ! -d "$MOUNT" ]; then
  echo "NAS 未挂载：$MOUNT 不存在。" >&2
  echo "先在 Finder 里连 smb://192.168.31.11/189XXXX8728 ，或执行：" >&2
  echo "  open 'smb://192.168.31.11/189XXXX8728'" >&2
  exit 1
fi

if [ ! -d "$VAULT" ]; then
  echo "挂载点存在但没有书库目录：$VAULT" >&2
  echo "这不是空库，是路径不对。停下，不要当空库处理。" >&2
  exit 1
fi

ln -sfn "$VAULT" NAS
echo "已链接：$(pwd)/NAS -> $VAULT"
echo "内容：$(ls "$VAULT" | tr '\n' ' ')"
echo "体积：$(du -sh "$VAULT" 2>/dev/null | cut -f1)"
