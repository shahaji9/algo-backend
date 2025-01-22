import os
import django
import threading
from fyers_apiv3.FyersWebsocket import data_ws

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')
django.setup()

from s2trade.apps.broker.models import UserDematAccount
from s2trade.apps.strategy.models import Strategy
from s2trade.settings import redis_client

class WebSocketClient:
    """
    Class to manage the WebSocket connection and handle incoming messages.
    """

    def __init__(self):
        self.fyers = None
        self.token = None
        self.subscribed_symbols = set()  # Track currently subscribed symbols

    def connect(self):
        """
        Initializes the WebSocket connection and starts the connection process.
        """
        self.token = UserDematAccount.objects.filter(is_active=True).first()
        if not self.token:
            print("No active broker account found.")
            return

        access_token = self.token.access_token
        self.fyers = data_ws.FyersDataSocket(
            access_token=access_token,
            log_path="",
            litemode=True,
            write_to_file=False,
            reconnect=True,
            on_connect=self.onopen,
            on_close=self.onclose,
            on_error=self.onerror,
            on_message=self.onmessage
        )
        self.fyers.connect()

    def onopen(self):
        print(">><<" * 100)
        """
        Called when the WebSocket connection is established. Subscribes to the symbols.
        """
        data_type = "SymbolUpdate"
        active_symbols = Strategy.objects.filter(is_active=True).values_list('symbol', flat=True)
        inactive_symbols = Strategy.objects.filter(is_active=False).values_list('symbol', flat=True)

        # Subscribe to active symbols
        if active_symbols:
            self.fyers.subscribe(symbols=active_symbols, data_type=data_type)
            self.subscribed_symbols.update(active_symbols)

        # Unsubscribe from inactive symbols
        if inactive_symbols:
            self.fyers.unsubscribe(symbols=inactive_symbols)
            self.subscribed_symbols.difference_update(inactive_symbols)

        self.fyers.keep_running()

    def onclose(self, message):
        """
        Called when the WebSocket connection is closed.
        """
        print("Connection closed:", message)

    def onerror(self, message):
        """
        Called when an error occurs in the WebSocket connection.
        """
        print("Error:", message)

    def onmessage(self, message):
        """
        Callback function to handle incoming messages from the WebSocket and update LTP in Redis and SQLite.
        """
        # Retrieve 'ltp' and 'symbol' from the message using .get(), which avoids key errors
        ltp = message.get('ltp')
        symbol = message.get('symbol')

        # Step 1: Update LTP in Redis (this operation is fast and non-blocking)
        redis_client.set(symbol, ltp)

        # Step 2: Print the received LTP and symbol
        print("*" * 100)
        print(f"Symbol: {symbol}, LTP: {ltp}")

        # Step 3: Check if the symbol's strategy is active or inactive
        strategy = Strategy.objects.filter(symbol=symbol).first()

        if strategy:
            if strategy.is_active and symbol not in self.subscribed_symbols:
                # Subscribe if the strategy is active and the symbol isn't already subscribed
                self.fyers.subscribe(symbols=[symbol], data_type="SymbolUpdate")
                self.subscribed_symbols.add(symbol)
                print(f"Subscribed to {symbol}")

            elif not strategy.is_active and symbol in self.subscribed_symbols:
                # Unsubscribe if the strategy is inactive and the symbol is subscribed
                self.fyers.unsubscribe(symbols=[symbol])
                self.subscribed_symbols.remove(symbol)
                print(f"Unsubscribed from {symbol}")

       
class WebSocketManager:
    """
    Manages the threading and initialization of the WebSocket client.
    """

    def __init__(self):
        self.websocket_thread = None
        self.websocket_client = WebSocketClient()

    def start(self):
        """
        Starts the WebSocket client in a separate thread.
        """
        self.websocket_thread = threading.Thread(target=self.websocket_client.connect)
        self.websocket_thread.start()

    def join(self):
        """
        Waits for the WebSocket thread to finish.
        """
        if self.websocket_thread:
            self.websocket_thread.join()


def main():
    """
    Main function to initialize and run the WebSocket connection.
    """
    manager = WebSocketManager()
    manager.start()
    manager.join()


if __name__ == "__main__":
    # Call the main function when the script is executed.
    main()
