#!/usr/bin/env bash
# 묶은 서버를 레포 밖에 놓고, 켜져 있으면 새것으로 다시 켠다.
# 레포의 파일을 바로 돌리면 고치다 만 코드가 진짜 저장에 붙는다
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
ROOT="${GAME_ROOT:-$HOME/.local/share/geumsu}"
APP="$ROOT/app"
mkdir -p "$APP"
[ -f "$APP/main.js" ] && cp "$APP/main.js" "$APP/main.before.js"
for f in dist-server/main.js server/run.sh; do
  to="$APP/$(basename "$f")"
  cp "$f" "$to.new"
  mv "$to.new" "$to"
done
echo '{"type":"module"}' > "$APP/package.json"
pid="$ROOT/data/pid"
if [ -f "$pid" ] && grep -q "$APP/main.js" "/proc/$(cat "$pid")/cmdline" 2>/dev/null; then
  kill -TERM "$(cat "$pid")"
  echo '새것으로 다시 켠다'
else
  echo "놓았다. 켜는 법: bash $APP/run.sh game"
fi
