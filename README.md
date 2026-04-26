# s2trade

Algo trading backend for **Fyers**, **Angel One**, and **Dhan**. Django + Celery + Redis, supervised by `supervisord`. Live LTPs are pushed into Redis by per-broker WebSocket workers; strategy logic reads from Redis and routes orders through the matching broker SDK.

---

## 1. Prerequisites

| Tool | Version | Notes |
|---|---|---|
| Python | 3.12 | the venv in this repo is Python 3.12 |
| Redis | 6+ | **two instances** required (ports 6379 and 6380) |
| supervisord | 4+ | `pip install supervisor` or apt |
| OS | Linux (tested on Ubuntu 22.04 / 24.04) | Windows works for Celery via `--pool=solo` |

Install system packages (Ubuntu):

```bash
sudo apt update
sudo apt install -y python3.12 python3.12-venv redis-server supervisor build-essential
```

---

## 2. Clone & set up the virtualenv

```bash
git clone <your-repo-url> s2trade
cd s2trade

python3.12 -m venv venv
source venv/bin/activate

pip install --upgrade pip
pip install 'setuptools<81'        # required: fyers_apiv3 imports pkg_resources
pip install -r requirements.txt
```

> **Why `setuptools<81`** — `fyers_apiv3` still imports `pkg_resources`, which was dropped from setuptools 81+. Pinning is the simplest fix until Fyers updates their SDK.

---

## 3. Start Redis (two instances)

The app uses two separate Redis servers — one for general state (6379) and one for index symbol routing (6380).

```bash
# instance 1 — usually already running as a service
redis-cli ping                         # → PONG

# instance 2 — start manually (or add to systemd / supervisor)
redis-server --port 6380 --daemonize yes \
  --pidfile /tmp/redis-6380.pid \
  --logfile /tmp/redis-6380.log

redis-cli -p 6380 ping                 # → PONG
```

To stop the second instance:
```bash
redis-cli -p 6380 shutdown
```

---

## 4. First-time initialization

One command runs migrations, seeds reference data, and fetches symbol masters:

```bash
./run.sh init
```

That executes, in order:

1. `python manage.py migrate` — creates Django tables
2. `python seed.py` — seeds:
   - default superuser `admin@s2trade.local` / `admin12345` (only if no user exists — **change after first login**)
   - Brokers: `FYERS`, `ANGELONE`, `DHAN`
   - IndicesMaster: NIFTY, BANKNIFTY, FINNIFTY, MIDCPNIFTY, NIFTYNXT50, SENSEX, BANKEX, SENSEX50, CRUDEOIL, NATURALGAS, GOLD, SILVER, COPPER
   - MainIndex: spot index symbols used by the Fyers LTP feed
3. `bash run_fetch_symbol_token.sh` — pulls Fyers / Angel One / Dhan symbol masters

Re-running `./run.sh init` (or `./run.sh seed`) is safe — it updates `IndicesMaster` rows in place so the seed file remains the single source of truth for `lot_size` / `freeze_qty` / `exchange`.

---

## 5. Configure broker accounts

Each user needs a `UserDematAccount` row with `is_active=True`, valid `broker_credentials`, and a current `access_token`. Two ways:

### a. Django admin
```bash
./run.sh start                                       # starts gunicorn
# open http://localhost:5001/admin
# log in as admin@s2trade.local
# create UserDematAccount → fill broker_credentials JSON
```

### b. API
Use the `BrokerLoginAPIView` flow at `s2trade/apps/broker/views.py`:

| Broker | Credentials required |
|---|---|
| **Fyers** | `fy_id`, `app_id_type`, `totp_key`, `pin`, `secret_id`, `redirect_uri`, `app_type` |
| **Angel One** | `api_key`, `password`, `totp_key` |
| **Dhan** | direct token entry (no OAuth) — paste `access_token` into the account |

After a successful login the view stores `access_token`, `token_added_date`, and `token_expiry_date` on the row.

---

## 6. Daily run

```bash
./run.sh symbols          # refresh broker symbol masters (run before market open)
./run.sh start            # boot all daemons via supervisord
./run.sh status           # see which programs are RUNNING
```

