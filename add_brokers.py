import os
import django

# Set up Django environment
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "s2trade.settings")  # Update with your settings module
django.setup()

from s2trade.apps.broker.models import Brokers
from django.contrib.auth import get_user_model
User = get_user_model()

def add_default_brokers():
    default_brokers = [Brokers.BrokerNames.FYERS, Brokers.BrokerNames.ANGELONE, Brokers.BrokerNames.DHAN]
    
    # Fetch an existing user (update the ID as needed)
    created_by_user = User.objects.first()  # Gets the first user, update if needed

    if not created_by_user:
        print("No user found. Please create a user first.")
        return

    for broker in default_brokers:
        obj, created = Brokers.objects.get_or_create(broker_name=broker, defaults={"created_by": created_by_user,"updated_by": created_by_user})
        if created:
            print(f"Added: {broker}")
        else:
            print(f"Already exists: {broker}")

if __name__ == "__main__":
    add_default_brokers()
