import os
import requests
import pandas as pd
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    help = "Downloads the JSON files from NSE, BSE, and MCX, converts them into DataFrames, and saves them as a CSV file in the symbolmaster folder"

    def handle(self, *args, **kwargs):
        # URLs for the JSON data
        urls = {
            "NSE": "https://public.fyers.in/sym_details/NSE_FO_sym_master.json",
            "BSE": "https://public.fyers.in/sym_details/BSE_FO_sym_master.json",
            "MCX": "https://public.fyers.in/sym_details/MCX_COM_sym_master.json",
        }

        save_folder = "symbolmaster"  # Folder name
        save_csv_filename = "fyers_for_sym_master.csv"  # CSV filename

        # Ensure the folder exists, create it if not
        if not os.path.exists(save_folder):
            os.makedirs(save_folder)

        # Full file path to save the CSV
        csv_save_path = os.path.join(save_folder, save_csv_filename)

        # Initialize an empty list to collect DataFrames
        df_list = []

        # Iterate over each source URL (NSE, BSE, MCX)
        for source, url in urls.items():
            # Send a GET request to the URL
            response = requests.get(url)

            # Check if the request was successful
            if response.status_code == 200:
                # Load the JSON data into a Pandas DataFrame
                data = response.json()  # Parse the JSON into a Python dict/list
                df = pd.DataFrame.from_dict(data, orient='index')  # Convert the JSON to DataFrame

                # Add a new column for the source (NSE, BSE, MCX)
                df['Source'] = source

                # Append the DataFrame to the list
                df_list.append(df)

                self.stdout.write(self.style.SUCCESS(f"Successfully downloaded and processed data from {source}."))
            else:
                self.stdout.write(self.style.ERROR(f"Failed to download the file from {source}. Status code: {response.status_code}"))

        # Combine all DataFrames into a single DataFrame
        combined_df = pd.concat(df_list, ignore_index=True)

        # Save the combined DataFrame as a CSV file
        combined_df.to_csv(csv_save_path, index=False)  # Save as CSV without the DataFrame index

        # Print success message and the path to the saved CSV
        self.stdout.write(self.style.SUCCESS(f"CSV file created and saved in {csv_save_path}"))
        self.stdout.write(self.style.SUCCESS(f"First 5 rows of the DataFrame:\n{combined_df.head()}"))