The supervisor config (`conf/dev.ini`) brings up:

| Program | Command | Purpose |
|---|---|---|
| `s2trade_dev` | `conf/dev.sh` (gunicorn) | Django HTTP API on `:5001` |
| `s2trade_celerydev` | `celery worker` | async tasks (broker logs, etc.) |
| `read_symbol_buy_sell` | `new_read_symbol_buy_sell.py` | strategy → order router |
| `premium` | `premium.py` | premium calc |
| `push_ltp_fe` | `push_ltp_fe.py` | LTP push to frontend |
| `angelone_get_ltp` | `angelone_get_ltp.py` | Angel One WebSocket → Redis |
| `fyers_get_ltp` | `fyers_get_ltp.py` | Fyers WebSocket → Redis |

> **Note:** there is no Dhan LTP feed yet — `dhan_get_ltp.py` does not exist. Add a `[program:dhan_get_ltp]` block in `dev.ini` once it is implemented.

---

## 7. `run.sh` reference

```
./run.sh init               # migrate + seed + fetch symbol masters (first install)
./run.sh start              # supervisord up — starts everything
./run.sh stop               # shut down supervisord
./run.sh restart            # restart all programs
./run.sh status             # supervisorctl status
./run.sh tail <program>     # tail stdout+stderr of one program
./run.sh symbols            # re-fetch symbol masters
./run.sh seed               # idempotent seed (re-run safe)
./run.sh migrate            # django migrate
./run.sh shell              # django shell
```

Logs live in `logs/`. Each program writes `<name>-stdout.log` and `<name>-stderr.log`.

---

## 8. Project layout

```
s2trade/
├── run.sh                          # lifecycle wrapper
├── seed.py                         # idempotent seed (brokers, indices, main indices)
├── manage.py
├── requirements.txt
├── conf/
│   ├── dev.ini                     # supervisor config (everything)
│   ├── dev.sh                      # gunicorn launcher
│   └── fyers_get_ltp.ini           # included from dev.ini
├── logs/                           # supervisor program logs
├── run/                            # gunicorn unix socket
├── s2trade/                        # django project
│   ├── settings.py
│   ├── redis_config.py             # Redis host/port (both instances)
│   └── apps/
│       ├── accounts/               # User model
│       ├── broker/                 # Brokers, UserDematAccount, IndicesMaster
│       ├── strategy/               # Strategy, MainIndex, BrokerOrderLogs
│       └── …
├── handler.py                      # BrokerOrderProcessor — routes orders by broker
├── new_read_symbol_buy_sell.py     # strategy entry point
├── fyers_buy_sell.py               # Fyers order manager
├── angelone_buy_sell.py            # Angel One order manager
├── dhan_buy_sell.py                # Dhan order manager
├── fyers_get_ltp.py                # Fyers LTP WebSocket
├── angelone_get_ltp.py             # Angel One LTP WebSocket
├── fyers_open_positions.py         # Fyers positions WebSocket server
└── login_token.py                  # daily Fyers token refresh
```

---

## 9. Broker support matrix

| Capability | Fyers | Angel One | Dhan |
|---|---|---|---|
| Login flow (API) | ✅ full OAuth | ✅ SmartConnect | ⚠️ direct token paste |
| Order placement | ✅ | ✅ | ✅ |
| LTP WebSocket | ✅ `fyers_get_ltp.py` | ✅ `angelone_get_ltp.py` | ❌ missing |
| Positions WebSocket | ✅ `fyers_open_positions.py` | inline (API only) | inline (API only) |
| Daily token refresh | ✅ `login_token.py` | manual | n/a |

---

## 10. Common operations

### Refresh Fyers tokens daily
`login_token.py` reads stored credentials and refreshes Fyers `access_token`. Wire it into cron at ~07:30 IST or run it manually each morning:
```bash
source venv/bin/activate && python login_token.py
```

### Re-fetch symbol masters
Run after every weekend / before each trading session:
```bash
./run.sh symbols
```

### Tail a single daemon's log
```bash
./run.sh tail fyers_get_ltp
./run.sh tail angelone_get_ltp
./run.sh tail read_symbol_buy_sell
```

