import os
import django
import threading
from fyers_apiv3.FyersWebsocket import data_ws

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')
django.setup()

from s2trade.apps.accounts.models import BrokerAccount
from s2trade.apps.strategy.models import Strategy
from s2trade.settings import redis_client

# Callback function to handle incoming messages from the WebSocket.
def onmessage(message):
    """
    Callback function to handle incoming messages from the WebSocket and update LTP in Redis and SQLite.

    Parameters:
        message (dict): The received message from the WebSocket.
    """
    # Retrieve 'ltp' and 'symbol' from the message using .get(), which avoids key errors
    ltp = message.get('ltp')
    symbol = message.get('symbol')

    # If either 'ltp' or 'symbol' is missing, skip processing and log the error
    if not ltp or not symbol:
        print(f"Invalid message: {message}. Both 'ltp' and 'symbol' are required.")
        return

    # Step 1: Update LTP in Redis (this operation is fast and non-blocking)
    redis_client.set(symbol, ltp)

    # Step 2: Fetch the LTP from Redis to update SQLite
    ltp_from_redis = redis_client.get(symbol)

    if ltp_from_redis:
        # Convert bytes to float (ensure data is in the correct format for SQLite)
        ltp_from_redis = float(ltp_from_redis)

        # Step 3: Update SQLite in an optimized way
        try:
            strategy = Strategy.objects.get(symbol=symbol)
            # Use `save(update_fields=[...])` to only update the `live_ltp` field and avoid unnecessary writes
            strategy.live_ltp = ltp_from_redis
            strategy.save(update_fields=['live_ltp'])  # Minimize write time by updating only the relevant field
            print(f"SQLite updated for {symbol} with LTP: {ltp_from_redis}")
        except Strategy.DoesNotExist:
            # If symbol not found in database, skip update
            print(f"Symbol {symbol} not found in database. LTP not updated.")
    else:
        print(f"LTP for {symbol} not found in Redis. Skipping SQLite update.")


        
# Callback function to handle WebSocket errors.
def onerror(message):
    print("Error:", message)

# Callback function to handle WebSocket connection close events.
def onclose(message):
    print("Connection closed:", message)

# Callback function to subscribe to data type and symbols upon WebSocket connection.
def onopen():
    # Specify the data type and symbols you want to subscribe to
    data_type = "SymbolUpdate"

    symbols_list = list(Strategy.objects.filter(is_active=True).values_list('symbol', flat=True))

    # Check if there are active symbols to subscribe to
    if not symbols_list:
        print("No active symbols found to subscribe to.")
        return  # Exit the function early if the list is empty


    fyers.subscribe(symbols=symbols_list, data_type=data_type)

    # Keep the socket running to receive real-time data
    fyers.keep_running()

# Function to run the WebSocket connection in a thread.
def start_websocket():

    token = BrokerAccount.objects.filter(is_active=True).first()

    # Replace the sample access token with your actual access token obtained from Fyers
    access_token = token.access_token

    # Create a FyersDataSocket instance with the provided parameters
    global fyers
    fyers = data_ws.FyersDataSocket(
        access_token=access_token,       # Access token in the format "appid:accesstoken"
        log_path="",                     # Path to save logs. Leave empty to auto-create logs in the current directory.
        litemode=True,                  # Lite mode disabled. Set to True if you want a lite response.
        write_to_file=False,              # Save response in a log file instead of printing it.
        reconnect=True,                  # Enable auto-reconnection to WebSocket on disconnection.
        on_connect=onopen,               # Callback function to subscribe to data upon connection.
        on_close=onclose,                # Callback function to handle WebSocket connection close events.
        on_error=onerror,                # Callback function to handle WebSocket errors.
        on_message=onmessage             # Callback function to handle incoming messages from the WebSocket.
    )

    # Establish a connection to the Fyers WebSocket
    fyers.connect()

def main():
    """
    The main function to initialize and run the WebSocket connection in a separate thread.
    """
    # Start the WebSocket connection in a separate thread.
    websocket_thread = threading.Thread(target=start_websocket)
    websocket_thread.start()

    # You can add other operations you want to run concurrently with the WebSocket here.
    # For example, you can continuously check for other processes or simply wait for user input.
    # In this case, we'll just wait for the WebSocket thread to finish (which it won't, since it keeps running).
    websocket_thread.join()

if __name__ == "__main__":
    # Call the main function when the script is executed.
    main()
