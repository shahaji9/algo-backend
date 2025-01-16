# create apps

```

python3 manage.py startapp accounts s2trade/apps/accounts
python3 manage.py startapp strategy s2trade/apps/strategy
python3 manage.py startapp broker s2trade/apps/broker
python3 manage.py startapp configurations s2trade/apps/configurations
python manage.py startapp logs s2trade/apps/logs
python3 manage.py startapp configurations s2trade/apps/configurations

```

# run as service

```
supervisord -c conf/dev.ini

supervisorctl -c conf/dev.ini

```

# run celery

```
celery -A s2trade worker --loglevel=info

```