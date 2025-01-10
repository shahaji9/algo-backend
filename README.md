# create apps

```

python3 manage.py startapp accounts s2trade/apps/accounts
python3 manage.py startapp strategy s2trade/apps/strategy

```

# run as service

```
supervisord -c conf/dev.ini

supervisorctl -c conf/dev.ini

```