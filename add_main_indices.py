import os
import django

# Set up Django environment
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "s2trade.settings")  # Update with your settings module
django.setup()

from s2trade.apps.strategy.models import MainIndex
from django.contrib.auth import get_user_model

User = get_user_model()

def add_default_main_indices():
    default_main_indices = ['BSE:SENSEX-INDEX','NSE:FINNIFTY-INDEX','NSE:MIDCPNIFTY-INDEX','NSE:NIFTY50-INDEX','NSE:NIFTYBANK-INDEX',]

    for symbol in default_main_indices:
        obj, created = MainIndex.objects.get_or_create(symbol=symbol)
        if created:
            print(f"Added: {symbol}")
        else:
            print(f"Already exists: {symbol}")

if __name__ == "__main__":
    add_default_main_indices()
