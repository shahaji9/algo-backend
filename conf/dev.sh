#!/bin/bash

NAME="s2trade"

# Resolve project root from this script's location (conf/ -> ..)
DJANGODIR="$(cd "$(dirname "$0")/.." && pwd)"
SOCKFILE="$DJANGODIR/run/gunicorn.sock"

NUM_WORKERS=3
TIMEOUT=300
DJANGO_WSGI_MODULE=s2trade.wsgi

echo "Starting $NAME as $(whoami) from $DJANGODIR"

cd "$DJANGODIR"

# Activate virtualenv if present
if [ -f "$DJANGODIR/venv/bin/activate" ]; then
  # shellcheck disable=SC1091
  source "$DJANGODIR/venv/bin/activate"
fi

export DJANGO_SETTINGS_MODULE=s2trade.settings
export PYTHONPATH="$DJANGODIR:$PYTHONPATH"

RUNDIR=$(dirname "$SOCKFILE")
test -d "$RUNDIR" || mkdir -p "$RUNDIR"

exec gunicorn ${DJANGO_WSGI_MODULE}:application \
  --name "$NAME" \
  --workers $NUM_WORKERS \
  --timeout $TIMEOUT \
  --bind=0.0.0.0:5001 \
  --log-level=debug \
  --log-file="$DJANGODIR/logs/gunicorn.log"
