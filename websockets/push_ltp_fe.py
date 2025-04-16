import os
import sys

import json
import django
import asyncio
import websockets
sys.path.append('/home/s2tab/2025/s2trade')

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')
django.setup()

connected_clients = set()  # Store connected clients

from s2trade.settings import redis_client

class LTPClient:
   
    async def push_ltp(self, symbol):
        """Fetch LTP and subscription status for the given symbol."""

        # Fetch LTP from Redis
        live_ltp_str = redis_client.get(symbol)
        live_ltp = float(live_ltp_str) if live_ltp_str else None  # Handle missing LTP

        # Fetch subscription status from Redis
        is_subscribed = redis_client.sismember("subscribed_symbols", symbol)
        status = "subscribed" if is_subscribed else "unsubscribed"

        # Extract exchange and symbol name
        data = symbol.split(":")
        exc = data[0]
        sym = data[1]

        # Prepare the response
        all_results = {
            "exchange": exc,
            "symbol": sym,
            "ltp": live_ltp,  # Add LTP value
            "status": status  # Subscription status only
        }

        # Broadcast the result to clients
        await self.broadcast_to_clients(all_results)


    async def broadcast_to_clients(self, data):
        """Broadcast data to all connected WebSocket clients."""
        try:
            if connected_clients:
                for c in connected_clients:
                    print("client::::::::::",c.remote_address)

                message = json.dumps(data)
                print(f"Broadcasting data to {len(connected_clients)} client(s).")
                await asyncio.gather(*(client.send(message) for client in connected_clients))
            else:
                print("No connected clients to broadcast.")
        except:
            pass

async def handle_client(websocket):
    """Handle WebSocket client connections."""
    print(f"New WebSocket connection: {websocket.remote_address}")
    connected_clients.add(websocket)

    try:
        while True:
            await websocket.pong()  # Send a WebSocket pong to keep the connection alive
            await asyncio.sleep(1)  # Keep the connection alive
    except websockets.exceptions.ConnectionClosedOK:
        # Remove the client IP after the connection closes normally
        print(f"Client {websocket.remote_address} closed the connection normally.")
        connected_clients.remove(websocket)
                
    except websockets.exceptions.ConnectionClosed as e:
        print(f"Connection closed: {websocket.remote_address}. Reason: {e.reason}")
        connected_clients.remove(websocket)
        print(f"Client {websocket.remote_address} removed. Total clients: {len(connected_clients)}")

        # Wait and attempt reconnect
        await reconnect_client()
    except Exception as e:
        print(f"Unexpected error: {e}")
        await websocket.close()

async def reconnect_client():
    """Attempt to reconnect the WebSocket client."""
    retry_delay = 5  # Time in seconds between reconnection attempts
    while True:
        try:
            # Your logic here might depend on whether the WebSocket server is still running
            async with websockets.connect("ws://0.0.0.0:8766") as new_websocket:
                print(f"Reconnected to {new_websocket.remote_address}")
                connected_clients.add(new_websocket)
                await handle_client(new_websocket)  # Re-initialize the client handling
                break  # Successfully connected and handled, break the retry loop
        except Exception as e:
            print(f"Reconnection failed: {e}")
            await asyncio.sleep(retry_delay)  # Wait before retrying


async def main():
    
    # Initialize the LTP client with the symbols list
    client = LTPClient()

    # Start WebSocket server
    server = await websockets.serve(handle_client, "0.0.0.0", 8766)
    print("WebSocket server started on ws://0.0.0.0:8766")
    
    # Fetch and broadcast LTP data for each symbol in a loop
    while True:
        # Fetch all symbols from Redis
        keys = redis_client.keys('SYMBOL_*')
        symbols = [key.decode('utf-8').replace('SYMBOL_', '') for key in keys]

        for symbol in symbols:
            await client.push_ltp(symbol)
        await asyncio.sleep(0.1) 


if __name__ == "__main__":
    # Run the main function using asyncio
    asyncio.run(main())