### Inspect Redis state
```bash
redis-cli KEYS 'demat_users_*'              # configured accounts
redis-cli KEYS 'dhan_indice_*'              # indices master cache
redis-cli -p 6380 KEYS 'INDEX_SYMBOL_*'     # main index symbols
```

---

## 11. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: pkg_resources` | setuptools 81+ dropped it | `pip install 'setuptools<81'` |
| `no such table: broker_userdemataccount` | migrations not run | `./run.sh migrate` |
| `❌ No active broker account found.` | no `UserDematAccount` with `is_active=True` | create one via admin / API |
| `ConnectionRefusedError [Errno 111] :6380` | second Redis not running | `redis-server --port 6380 --daemonize yes` |
| Fyers WebSocket disconnects mid-session | stale access token | run `login_token.py` |
| `supervisord already running` | stale pidfile | `./run.sh stop` then `./run.sh start` |

---

## 12. References

- DhanHQ API: https://dhanhq.co/docs/v2/
- Fyers API v3: https://myapi.fyers.in/docsv3
- Angel One SmartAPI: https://smartapi.angelbroking.com/docs


● The Gunicorn server binds to http://localhost:5001 (set in conf/dev.sh line 33). Admin and four API
namespaces are mounted in s2trade/urls.py.

Base URL

http://localhost:5001

Django admin

┌─────────┬───────────────────────────────────────────────────────┐
│   URL   │                         Notes                         │
├─────────┼───────────────────────────────────────────────────────┤
│ /admin/ │ login admin@s2trade.local / admin12345 (from seed.py) │
└─────────┴───────────────────────────────────────────────────────┘

---
/api/accounts/ — auth, users, profile

┌───────────┬──────────────────────────────────────────┬─────────────────────────────────┐
│  Method   │                   URL                    │              View               │
├───────────┼──────────────────────────────────────────┼─────────────────────────────────┤
│ POST      │ /api/accounts/registration/              │ Registration                    │
├───────────┼──────────────────────────────────────────┼─────────────────────────────────┤
│ POST      │ /api/accounts/token-access/              │ Login (JWT obtain)              │
├───────────┼──────────────────────────────────────────┼─────────────────────────────────┤
│ POST      │ /api/accounts/token-refresh/             │ Refresh JWT                     │
├───────────┼──────────────────────────────────────────┼─────────────────────────────────┤
│ POST      │ /api/accounts/token-verify/              │ Verify JWT                      │
├───────────┼──────────────────────────────────────────┼─────────────────────────────────┤
│ POST      │ /api/accounts/token-blacklist/           │ Logout / blacklist token        │
├───────────┼──────────────────────────────────────────┼─────────────────────────────────┤
│ GET / PUT │ /api/accounts/profile/                   │ Own profile                     │
├───────────┼──────────────────────────────────────────┼─────────────────────────────────┤
│ PUT       │ /api/accounts/update-profile/            │ Update own profile              │
├───────────┼──────────────────────────────────────────┼─────────────────────────────────┤
│ POST      │ /api/accounts/reset-password/            │ Reset (with OTP)                │
├───────────┼──────────────────────────────────────────┼─────────────────────────────────┤
│ POST      │ /api/accounts/forgot-user-password/      │ Forgot-password OTP             │
├───────────┼──────────────────────────────────────────┼─────────────────────────────────┤
│ POST      │ /api/accounts/change-password/           │ Change own password             │
├───────────┼──────────────────────────────────────────┼─────────────────────────────────┤
│ POST      │ /api/accounts/change-user-password/<id>/ │ Admin: change a user's password │
├───────────┼──────────────────────────────────────────┼─────────────────────────────────┤
│ POST      │ /api/accounts/generate-otp/              │ OTP for email verify            │
├───────────┼──────────────────────────────────────────┼─────────────────────────────────┤
│ GET       │ /api/accounts/get-all-users/             │ List users                      │
├───────────┼──────────────────────────────────────────┼─────────────────────────────────┤
│ POST      │ /api/accounts/create-user/               │ Create user                     │
├───────────┼──────────────────────────────────────────┼─────────────────────────────────┤
│ GET       │ /api/accounts/get-user/<pk>/             │ Detail                          │
├───────────┼──────────────────────────────────────────┼─────────────────────────────────┤
│ PUT       │ /api/accounts/update-user/<pk>/          │ Update                          │
├───────────┼──────────────────────────────────────────┼─────────────────────────────────┤
│ DELETE    │ /api/accounts/delete-user/<pk>/          │ Delete                          │
├───────────┼──────────────────────────────────────────┼─────────────────────────────────┤
│ GET       │ /api/accounts/get-count-dashboard/       │ Dashboard counts                │
└───────────┴──────────────────────────────────────────┴─────────────────────────────────┘

