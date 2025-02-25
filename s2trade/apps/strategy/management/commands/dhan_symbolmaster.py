import os
import requests
import pandas as pd
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    help = "Downloads the CSV file and saves it into a DataFrame, then stores it in the symbolmaster folder"

    def handle(self, *args, **kwargs):
        url = "https://images.dhan.co/api-data/api-scrip-master.csv"
        save_folder = "symbolmaster"  # Changed folder name to symbolmaster
        save_filename = "dhan_for_sym_master.csv"

        # Ensure the folder exists, create it if not
        if not os.path.exists(save_folder):
            os.makedirs(save_folder)

        # Full file path to save the CSV
        save_path = os.path.join(save_folder, save_filename)

        # Send a GET request to the URL
        response = requests.get(url)

        # Check if the request was successful
        if response.status_code == 200:
            # Save the CSV content to the file inside the folder
            with open(save_path, 'wb') as file:
                file.write(response.content)
            
            # Load the CSV into a Pandas DataFrame
            df = pd.read_csv(save_path)

            # Print success message and first few rows of the DataFrame
            self.stdout.write(self.style.SUCCESS(f"CSV file downloaded and saved in {save_path}"))
            self.stdout.write(self.style.SUCCESS(f"First 5 rows of the DataFrame:\n{df.head()}"))
        else:
            self.stdout.write(self.style.ERROR(f"Failed to download the file. Status code: {response.status_code}"))
