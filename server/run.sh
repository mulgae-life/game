#!/usr/bin/env bash
# 서버와 바깥 통로를 켜 두고, 죽으면 되살린다.
#   run.sh game   게임 서버
#   run.sh net    바깥 통로(Tailscale). 관리자 권한 없이 돈다
#   run.sh tool … 서버를 돌보는 일. 인자 없이 부르면 쓰는 법이 나온다
set -uo pipefail
umask 077

ROOT="${GAME_ROOT:-$HOME/.local/share/geumsu}"
export GAME_HOME="${GAME_HOME:-$ROOT/data}"
APP="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HOPELESS=78
what="${1:-}"
[ $# -gt 0 ] && shift

# 서버가 뚫려도 이 사용자의 다른 파일을 읽거나 다른 것을 실행하지 못하게 막는다. 네트워크와 유닉스 소켓은 막지 못한다
game() {
  exec node --permission --allow-net --allow-fs-read="$APP" --allow-fs-read="$GAME_HOME" --allow-fs-write="$GAME_HOME" \
    --max-old-space-size=512 --disable-warning=ExperimentalWarning "$APP/main.js" "$@"
}
net() {
  exec "$ROOT/bin/tailscaled" --tun=userspace-networking --statedir="$ROOT/net" --socket="$ROOT/net/sock" --port=0
}

mkdir -p "$GAME_HOME" "$ROOT/net"
case "$what" in
  game | net) ;;
  tool)
    # 서버가 살아 있으면 옮겨 둔 자료에 계속 적는다. 잠금은 서버가 함께 쥐고 있다
    if [ "${1:-}" = restore ]; then
      exec 9>"$ROOT/game.lock"
      flock -n 9 || { echo '서버가 켜져 있다. run.sh game을 먼저 끈다'; exit 1; }
    fi
    game "${@:-help}"
    ;;
  *) sed -n '2,5p' "${BASH_SOURCE[0]}"; exit 2 ;;
esac

# 같은 것을 둘 띄우지 않는다
exec 9>"$ROOT/$what.lock"
flock -n 9 || { echo "$what: 이미 켜져 있다"; exit 1; }

stop=0
child=''
# 뒤에서 돌리고 기다려야 신호를 바로 듣는다. 들은 신호는 서버에 넘긴다
trap 'stop=1; [ -n "$child" ] && kill -TERM "$child" 2>/dev/null' INT TERM HUP
rest=1
while [ "$stop" = 0 ]; do
  start=$SECONDS
  "$what" &
  child=$!
  wait "$child"
  code=$?
  if [ "$stop" = 1 ]; then
    wait "$child"
    break
  fi
  child=''
  if [ "$code" = "$HOPELESS" ]; then
    echo "$what: 다시 켜도 나아지지 않는 잘못이라 멈춘다"
    exit "$code"
  fi
  # 한참 돌다 꺼진 것은 바로, 켜자마자 죽기를 거듭하면 1분까지 늘려 가며 쉰다
  [ $((SECONDS - start)) -gt 60 ] && rest=1
  echo "$(date '+%F %T') $what: 꺼졌다($code). ${rest}초 뒤에 다시 켠다"
  sleep "$rest" &
  wait $!
  rest=$((rest * 2 > 60 ? 60 : rest * 2))
done