---
/api/broker/ — Fyers / Angel One / Dhan

Login & session

┌────────┬───────────────────────────────────────────┬─────────────────────────────────────────┐
│ Method │                    URL                    │                 Purpose                 │
├────────┼───────────────────────────────────────────┼─────────────────────────────────────────┤
│ POST   │ /api/broker/broker-login/                 │ Unified login (FYERS / ANGELONE / DHAN) │
├────────┼───────────────────────────────────────────┼─────────────────────────────────────────┤
│ POST   │ /api/broker/fyers-login/                  │ Fyers-specific login                    │
├────────┼───────────────────────────────────────────┼─────────────────────────────────────────┤
│ POST   │ /api/broker/angelone-login/               │ Angel One login                         │
├────────┼───────────────────────────────────────────┼─────────────────────────────────────────┤
│ POST   │ /api/broker/logout-broker/                │ Logout                                  │
├────────┼───────────────────────────────────────────┼─────────────────────────────────────────┤
│ POST   │ /api/broker/toggle-trading/<client_id>/   │ Enable/disable trading for an account   │
├────────┼───────────────────────────────────────────┼─────────────────────────────────────────┤
│ POST   │ /api/broker/toggle-is-master/<client_id>/ │ Mark/unmark as copy-trading master      │
└────────┴───────────────────────────────────────────┴─────────────────────────────────────────┘

Brokers (master data)

┌────────┬─────────────────────────────────┐
│ Method │               URL               │
├────────┼─────────────────────────────────┤
│ GET    │ /api/broker/view-brokers/       │
├────────┼─────────────────────────────────┤
│ POST   │ /api/broker/create-broker/      │
├────────┼─────────────────────────────────┤
│ GET    │ /api/broker/get-broker/<pk>/    │
├────────┼─────────────────────────────────┤
│ PUT    │ /api/broker/update-broker/<pk>/ │
├────────┼─────────────────────────────────┤
│ DELETE │ /api/broker/delete-broker/<pk>/ │
└────────┴─────────────────────────────────┘

Demat accounts

┌────────┬───────────────────────────────────────────┐
│ Method │                    URL                    │
├────────┼───────────────────────────────────────────┤
│ GET    │ /api/broker/view-demat-accounts/          │
├────────┼───────────────────────────────────────────┤
│ POST   │ /api/broker/create-demat-account/         │
├────────┼───────────────────────────────────────────┤
│ GET    │ /api/broker/get-demat-account/<pk>/       │
├────────┼───────────────────────────────────────────┤
│ PUT    │ /api/broker/update-demat-account/<pk>/    │
├────────┼───────────────────────────────────────────┤
│ DELETE │ /api/broker/delete-demat-account/<pk>/    │
├────────┼───────────────────────────────────────────┤
│ GET    │ /api/broker/view-user-demat-account-logs/ │
├────────┼───────────────────────────────────────────┤
│ GET    │ /api/broker/demat-profile/                │
└────────┴───────────────────────────────────────────┘

Indices master

┌────────┬────────────────────────────────────────┐
│ Method │                  URL                   │
├────────┼────────────────────────────────────────┤
│ GET    │ /api/broker/view-indice-masters/       │
├────────┼────────────────────────────────────────┤
│ POST   │ /api/broker/create-indice-master/      │
├────────┼────────────────────────────────────────┤
│ GET    │ /api/broker/get-indice-master/<pk>/    │
├────────┼────────────────────────────────────────┤
│ PUT    │ /api/broker/update-indice-master/<pk>/ │
├────────┼────────────────────────────────────────┤
│ DELETE │ /api/broker/delete-indice-master/<pk>/ │
└────────┴────────────────────────────────────────┘

