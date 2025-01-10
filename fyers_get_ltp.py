import os
import django
import threading
from fyers_apiv3.FyersWebsocket import data_ws

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')
django.setup()

from s2trade.apps.accounts.models import BrokerAccount

# Callback function to handle incoming messages from the WebSocket.
def onmessage(message):
    """
    Callback function to handle incoming messages from the FyersDataSocket WebSocket.

    Parameters:
        message (dict): The received message from the WebSocket.
    """
    # Check if 'ltp' (Last Traded Price) is in the message
    if 'ltp' in message:
        ltp = message['ltp']
        symbol = message['symbol']
        print(f"Real-time LTP for {symbol}: {ltp}")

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

    # Subscribe to the specified symbols and data type
    symbols = ['NSE:BANKNIFTY25JAN48200PE', 'NSE:BANKNIFTY25JAN49000CE']
    fyers.subscribe(symbols=symbols, data_type=data_type)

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
