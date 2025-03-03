from fyers_apiv3 import fyersModel
import pandas as pd


client_id = "Z2XQFBUZUT"

access_token = "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJhcGkuZnllcnMuaW4iLCJpYXQiOjE3NDA5ODM2NDYsImV4cCI6MTc0MTA0ODIwNiwibmJmIjoxNzQwOTgzNjQ2LCJhdWQiOlsieDowIiwieDoxIiwieDoyIiwiZDoxIiwiZDoyIiwieDoxIiwieDowIl0sInN1YiI6ImFjY2Vzc190b2tlbiIsImF0X2hhc2giOiJnQUFBQUFCbnhVMWVBVFBSTnJZa0o5VnRDQnJlMWlsUTNoQzJQRVBldTQ1aHJrVWQzXzBQNUxwdDZSUERmbmJnQmVFN1A2TWZuZWZoQVNKMDkxbGZUeWNHbVBoZ1FDY21IOWJxQ1RHZjFJLXd2VXRWS19ZcWtyVT0iLCJkaXNwbGF5X25hbWUiOiJESUdBTUJBUiBKQU1BREFSIFNISU5ERSIsIm9tcyI6IksxIiwiaHNtX2tleSI6IjEwNGQ2Y2IxZTc5MDA5OTM0ZTViY2Y0ZjZkZjBjMTU2MDU1NzUzZGNhZmFkNWQ1NGM5Mzc2NjA1IiwiaXNEZHBpRW5hYmxlZCI6bnVsbCwiaXNNdGZFbmFibGVkIjpudWxsLCJmeV9pZCI6IllEMTQ3NDkiLCJhcHBUeXBlIjoxMDAsInBvYV9mbGFnIjoiTiJ9.KvSMWCY3iVcX_VOGiENWZ5IEBZqIjuCQbXSStjNQmRg"

fyers = fyersModel.FyersModel(client_id=client_id, token=access_token,is_async=False, log_path="")

symbol = "NSE:NIFTY50-INDEX"

data = {
    "symbol":symbol,
    "strikecount":1,
    "timestamp": ""
}

response = fyers.optionchain(data=data)

# Function to read CSV data and match with option chain
def match_options_with_entry_from_csv(csv_file, options_chain, buffer_range):
    # Read the CSV file
    df = pd.read_csv(csv_file)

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
                print(ltp)
                print(row)
                matches.append({
                    'entry_value': entry_value,
                    'ltp': ltp,
                    'option': option
                })

    return matches


buffer_range = 5

# Define the path to your CSV file
csv_file = 'data.csv'  # Replace with the actual path to your CSV file

# Get the matches by calling the function
matched_options = match_options_with_entry_from_csv(csv_file, response['data']['optionsChain'], buffer_range)

# Print the matched options
if matched_options:
    for match in matched_options:
       
        print("Option Details:", match['option'])
else:
    print("No matches found.")
