#!/bin/sh
set -eu
cd "$(dirname "$0")"

if [ "${1:-}" = "--help" ]; then
  echo '用法: ./setup.sh [--install-only | --manual]'
  exit 0
fi
case "$#" in
  0|1) ;;
  *) echo '用法: ./setup.sh [--install-only | --manual]' >&2; exit 2 ;;
esac
case "${1:-}" in
  ''|--install-only|--manual) ;;
  *) echo '用法: ./setup.sh [--install-only | --manual]' >&2; exit 2 ;;
esac
command -v node >/dev/null && command -v npm >/dev/null || {
  echo '请先安装 Node.js 22+（含 npm）。' >&2
  exit 1
}
node -e 'if (Number(process.versions.node.split(".")[0]) < 22) process.exit(1)' || {
  echo '请使用 Node.js 22 或更高版本。' >&2
  exit 1
}
python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' || {
  echo '请先安装 Python 3.9 或更高版本。' >&2
  exit 1
}
npm ci --no-audit --no-fund

if [ "${1:-}" = --install-only ]; then
  ./node_modules/.bin/lark-cli --version
  exit 0
fi
exec python3 workflow.py setup ${1:+"$1"}
