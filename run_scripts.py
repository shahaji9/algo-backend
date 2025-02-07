import os
import django

# Set up Django environment
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "s2trade.settings")  # Update with your settings module
django.setup()

from django.contrib.auth.models import User  # Ensure you have the User model
from add_indices import add_default_indices
from add_brokers import add_default_brokers
from add_main_indices import add_default_main_indices
def get_default_user():
    """Retrieve the first user in the database."""

def run_scripts():
    try:
        # Run add_indices script
        print("Running add_indices.py...")
        add_default_indices()

        # Run add_brokers script
        print("Running add_brokers.py...")
        add_default_brokers()

        print("Running add_main_indices.py...")
        add_default_main_indices()
        
        
        print("Scripts executed successfully.")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    run_scripts()
