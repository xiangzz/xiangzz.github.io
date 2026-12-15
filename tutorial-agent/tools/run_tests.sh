#!/usr/bin/env bash
# 用法: tools/run_tests.sh <py|ts> <章节目录> <脚本...>
# 429/5xx 限流很常见：文件间间隔 2s，失败的文件等 15s 后自动重试一次
set -u
# 凭据从项目根目录的 .env.local 读取（已 gitignore，不会进仓库）
ENV_FILE="$(cd "$(dirname "$0")/.." && pwd)/.env.local"
if [ -f "$ENV_FILE" ]; then set -a; source "$ENV_FILE"; set +a; fi
: "${OPENAI_API_KEY:?请先在项目根目录创建 .env.local（参考 .env.local.example）}"
TIMEOUT="${TIMEOUT:-900}"

MODE="$1"; CHAPTER="$2"; shift 2
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [ "$MODE" = "py" ]; then
  RUN=("$ROOT/.venv/bin/python"); BASE="code"
else
  RUN=(npx tsx); BASE="typescript"
fi

mkdir -p test-logs
PASS=0; FAIL=0
for f in "$@"; do
  dir="$BASE/$CHAPTER"
  log="$ROOT/test-logs/${MODE}_${CHAPTER}_${f%.*}.log"
  (cd "$dir" && "$ROOT/.venv/bin/python" "$ROOT/tools/with_timeout.py" "$TIMEOUT" "${RUN[@]}" "$f") > "$log" 2>&1
  code=$?
  for wait in 10 30; do
    [ $code -eq 0 ] && break
    echo "  ↳ 失败，${wait}s 后重试…" >&2
    sleep $wait
    (cd "$dir" && "$ROOT/.venv/bin/python" "$ROOT/tools/with_timeout.py" "$TIMEOUT" "${RUN[@]}" "$f") > "$log" 2>&1
    code=$?
  done
  if [ $code -eq 0 ]; then
    echo "PASS  $CHAPTER/$f  ($(wc -l < "$log" | tr -d ' ') 行输出)"
    PASS=$((PASS+1))
  else
    echo "FAIL  $CHAPTER/$f  (exit=$code) —— 日志尾部:"
    tail -4 "$log" | sed 's/^/      /'
    FAIL=$((FAIL+1))
  fi
  sleep 2
done
echo "== $MODE $CHAPTER: $PASS 通过 / $FAIL 失败 =="
