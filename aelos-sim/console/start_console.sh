#!/usr/bin/env bash
# 乐聚 Aelos 语音交互 + VLA 仿真控制台 —— 一键启动
# 用法: bash start_console.sh [start|stop|status|restart]
set -u
DIR="$HOME/leju_sim"
PORT=8400
LOG="$DIR/console/server.log"

pid_on_port() {
  ss -lntp 2>/dev/null | grep ":$PORT " | grep -oP 'pid=\K[0-9]+' | head -1
}

case "${1:-start}" in
  start)
    P=$(pid_on_port)
    if [ -n "$P" ]; then echo "already running pid=$P on :$PORT"; exit 0; fi
    cd "$DIR" || exit 1
    source venv/bin/activate
    export MUJOCO_GL=egl
    (setsid python console/server.py > "$LOG" 2>&1 < /dev/null &)
    sleep 12
    P=$(pid_on_port)
    if [ -n "$P" ]; then
      echo "started pid=$P"
      curl -s -m 5 "http://127.0.0.1:$PORT/state"; echo
    else
      echo "FAILED to start; last log:"; tail -20 "$LOG"
    fi
    ;;
  stop)
    P=$(pid_on_port)
    if [ -n "$P" ]; then kill "$P" && echo "stopped pid=$P"; else echo "not running"; fi
    ;;
  restart)
    bash "$0" stop; sleep 2; bash "$0" start
    ;;
  status)
    P=$(pid_on_port)
    echo "pid=$P"
    curl -s -m 5 "http://127.0.0.1:$PORT/state"; echo
    ;;
  *)
    echo "usage: $0 [start|stop|status|restart]"; exit 1
    ;;
esac
