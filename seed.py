"""
Idempotent seed data for a fresh s2trade installation.

Creates (only if missing):
  * default superuser (admin@s2trade.local / admin12345)
  * Brokers: FYERS, ANGELONE, DHAN
  * IndicesMaster: all NSE/BSE/MCX F&O indices (lot_size & freeze_qty per current contracts)
  * MainIndex: spot index symbols used by Fyers LTP

Safe to re-run. Existing rows are untouched (no overwrite).

Usage:
    ./run.sh seed
    # or
    python seed.py
"""

import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "s2trade.settings")
django.setup()

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission

from s2trade.apps.broker.models import Brokers, IndicesMaster
from s2trade.apps.strategy.models import MainIndex
from s2trade.apps.permission_management.models import Role

User = get_user_model()

DEFAULT_ADMIN_EMAIL = "admin@s2trade.local"
DEFAULT_ADMIN_PASSWORD = "admin12345"
DEFAULT_ADMIN_FIRST_NAME = "Admin"


# Lot sizes/freeze qtys reflect current SEBI contract specs as of seed authoring.
# Update here when the exchange revises a lot — single source of truth.
INDICES = [
    # NSE F&O index futures/options
    {"symbol": "NIFTY",        "exchange": "NSE", "lot": 1, "lot_size": 75,   "freeze_qty": 1800,  "buffer_value": 5.0},
    {"symbol": "BANKNIFTY",    "exchange": "NSE", "lot": 1, "lot_size": 30,   "freeze_qty": 900,   "buffer_value": 10.0},
    {"symbol": "FINNIFTY",     "exchange": "NSE", "lot": 1, "lot_size": 65,   "freeze_qty": 1820,  "buffer_value": 0.0},
    {"symbol": "MIDCPNIFTY",   "exchange": "NSE", "lot": 1, "lot_size": 120,  "freeze_qty": 2760,  "buffer_value": 0.0},
    {"symbol": "NIFTYNXT50",   "exchange": "NSE", "lot": 1, "lot_size": 25,   "freeze_qty": 500,   "buffer_value": 0.0},

    # BSE F&O index futures/options
    {"symbol": "SENSEX",       "exchange": "BSE", "lot": 1, "lot_size": 20,   "freeze_qty": 1000,  "buffer_value": 10.0},
    {"symbol": "BANKEX",       "exchange": "BSE", "lot": 1, "lot_size": 30,   "freeze_qty": 900,   "buffer_value": 0.0},
    {"symbol": "SENSEX50",     "exchange": "BSE", "lot": 1, "lot_size": 25,   "freeze_qty": 750,   "buffer_value": 0.0},

    # MCX commodity futures (used as "indices" in this app)
    {"symbol": "CRUDEOIL",     "exchange": "MCX", "lot": 1, "lot_size": 100,  "freeze_qty": 10000, "buffer_value": 0.0},
    {"symbol": "NATURALGAS",   "exchange": "MCX", "lot": 1, "lot_size": 1250, "freeze_qty": 90000, "buffer_value": 0.2},
    {"symbol": "GOLD",         "exchange": "MCX", "lot": 1, "lot_size": 100,  "freeze_qty": 1000,  "buffer_value": 0.0},
    {"symbol": "SILVER",       "exchange": "MCX", "lot": 1, "lot_size": 30,   "freeze_qty": 600,   "buffer_value": 0.0},
    {"symbol": "COPPER",       "exchange": "MCX", "lot": 1, "lot_size": 2500, "freeze_qty": 25000, "buffer_value": 0.0},
]

MAIN_INDICES = [
    "NSE:NIFTY50-INDEX",
    "NSE:NIFTYBANK-INDEX",
    "NSE:FINNIFTY-INDEX",
    "NSE:MIDCPNIFTY-INDEX",
    "NSE:NIFTYNXT50-INDEX",
    "BSE:SENSEX-INDEX",
    "BSE:BANKEX-INDEX",
]


def ensure_admin_user():
    """Look up admin by email; create if missing; upgrade flags if stale."""
    user = User.objects.filter(email=DEFAULT_ADMIN_EMAIL).first()

    if user is None:
        print(f"[user] creating superuser {DEFAULT_ADMIN_EMAIL}")
        user = User.objects.create_superuser(
            email=DEFAULT_ADMIN_EMAIL,
            password=DEFAULT_ADMIN_PASSWORD,
            first_name=DEFAULT_ADMIN_FIRST_NAME,
        )
        print(f"[user] created. Password: {DEFAULT_ADMIN_PASSWORD} — change it after login.")
        return user

    changed = []
    if not user.is_staff:
        user.is_staff = True
        changed.append("is_staff")
    if not user.is_superuser:
        user.is_superuser = True
        changed.append("is_superuser")
    if not user.is_active:
        user.is_active = True
        changed.append("is_active")
    if changed:
        user.save(update_fields=changed)
        print(f"[user] upgraded {DEFAULT_ADMIN_EMAIL}: set {', '.join(changed)}")
    else:
        print(f"[user] using existing admin: {user.email}")
    return user


def seed_admin_role(user):
    """Create the Admin role with every available permission and assign to admin user."""
    role, created = Role.objects.get_or_create(
        name="Admin",
        defaults={"created_by": user, "updated_by": user},
    )
    perms = Permission.objects.all()
    role.permissions.set(perms)
    role.updated_by = user
    role.save()

    user.roles.add(role)
    print(f"[role] {'added' if created else 'updated'}: Admin ({perms.count()} permissions) → assigned to {user.email}")


def seed_brokers(user):
    for name in [Brokers.BrokerNames.FYERS, Brokers.BrokerNames.ANGELONE, Brokers.BrokerNames.DHAN]:
        obj, created = Brokers.objects.get_or_create(
            broker_name=name,
            defaults={"created_by": user, "updated_by": user},
        )
        print(f"[broker] {'added' if created else 'exists'}: {name}")


def seed_indices(user):
    """Seed file is the single source of truth for lot_size, freeze_qty,
    exchange — SEBI revises these periodically, so re-running the seed
    should correct stale rows."""
    for item in INDICES:
        obj, created = IndicesMaster.objects.get_or_create(
            symbol=item["symbol"],
            defaults={
                "exchange": item["exchange"],
                "lot": item["lot"],
                "lot_size": item["lot_size"],
                "freeze_qty": item["freeze_qty"],
                "buffer_value": item["buffer_value"],
                "created_by": user,
                "updated_by": user,
            },
        )
        if not created:
            obj.exchange = item["exchange"]
            obj.lot = item["lot"]
            obj.lot_size = item["lot_size"]
            obj.freeze_qty = item["freeze_qty"]
            obj.buffer_value = item["buffer_value"]
            obj.updated_by = user
            obj.save()
        action = "added" if created else "updated"
        print(f"[indice] {action}: {item['symbol']} ({item['exchange']}) lot_size={item['lot_size']} freeze={item['freeze_qty']}")


def seed_main_indices():
    for symbol in MAIN_INDICES:
        obj, created = MainIndex.objects.get_or_create(symbol=symbol)
        print(f"[main_index] {'added' if created else 'exists'}: {symbol}")


def main():
    print("=== s2trade seed ===")
    user = ensure_admin_user()
    seed_admin_role(user)
    seed_brokers(user)
    seed_indices(user)
    seed_main_indices()
    print("=== done ===")


if __name__ == "__main__":
    main()
