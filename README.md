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


# Windows run celery

```

For windows need to give permission
icacls "D:\python\2025\s2trade\tabtrade-env" /grant Everyone:F /T
tabtrade-env = your environment name

celery -A s2trade worker --pool=solo --loglevel=info

```

# Ubuntu 22.04 celery

```

celery -A s2trade worker --loglevel=info

```



# 1. Start Redis on the Default Port (6379)

    Normally, Redis runs by default on port 6379. You can start Redis with the following command:

# 2. Start a Second Redis Instance on Port 6380 (Manually)
    redis-server --port 6380

# 3. Login to the Second Redis Instance Using redis-cli
    After starting the second Redis server, you can connect to it using redis-cli by specifying the port 6380.

    redis-cli -p 6380

# 4. Verify Redis Instances Are Running
    redis-cli ping
    redis-cli -p 6380 ping

# 5. Stopping Redis Instances
    redis-cli -p 6380 shutdown
    
    ps aux | grep redis-server
    kill <pid>



# DhanHQ API

```

https://api.dhan.co/v2/#/
https://dhanhq.co/docs/v2/

```