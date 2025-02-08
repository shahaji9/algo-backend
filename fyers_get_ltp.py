import os
import django
import threading
from fyers_apiv3.FyersWebsocket import data_ws
from s2trade.settings import redis_client
import time
from threading import Timer

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')
django.setup()

from s2trade.apps.broker.models import UserDematAccount
from s2trade.apps.strategy.models import SymbolSubscription

# This will be a set to track symbols that have received updates in the last minute
recently_updated_symbols = set()

# Timer interval in seconds (1 minute = 60 seconds)
CHECK_INTERVAL = 60

class WebSocketClient:
    """
    Class to manage the WebSocket connection and handle incoming messages.
    """

    def __init__(self):
        self.fyers = None
        self.token = None
        self.subscribed_symbols = set()  # Track currently subscribed symbols

    def log_symbol_subscription(self, symbol, status):
        """
        Logs the symbol subscription status ('subscribed' or 'unsubscribed') into the Django database.
        """
        # Use Django ORM to insert or update the record
        symbol_subscription, created = SymbolSubscription.objects.get_or_create(symbol=symbol)
        symbol_subscription.status = status
        symbol_subscription.save()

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
        """
        Called when the WebSocket connection is established. Subscribes to the active symbols from Redis.
        """
        data_type = "SymbolUpdate"

        # Fetch active symbols from Redis (this will be a set of symbols)
        active_symbols = redis_client.smembers('active_symbols')  # Assuming this is stored as a Redis set
        
        # Convert byte strings into regular strings
        active_symbols = {symbol.decode('utf-8') for symbol in active_symbols}

        # Subscribe to the active symbols
        if active_symbols:
            self.fyers.subscribe(symbols=list(active_symbols), data_type=data_type)
        else:
            print("No active symbols found in Redis.")
        
        # Keep the WebSocket connection alive
        self.fyers.keep_running()

    def onclose(self, message):
        """
        Called when the WebSocket connection is closed.
        """
        pass

    def onerror(self, message):
        """
        Called when an error occurs in the WebSocket connection.
        """
        pass

    def onmessage(self, message):
        """
        Callback function to handle incoming messages from the WebSocket and update LTP in Redis and SQLite.
        """
        ltp = message.get('ltp')
        symbol = message.get('symbol')

        if ltp is None or symbol is None:
            return

        # Step 1: Update LTP in Redis (this operation is fast and non-blocking)
        redis_client.set(symbol, ltp)

        # Mark the symbol as updated
        recently_updated_symbols.add(symbol)

        data_type = "SymbolUpdate"

        # Step 2: Fetch current active and inactive symbols from Redis using smembers (no pipeline)
        active_symbols = redis_client.smembers('active_symbols')
        inactive_symbols = redis_client.smembers('inactive_symbols')
        subscribed_symbols = redis_client.smembers('subscribed_symbols')

        # Decode byte strings into regular strings
        active_symbols = {s.decode('utf-8') for s in active_symbols}
        inactive_symbols = {s.decode('utf-8') for s in inactive_symbols}
        subscribed_symbols = {s.decode('utf-8') for s in subscribed_symbols}

        # Step 3: Unsubscribe from inactive symbols that are no longer active
        symbols_to_unsubscribe = inactive_symbols & subscribed_symbols
        if symbols_to_unsubscribe:
            print("Unsubscribing from symbols:", symbols_to_unsubscribe)
            self.fyers.unsubscribe(symbols=list(symbols_to_unsubscribe), data_type=data_type)

            # Remove unsubscribed symbols from the Redis set
            for symbol in symbols_to_unsubscribe:
                redis_client.srem('subscribed_symbols', symbol)
                self.log_symbol_subscription(symbol, 'subscribed')

        # Step 4: Subscribe to active symbols that are not already subscribed
        symbols_to_subscribe = active_symbols - subscribed_symbols
        if symbols_to_subscribe:
            print("Subscribing to symbols:", symbols_to_subscribe)
            self.fyers.subscribe(symbols=list(symbols_to_subscribe), data_type=data_type)

            # Add newly subscribed symbols to the Redis set
            for symbol in symbols_to_subscribe:
                redis_client.sadd('subscribed_symbols', symbol)
                self.log_symbol_subscription(symbol, 'subscribed')

        # Step 5: Print the received LTP and symbol
        print("*" * 100)
        print(f"Symbol: {symbol}, LTP: {ltp}")

    def check_for_missing_symbols(self):
        """
        Periodically check if all active symbols are receiving updates in the last minute.
        Subscribe to any active symbols that did not receive updates.
        """
        print("Checking for missing updates...")

        # Get active symbols from Redis
        active_symbols = redis_client.smembers('active_symbols')
        active_symbols = {s.decode('utf-8') for s in active_symbols}

        # Find active symbols that did not receive updates in the last minute
        symbols_missing_update = active_symbols - recently_updated_symbols
        if symbols_missing_update:
            print(f"Symbols missing update: {symbols_missing_update}")
            # Subscribe to missing symbols
            self.fyers.subscribe(symbols=list(symbols_missing_update), data_type="SymbolUpdate")
            for symbol in symbols_missing_update:
                redis_client.sadd('subscribed_symbols', symbol)
                self.log_symbol_subscription(symbol, 'subscribed')

        # Reset the recently updated symbols after each check
        recently_updated_symbols.clear()

        # Schedule the next check in 1 minute
        Timer(CHECK_INTERVAL, self.check_for_missing_symbols).start()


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