Orders / positions

┌────────┬────────────────────────────────────────┬─────────────────────────────┐
│ Method │                  URL                   │           Purpose           │
├────────┼────────────────────────────────────────┼─────────────────────────────┤
│ GET    │ /api/broker/fyers-orders/              │ Fyers order book            │
├────────┼────────────────────────────────────────┼─────────────────────────────┤
│ POST   │ /api/broker/fyers-orders-exit/         │ Exit Fyers positions        │
├────────┼────────────────────────────────────────┼─────────────────────────────┤
│ GET    │ /api/broker/angelone-orders/           │ Angel order book            │
├────────┼────────────────────────────────────────┼─────────────────────────────┤
│ GET    │ /api/broker/dhan-orders/               │ Dhan order book             │
├────────┼────────────────────────────────────────┼─────────────────────────────┤
│ GET    │ /api/broker/broker-orders/             │ Single broker, by client    │
├────────┼────────────────────────────────────────┼─────────────────────────────┤
│ GET    │ /api/broker/broker-orders-all-user/    │ All accounts                │
├────────┼────────────────────────────────────────┼─────────────────────────────┤
│ GET    │ /api/broker/broker-positions-all-user/ │ Positions, all accounts     │
├────────┼────────────────────────────────────────┼─────────────────────────────┤
│ POST   │ /api/broker/broker-exit-position-user/ │ Exit a position             │
├────────┼────────────────────────────────────────┼─────────────────────────────┤
│ POST   │ /api/broker/dhan-cancel-pending-order/ │ Cancel a Dhan pending order │
├────────┼────────────────────────────────────────┼─────────────────────────────┤
│ POST   │ /api/broker/cancel-pending-order/      │ Cancel pending (any broker) │
├────────┼────────────────────────────────────────┼─────────────────────────────┤
│ GET    │ /api/broker/fetch-fund/                │ Fund balance                │
└────────┴────────────────────────────────────────┴─────────────────────────────┘

Copy trading

┌────────┬─────────────────────────────┐
│ Method │             URL             │
├────────┼─────────────────────────────┤
│ POST   │ /api/broker/follow-trader/  │
├────────┼─────────────────────────────┤
│ GET    │ /api/broker/view-followers/ │
└────────┴─────────────────────────────┘

---
/api/strategy/ — strategies, order logs

Strategy CRUD

┌────────┬─────────────────────────────────────┐
│ Method │                 URL                 │
├────────┼─────────────────────────────────────┤
│ GET    │ /api/strategy/view-strategy/        │
├────────┼─────────────────────────────────────┤
│ GET    │ /api/strategy/get-strategy/<pk>/    │
├────────┼─────────────────────────────────────┤
│ POST   │ /api/strategy/create-strategy/      │
├────────┼─────────────────────────────────────┤
│ PUT    │ /api/strategy/update-strategy/<pk>/ │
├────────┼─────────────────────────────────────┤
│ DELETE │ /api/strategy/delete-strategy/<pk>/ │
└────────┴─────────────────────────────────────┘

Order logs / analytics

┌────────┬──────────────────────────────────────────────────┐
│ Method │                       URL                        │
├────────┼──────────────────────────────────────────────────┤
│ GET    │ /api/strategy/view-orders-logs/                  │
├────────┼──────────────────────────────────────────────────┤
│ GET    │ /api/strategy/get-orders-logs/<symbol>/          │
├────────┼──────────────────────────────────────────────────┤
│ GET    │ /api/strategy/view-multi-orders-logs/            │
├────────┼──────────────────────────────────────────────────┤
│ GET    │ /api/strategy/get-multi-orders-logs/<symbol>/    │
├────────┼──────────────────────────────────────────────────┤
│ GET    │ /api/strategy/get-broker-orders-logs/            │
├────────┼──────────────────────────────────────────────────┤
│ GET    │ /api/strategy/get-client-orders-logs/            │
├────────┼──────────────────────────────────────────────────┤
│ GET    │ /api/strategy/view-copy-trading-orders-logs/     │
├────────┼──────────────────────────────────────────────────┤
│ GET    │ /api/strategy/get-copy-trading-orders-logs/<id>/ │
├────────┼──────────────────────────────────────────────────┤
│ GET    │ /api/strategy/view-pickle-strategy/<symbol>/     │
├────────┼──────────────────────────────────────────────────┤
│ GET    │ /api/strategy/view-profit/                       │
├────────┼──────────────────────────────────────────────────┤
│ GET    │ /api/strategy/get-option-chain/                  │
├────────┼──────────────────────────────────────────────────┤
│ GET    │ /api/strategy/view-main-indices/                 │
└────────┴──────────────────────────────────────────────────┘

