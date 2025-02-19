import os
import requests
import pandas as pd
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    help = "Downloads the JSON file, converts it into a DataFrame, and saves it as a CSV file in the symbolmaster folder"

    def handle(self, *args, **kwargs):
        # URL for the JSON data
        url = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"
        save_folder = "symbolmaster"  # Folder name
        save_csv_filename = "angelone_for_sym_master.csv"

        # Ensure the folder exists, create it if not
        if not os.path.exists(save_folder):
            os.makedirs(save_folder)

        # Full file path to save the CSV
        csv_save_path = os.path.join(save_folder, save_csv_filename)

        # Send a GET request to the URL
        response = requests.get(url)

        # Check if the request was successful
        if response.status_code == 200:
            # Load the JSON data into a Pandas DataFrame
            data = response.json()  # Parse the JSON
            df = pd.DataFrame(data)

            # Save the DataFrame as a CSV file
            df.to_csv(csv_save_path, index=False)

            # Print success message and the path to the saved CSV
            self.stdout.write(self.style.SUCCESS(f"CSV file created and saved in {csv_save_path}"))
            self.stdout.write(self.style.SUCCESS(f"First 5 rows of the DataFrame:\n{df.head()}"))
        else:
            self.stdout.write(self.style.ERROR(f"Failed to download the file. Status code: {response.status_code}"))
