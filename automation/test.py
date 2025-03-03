from fyers_apiv3 import fyersModel
import pandas as pd


# Function to read CSV data and match with option chain
def match_options_with_entry_from_csv(csv_file, options_chain, buffer_range):
    df = pd.read_csv(csv_file)  # Read the CSV file
    matches = []

    # Loop through the DataFrame (which contains the entry values)
    for index, row in df.iterrows():
        entry_value = row['entry']

        # Check options in the options chain
        for option in options_chain:
            ltp = option['ltp']

            # Check if LTP is greater than 5 and is within ±5 of the entry value
            if ltp > 5 and (entry_value - buffer_range <= ltp <= entry_value + buffer_range):
                # Option matches, append it to the matches list
                print(f"Matching LTP: {ltp}")
                print(f"CSV Row: {row}")
                matches.append({
                    'entry_value': entry_value,
                    'ltp': ltp,
                    'option': option
                })

    return matches

# Function to fetch option chain data for multiple symbols
def fetch_option_chain_for_multiple_symbols(symbols, buffer_range, csv_file):

    client_id = "Z2XQFBUZUT" 
    access_token = "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJhcGkuZnllcnMuaW4iLCJpYXQiOjE3NDA5ODM2NDYsImV4cCI6MTc0MTA0ODIwNiwibmJmIjoxNzQwOTgzNjQ2LCJhdWQiOlsieDowIiwieDoxIiwieDoyIiwiZDoxIiwiZDoyIiwieDoxIiwieDowIl0sInN1YiI6ImFjY2Vzc190b2tlbiIsImF0X2hhc2giOiJnQUFBQUFCbnhVMWVBVFBSTnJZa0o5VnRDQnJlMWlsUTNoQzJQRVBldTQ1aHJrVWQzXzBQNUxwdDZSUERmbmJnQmVFN1A2TWZuZWZoQVNKMDkxbGZUeWNHbVBoZ1FDY21IOWJxQ1RHZjFJLXd2VXRWS19ZcWtyVT0iLCJkaXNwbGF5X25hbWUiOiJESUdBTUJBUiBKQU1BREFSIFNISU5ERSIsIm9tcyI6IksxIiwiaHNtX2tleSI6IjEwNGQ2Y2IxZTc5MDA5OTM0ZTViY2Y0ZjZkZjBjMTU2MDU1NzUzZGNhZmFkNWQ1NGM5Mzc2NjA1IiwiaXNEZHBpRW5hYmxlZCI6bnVsbCwiaXNNdGZFbmFibGVkIjpudWxsLCJmeV9pZCI6IllEMTQ3NDkiLCJhcHBUeXBlIjoxMDAsInBvYV9mbGFnIjoiTiJ9.KvSMWCY3iVcX_VOGiENWZ5IEBZqIjuCQbXSStjNQmRg"


    # Initialize the fyers model with client_id and access_token
    fyers = fyersModel.FyersModel(client_id=client_id, token=access_token, is_async=False, log_path="")

    all_matches = []

    # Loop through each symbol in the symbols list
    for symbol in symbols:
        # Prepare data for the current symbol
        data = {
            "symbol": symbol,
            "strikecount": 1,
            "timestamp": ""  # You can add a timestamp here if needed
        }

        # Fetch options chain data for the current symbol
        response = fyers.optionchain(data=data)

        # If the response contains optionsChain data, proceed
        if 'data' in response and 'optionsChain' in response['data']:
            options_chain = response['data']['optionsChain']
            # Match the options with the CSV data
            matched_options = match_options_with_entry_from_csv(csv_file, options_chain, buffer_range)
            all_matches.extend(matched_options)  # Add matches to the all_matches list

        else:
            print(f"Failed to fetch options chain for symbol: {symbol}")

    # Print all matches for all symbols
    if all_matches:
        for match in all_matches:
            print(f"Entry Value: {match['entry_value']}, LTP: {match['ltp']}")
            print("Option Details:", match['option'])
            print("-----")
    else:
        print("No matches found for any symbol.")

# List of symbols to check
symbols = [
    "NSE:NIFTY50-INDEX",
    "NSE:BANKNIFTY-INDEX",
    "NSE:RELIANCE",
    "NSE:TCS"
]

# Buffer range for LTP matching
buffer_range = 5

# Path to your CSV file
csv_file = 'data.csv'  # Replace with the actual path to your CSV file

# Call the function to process multiple symbols
fetch_option_chain_for_multiple_symbols(symbols, buffer_range, csv_file)
