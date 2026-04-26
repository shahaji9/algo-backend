#!/bin/bash
# s2trade lifecycle wrapper.
# Usage: ./run.sh {start|stop|restart|status|tail|symbols|migrate|shell}

set -e

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV="$PROJECT_DIR/venv"
LOG_DIR="$PROJECT_DIR/logs"
RUN_DIR="$PROJECT_DIR/run"
SUPERVISOR_CONF="$PROJECT_DIR/conf/dev.ini"
PIDFILE="/tmp/supervisord-sst-dev.pid"

mkdir -p "$LOG_DIR" "$RUN_DIR"

if [ ! -f "$VENV/bin/activate" ]; then
  echo "ERROR: virtualenv not found at $VENV"
  echo "Create it with:  python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt"
  exit 1
fi

# shellcheck disable=SC1091
source "$VENV/bin/activate"

export DJANGO_SETTINGS_MODULE=s2trade.settings
export PYTHONPATH="$PROJECT_DIR:$PYTHONPATH"

cd "$PROJECT_DIR"

CMD="${1:-start}"

case "$CMD" in
  start)
    if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
      echo "supervisord already running (pid $(cat "$PIDFILE"))"
    else
      echo "Starting supervisord..."
      supervisord -c "$SUPERVISOR_CONF"
    fi
    supervisorctl -c "$SUPERVISOR_CONF" status
    ;;

  stop)
    echo "Stopping supervisord..."
    supervisorctl -c "$SUPERVISOR_CONF" shutdown
    ;;

  restart)
    supervisorctl -c "$SUPERVISOR_CONF" restart all
    supervisorctl -c "$SUPERVISOR_CONF" status
    ;;

  status)
    supervisorctl -c "$SUPERVISOR_CONF" status
    ;;

  tail)
    PROG="${2:-s2trade_dev}"
    echo "Tailing logs for [$PROG]  (Ctrl-C to exit)"
    tail -F "$LOG_DIR/${PROG}-stdout.log" "$LOG_DIR/${PROG}-stderr.log"
    ;;

  symbols)
    bash "$PROJECT_DIR/run_fetch_symbol_token.sh"
    ;;

  migrate)
    python manage.py migrate
    ;;

  seed)
    python "$PROJECT_DIR/seed.py"
    ;;

  init)
    # First-time install: migrate -> seed -> collectstatic -> fetch symbol masters.
    python manage.py migrate
    python "$PROJECT_DIR/seed.py"
    python manage.py collectstatic --noinput
    bash "$PROJECT_DIR/run_fetch_symbol_token.sh"
    ;;

  shell)
    python manage.py shell
    ;;

  *)
    echo "usage: $0 {start|stop|restart|status|tail [program]|init|migrate|seed|symbols|shell}"
    exit 1
    ;;
esac
