import os
import django
import sys

# Set up Django environment
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "s2trade.settings")  # Update with your settings module
django.setup()

from s2trade.apps.broker.models import IndicesMaster
from django.contrib.auth import get_user_model

User = get_user_model()

def add_default_indices():

  # Fetch an existing user (update the ID as needed)
    created_by_user = User.objects.first()  # Gets the first user, update if needed

    if not created_by_user:
        print("No user found. Please create a user first.")
        return
    # Data to add
    data = [
        {"symbol": "NIFTY", "exchange": "NSE", "lot": 1, "lot_size": 75, "freeze_qty": 1800, "buffer_value": 5.0},
        {"symbol": "BANKNIFTY", "exchange": "NSE", "lot": 1, "lot_size": 30, "freeze_qty": 900, "buffer_value": 10.0},
        {"symbol": "SENSEX", "exchange": "BSE", "lot": 1, "lot_size": 20, "freeze_qty": 1000, "buffer_value": 10.0},
        {"symbol": "MIDCPNIFTY", "exchange": "NSE", "lot": 1, "lot_size": 120, "freeze_qty": 2760, "buffer_value": 0.0},
        {"symbol": "FINNIFTY", "exchange": "NSE", "lot": 1, "lot_size": 65, "freeze_qty": 1820, "buffer_value": 0.0}, 
        {"symbol": "NATURALGAS", "exchange": "MCX", "lot": 1, "lot_size": 1250, "freeze_qty": 90000, "buffer_value": 0.2},
        {"symbol": "CRUDEOIL", "exchange": "MCX", "lot": 1, "lot_size": 100, "freeze_qty": 10000, "buffer_value": 0.0},
        {"symbol": "BANKEX", "exchange": "NSE", "lot": 1, "lot_size": 30, "freeze_qty": 900, "buffer_value": 0.0},

    ]

    for item in data:
        obj, created = IndicesMaster.objects.get_or_create(
            symbol=item["symbol"],
            defaults={
                "exchange": item["exchange"],
                "lot": item["lot"],
                "lot_size": item["lot_size"],
                "freeze_qty": item["freeze_qty"],
                "buffer_value": item["buffer_value"],
                "created_by": created_by_user,
                "updated_by": created_by_user,
            },
        )
        if created:
            print(f"Added: {item['symbol']}")
        else:
            print(f"Already exists: {item['symbol']}")

if __name__ == "__main__":
        add_default_indices()
