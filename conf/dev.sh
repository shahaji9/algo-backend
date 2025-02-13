#!/bin/bash

NAME="s2trade"   # Name of the application
DJANGODIR=/home/giridhar/2025/s2trade  # Django project directory

SOCKFILE=/home/giridhar/2025/s2trade/run/gunicorn.sock  # we will communicte using this unix socket


NUM_WORKERS=3                                     # how many worker processes should Gunicorn spawn
TIMEOUT=300
#DJANGO_SETTINGS_MODULE=crm.settings.local             # which settings file should Django use
DJANGO_WSGI_MODULE=s2trade.wsgi  # WSGI module name
echo "Starting $NAME as `whoami`"

# Activate the virtual environment
cd $DJANGODIR

source /home/giridhar/2025/s2trade/tabtrade-env/bin/activate #project virtualenv


export DJANGO_SETTINGS_MODULE=s2trade.settings
export PYTHONPATH=$DJANGODIR:$PYTHONPATH
# Create the run directory if it doesn't exist
RUNDIR=$(dirname $SOCKFILE)

test -d $RUNDIR || mkdir -p $RUNDIR 

# Start your Django Unicorn
# Programs meant to be run under supervisor should not daemonize themselves (do not use --daemon)
exec gunicorn ${DJANGO_WSGI_MODULE}:application \
  --name $NAME \
  --workers $NUM_WORKERS \
  --bind=0.0.0.0:5001\
  --log-level=debug \
  --log-file=gunicorn.log


