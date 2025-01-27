import os
import json
import django
import asyncio
import websockets
from asgiref.sync import sync_to_async
from fyers_apiv3 import fyersModel
import time

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')
django.setup()

connected_clients = set()  # Store connected clients

from s2trade.apps.broker.models import UserDematAccount
from s2trade.settings import redis_client

class LTPClient:
    def __init__(self, credential, symbols):
        self.fyers = None
        self.access_token = credential.access_token
        self.client_id = credential.client_id
        self.symbols = symbols

    async def get_instrument(self, instrument_codes):
        """Fetch LTP for the given instrument codes."""
        data = {"symbols": instrument_codes}
        fyers = fyersModel.FyersModel(client_id=self.client_id, token=self.access_token, is_async=False, log_path="")
        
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

                if ltp is not None and open_price is not None:
                    print(f"{symbol} LTP: {ltp}, {symbol} Open price: {open_price}")

                    total_open_ltp += ltp
                    total_open_price += open_price

                    result_data.append({
                        "symbol": symbol,
                        "ltp": ltp,
                        "open_price": open_price
                    })
                else:
                    print(f"Invalid data for {symbol}, skipping.")

            difference = total_open_ltp - total_open_price

            result_data.append({
                'total_open_ltp': total_open_ltp,
                'total_open_price': total_open_price,
                'difference': difference,
                'color': 'green' if difference > 0 else 'red'
            })

            print("LTP Data:", result_data)
            print("*"*100)
            await self.broadcast_to_clients(result_data)
        else:
            print(f"Error fetching quotes: {response}")

    async def broadcast_to_clients(self, data):
        """Broadcast data to all connected WebSocket clients."""
        if connected_clients:
            message = json.dumps(data)
            print(f"Broadcasting data to {len(connected_clients)} client(s).")
            await asyncio.gather(*(client.send(message) for client in connected_clients))
        else:
            print("No connected clients to broadcast.")

    async def fetch_ltp_for_symbol(self, symbol):
        """Fetch LTP data for a single symbol and broadcast."""
        data = {"symbol": symbol, "strikecount": 1, "timestamp": ""}
        fyers = fyersModel.FyersModel(client_id=self.client_id, token=self.access_token, is_async=False, log_path="")

        response = fyers.optionchain(data=data)
        
        if response.get('code') == 200 and 'data' in response:
            option_chain = response['data']['optionsChain']
            ltp = option_chain[0]['ltp']
            closest_strike = self.get_closest_strike(ltp, option_chain)

            if closest_strike:
                instrument_codes = [option['symbol'] for option in option_chain if option['strike_price'] == closest_strike]
                instrument_codes_str = ",".join(instrument_codes)

                await self.get_instrument(instrument_codes_str)
            else:
                print(f"No suitable strike found for {symbol}.")
        else:
            print(f"Failed to fetch option chain data for {symbol}.")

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

async def handle_client(websocket):
    """Handle WebSocket client connections."""
    print(f"New WebSocket connection: {websocket.remote_address}")
    connected_clients.add(websocket)

    try:
        while True:
            await asyncio.sleep(1)  # Keep the connection alive
            await websocket.pong()  # Send a WebSocket pong to keep the connection alive
    except websockets.exceptions.ConnectionClosed:
        print(f"Connection closed: {websocket.remote_address}")
        # Try to reconnect after a delay
        print("Attempting to reconnect...")
        await reconnect_client(websocket)
    finally:
        connected_clients.remove(websocket)
        print(f"Client {websocket.remote_address} removed. Total clients: {len(connected_clients)}")


async def reconnect_client(websocket):
    """Attempt to reconnect the WebSocket client."""
    retry_delay = 5  # Time in seconds between reconnection attempts
    while True:
        try:
            print(f"Reconnecting client {websocket.remote_address}...")
            # Here, you can use the same connection handle method or provide a new one
            new_websocket = await websockets.connect("ws://0.0.0.0:8765")  # Adjust the server address if needed
            print(f"Reconnected to {new_websocket.remote_address}")
            connected_clients.add(new_websocket)
            await handle_client(new_websocket)  # Handle the new WebSocket connection
            break
        except Exception as e:
            print(f"Reconnection failed: {e}")
            await asyncio.sleep(retry_delay)  # Wait before retrying


async def main():
    """Main function to run the WebSocket server and fetch LTP data."""
    credential = await get_credential()

    # Fetch all symbols from Redis
    keys = redis_client.keys('INDEX_SYMBOL_*')
    symbols = [key.decode('utf-8').replace('INDEX_SYMBOL_', '') for key in keys]

    # Initialize the LTP client with the symbols list
    client = LTPClient(credential, symbols)

    # Start WebSocket server
    server = await websockets.serve(handle_client, "0.0.0.0", 8765)
    print("WebSocket server started on ws://0.0.0.0:8765")
    
    # Fetch and broadcast LTP data for each symbol in a loop
    while True:
        for symbol in symbols:
            await client.fetch_ltp_for_symbol(symbol)
        await asyncio.sleep(2)  # Sleep between requests to prevent overload


if __name__ == "__main__":
    # Run the main function using asyncio
    asyncio.run(main())

