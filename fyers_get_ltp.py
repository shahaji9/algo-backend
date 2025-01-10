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
    Callback function to handle incoming messages from the FyersDataSocket WebSocket.

    Parameters:
        message (dict): The received message from the WebSocket.
    """

    # Ensure the 'ltp' and 'symbol' fields are in the message
    if 'ltp' in message and 'symbol' in message:
        ltp = message['ltp']
        symbol = message['symbol']

        # Log the real-time LTP
        print(f"Real-time LTP for {symbol}: {ltp}")

        # Update the LTP in Redis
        redis_client.set(symbol, ltp)  # This will update the existing key or add a new one

        # Update SQLite with the LTP value
        try:
            # Get the Strategy object corresponding to the symbol
            strategy = Strategy.objects.get(symbol=symbol)
            strategy.live_ltp = ltp  # Update the LTP field
            strategy.save()  # Save the updated Strategy object to the database
        except Strategy.DoesNotExist:
            # Handle case where the symbol does not exist in the database
            print(f"Symbol {symbol} does not exist in the database. LTP not saved to SQLite.")
    else:
        # If 'ltp' or 'symbol' is missing, log the entire message
        print(f"Invalid message received: {message}. Both 'ltp' and 'symbol' are required.")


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