---
/api/permission_management/ — RBAC, roles, groups

┌────────┬───────────────────────────────────────────────────────────────────────┐
│ Method │                                  URL                                  │
├────────┼───────────────────────────────────────────────────────────────────────┤
│ GET    │ /api/permission_management/view-all-permissions/                      │
├────────┼───────────────────────────────────────────────────────────────────────┤
│ GET    │ /api/permission_management/view-model-level-logged-user-permissions/  │
├────────┼───────────────────────────────────────────────────────────────────────┤
│ GET    │ /api/permission_management/view-object-level-logged-user-permissions/ │
├────────┼───────────────────────────────────────────────────────────────────────┤
│ POST   │ /api/permission_management/add-permissions/                           │
├────────┼───────────────────────────────────────────────────────────────────────┤
│ POST   │ /api/permission_management/remove-permissions/                        │
├────────┼───────────────────────────────────────────────────────────────────────┤
│ POST   │ /api/permission_management/add-object-permissions/                    │
├────────┼───────────────────────────────────────────────────────────────────────┤
│ POST   │ /api/permission_management/remove-object-permissions/                 │
├────────┼───────────────────────────────────────────────────────────────────────┤
│ GET    │ /api/permission_management/view-groups/                               │
├────────┼───────────────────────────────────────────────────────────────────────┤
│ POST   │ /api/permission_management/create-group/                              │
├────────┼───────────────────────────────────────────────────────────────────────┤
│ GET    │ /api/permission_management/get-group/<pk>/                            │
├────────┼───────────────────────────────────────────────────────────────────────┤
│ PUT    │ /api/permission_management/update-group/<pk>/                         │
├────────┼───────────────────────────────────────────────────────────────────────┤
│ GET    │ /api/permission_management/view-group-level-logged-user-permissions/  │
├────────┼───────────────────────────────────────────────────────────────────────┤
│ POST   │ /api/permission_management/add-group-permissions/                     │
├────────┼───────────────────────────────────────────────────────────────────────┤
│ POST   │ /api/permission_management/remove-group-permissions/                  │
├────────┼───────────────────────────────────────────────────────────────────────┤
│ POST   │ /api/permission_management/add-group-object-permissions/              │
├────────┼───────────────────────────────────────────────────────────────────────┤
│ POST   │ /api/permission_management/remove-group-object-permissions/           │
├────────┼───────────────────────────────────────────────────────────────────────┤
│ GET    │ /api/permission_management/view-roles/                                │
├────────┼───────────────────────────────────────────────────────────────────────┤
│ GET    │ /api/permission_management/get-role/<pk>/                             │
├────────┼───────────────────────────────────────────────────────────────────────┤
│ POST   │ /api/permission_management/create-role/                               │
├────────┼───────────────────────────────────────────────────────────────────────┤
│ PUT    │ /api/permission_management/update-role/<pk>/                          │
├────────┼───────────────────────────────────────────────────────────────────────┤
│ DELETE │ /api/permission_management/delete-role/<pk>/                          │
└────────┴───────────────────────────────────────────────────────────────────────┘

---
Auth flow (typical)

# 1. Login
curl -X POST http://localhost:5001/api/accounts/token-access/ \
  -H 'Content-Type: application/json' \
  -d '{"email":"admin@s2trade.local","password":"admin12345"}'
# → { "access": "...", "refresh": "..." }

# 2. Use the access token
curl http://localhost:5001/api/broker/view-demat-accounts/ \
  -H 'Authorization: Bearer <access>'
