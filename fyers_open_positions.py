import os
import django
import json
import logging
import asyncio
import websockets

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')

# Initialize Django
django.setup()

# Import Django utilities
from asgiref.sync import sync_to_async
from fyers_apiv3 import fyersModel

# Import Django models
from s2trade.apps.broker.models import UserDematAccount

# WebSocket server configuration
HOST = "0.0.0.0"
PORT = 8765

# Set up logging
logging.basicConfig(level=logging.INFO)

def success(message):
    logging.info('\033[1;32m%s\033[0m', message)

def error(message):
    logging.error('\033[1;31m%s\033[0m', message)

# Convert synchronous Django ORM query to asynchronous
@sync_to_async
def get_users():
    return list(UserDematAccount.objects.filter(is_active=True, is_logged_in=True, trading_disabled=False))

async def fetch_data():
    """Fetch open positions from Fyers API for active users."""
    users = await get_users()
    
    if not users:
        error("Users not found")
        return []

    all_responses = []

    for user in users:
        APP_ID = user.client_id
        APP_TYPE = user.broker_credentials.get("app_type")
        client_id = f'{APP_ID}-{APP_TYPE}'
        access_token = user.access_token

        fyers = fyersModel.FyersModel(client_id=client_id, token=access_token, is_async=False, log_path="")
        response = fyers.positions()
        
        all_responses.append({
            "client_id": client_id,
            "response": response
        })

    return json.dumps(all_responses, indent=2)

async def broadcast_data():
    """Continuously send fetched data to connected WebSocket clients."""
    while True:
        data = await fetch_data()
        if data:
            print("data:::")
            print(data)
            success("Broadcasting data to clients")
            for websocket in connected_clients:
                try:
                    await websocket.send(data)
                except websockets.exceptions.ConnectionClosed:
                    continue  # Ignore closed connections
        await asyncio.sleep(5)  # Adjust frequency of data fetching

connected_clients = set()

async def handle_client(websocket):
    """Handles new WebSocket client connections."""
    print(f"New WebSocket connection: {websocket.remote_address}")
    
    connected_clients.add(websocket)
    try:
        async for _ in websocket:
            pass  # Keep connection open
    finally:
        print(f"Client {websocket.remote_address} closed the connection normally.")
        connected_clients.remove(websocket)

async def start_server():
    """Start WebSocket server and restart on crash."""
    while True:
        try:
            server = await websockets.serve(handle_client, HOST, PORT)
            logging.info(f"WebSocket server started on ws://{HOST}:{PORT}")
            await asyncio.gather(server.wait_closed(), broadcast_data())
        except Exception as e:
            error(f"Server crashed due to: {e}")
            logging.info("Restarting WebSocket server in 5 seconds...")
            await asyncio.sleep(5)  # Wait before restarting

if __name__ == "__main__":
    asyncio.run(start_server())
