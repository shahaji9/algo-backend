import os
import json
import django
import asyncio
from fyers_apiv3 import fyersModel
from asgiref.sync import sync_to_async
import websockets
import time

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')
django.setup()

from s2trade.apps.broker.models import UserDematAccount
from s2trade.settings import redis_client

class LTPClient:
    def __init__(self, credential, symbols):
        self.access_token = credential.access_token
        self.client_id = credential.client_id
        self.symbols = symbols 

    async def send_to_websocket(self, data):
        try:
            # Connect to WebSocket server (Update with actual server IP or localhost)
            async with websockets.connect("ws://0.0.0.0:6789") as websocket:
                await websocket.send(json.dumps(data))  # Send the data as JSON string
                print("Data sent to WebSocket.")
                
                # Receive response from the server
                response = await websocket.recv()
                print("Received data from server:", response)
                
                # You can process the response here as needed
                response_data = json.loads(response)
                if response_data.get("status") == "success":
                    print("Server processed data successfully:", response_data)
                else:
                    print("Error in processing data:", response_data)

        except Exception as e:
            print(f"Error sending data to WebSocket: {e}")

    async def get_instrument(self, instrument_codes):
        """Fetch LTP for the given instrument codes."""
        data = {"symbols": instrument_codes}

        fyers = fyersModel.FyersModel(client_id=self.client_id, token=self.access_token, is_async=False, log_path="")

        # Fetch quotes for the symbols
        response = fyers.quotes(data=data)

        if response.get('s') == 'ok':
            total_open_ltp = 0
            total_open_price = 0
            result_data = []

            # Loop through each instrument's LTP and Open Price
            for instrument in response.get('d', []):
                symbol = instrument.get('n')
                quote = instrument.get('v', {})

                ltp = quote.get('lp')
                open_price = quote.get('open_price')

                # Collect data to send
                result_data.append({
                    "symbol": symbol,
                    "ltp": ltp,
                    "open_price": open_price
                })

                total_open_ltp += ltp
                total_open_price += open_price

            # Append the summary (difference between total LTP and open price)
            difference = total_open_ltp - total_open_price
            result_data.append({
                'total_open_ltp': total_open_ltp,
                'total_open_price': total_open_price,
                'difference': difference,
                'color': 'green' if difference > 0 else 'red'
            })

            # Send the result data to the WebSocket server
            await self.send_to_websocket(result_data)
            
            print("LTP Data:", result_data)
            print("*"*100)
            await self.broadcast_to_clients(result_data)
        else:
            print(f"Error fetching quotes: {response}")

    async def fetch_ltp_for_symbol(self, symbol):
        """
        Fetch and process LTP (Last Traded Price) data for a single symbol.
        """
        data = {"symbol": symbol, "strikecount": 1, "timestamp": ""}
        fyers = fyersModel.FyersModel(client_id=self.client_id, token=self.access_token, is_async=False, log_path="")

        # Fetch option chain data
        response = fyers.optionchain(data=data)

        if response.get('code') == 200 and 'data' in response:
            option_chain = response['data']['optionsChain']
            ltp = option_chain[0]['ltp']

            # Find closest strike
            closest_strike = self.get_closest_strike(ltp, option_chain)

            if closest_strike:
                # Generate the instrument codes for the closest strike
                instrument_codes = [option['symbol'] for option in option_chain if option['strike_price'] == closest_strike]
                instrument_codes_str = ",".join(instrument_codes)

                await self.get_instrument(instrument_codes_str)

            else:
                print(f"No suitable strike found within the specified delta for symbol: {symbol}")

        else:
            print(f"Failed to fetch option chain data for symbol: {symbol}")

    def get_closest_strike(self, ltp, options_chain, delta=50):
        """Find the closest strike price within a given delta."""
        closest_strike = None
        min_diff = float('inf')

        for option in options_chain:
            strike_price = option["strike_price"]
            diff = abs(strike_price - ltp)

            if diff <= delta and diff < min_diff:
                min_diff = diff
                closest_strike = strike_price

        return closest_strike


# Async function to get credentials
@sync_to_async
def get_credential():
    return UserDematAccount.objects.filter(is_active=True).first()

# Main function to run continuously and fetch data
async def main():
    credential = await get_credential()

    keys = redis_client.keys('INDEX_SYMBOL_*')
    symbols = [key.decode('utf-8').replace('INDEX_SYMBOL_', '') for key in keys]

    # Initialize the LTP client with the symbols list
    client = LTPClient(credential, symbols)

    # Start fetching LTP data in a loop for each symbol
    while True:
        for symbol in symbols:
            await client.fetch_ltp_for_symbol(symbol)
            await asyncio.sleep(2)  # Sleep for 2 seconds between each fetch, to avoid overloading the server

if __name__ == "__main__":
    # Run the main function using asyncio
    asyncio.run(main())
