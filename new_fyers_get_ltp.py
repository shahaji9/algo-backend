import os
import django
import threading
import time
from fyers_apiv3.FyersWebsocket import data_ws


# Set up Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "s2trade.settings")
django.setup()

from s2trade.settings import redis_client
from s2trade.apps.broker.models import UserDematAccount
from s2trade.apps.strategy.models import SymbolSubscription

CHECK_INTERVAL = 5  # Check every 10 seconds for symbol changes


class WebSocketClient:
    """
    Manages the WebSocket connection and handles incoming messages.
    """

    def __init__(self):
        self.fyers = None
        self.token = None
        self.subscribed_symbols = set()
        self.lock = threading.Lock()  # Prevent race conditions
        self.running = True  # Control flag for background monitoring

    def log_symbol_subscription(self, symbol, status):
        """Logs the symbol subscription status in the Django database."""
        symbol_subscription, created = SymbolSubscription.objects.get_or_create(symbol=symbol)
        symbol_subscription.status = status
        symbol_subscription.save()

    def connect(self):
        """Initializes the WebSocket connection."""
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
            on_message=self.onmessage,
        )
        self.fyers.connect()

        # Start the background thread for monitoring Redis
        self.monitor_thread = threading.Thread(target=self.monitor_redis, daemon=True)
        self.monitor_thread.start()

    def onopen(self):
        """Subscribes to initial active symbols from Redis."""
        data_type = "SymbolUpdate"
        active_symbols = redis_client.smembers("active_symbols")
        active_symbols = {symbol.decode("utf-8") for symbol in active_symbols}

        with self.lock:
            self.subscribed_symbols = active_symbols

        if active_symbols:
            print("Subscribing to initial symbols:", active_symbols)
            self.fyers.subscribe(symbols=list(active_symbols), data_type=data_type)
            redis_client.sadd("subscribed_symbols", *active_symbols)
            for symbol in active_symbols:
                self.log_symbol_subscription(symbol, "subscribed")
        else:
            print("No active symbols found in Redis.")

        self.fyers.keep_running()

    def onclose(self, message):
        """Handles WebSocket closure."""
        print("WebSocket closed:", message)

    def onerror(self, message):
        """Handles WebSocket errors."""
        print("WebSocket error:", message)

    def onmessage(self, message):
        """
        Callback function to handle incoming messages from the WebSocket and update LTP in Redis and SQLite.
        """
        ltp = message.get("ltp")
        symbol = message.get("symbol")

        if ltp is None or symbol is None:
            return

        # Check if the symbol is still subscribed before processing
        subscribed_symbols = redis_client.smembers("subscribed_symbols")
        subscribed_symbols = {s.decode("utf-8") for s in subscribed_symbols}

        if symbol not in subscribed_symbols:
            # print(f"Ignoring LTP update for {symbol} as it is unsubscribed.")
            return  # Stop processing this LTP update

        # Step 1: Update LTP in Redis (only for actively subscribed symbols)
        redis_client.set(symbol, ltp)
        print(f"Updated Redis: {symbol} -> {ltp}")


    def monitor_redis(self):
        """
        Background thread that continuously checks Redis for symbol changes and updates WebSocket subscriptions.
        """
        while self.running:
            time.sleep(CHECK_INTERVAL)  # Wait before checking

            # Fetch symbols from Redis
            active_symbols = redis_client.smembers("active_symbols")
            inactive_symbols = redis_client.smembers("inactive_symbols")
            active_symbols = {s.decode("utf-8") for s in active_symbols}
            inactive_symbols = {s.decode("utf-8") for s in inactive_symbols}

            with self.lock:
                # Identify symbols to subscribe/unsubscribe
                symbols_to_subscribe = active_symbols - self.subscribed_symbols
                symbols_to_unsubscribe = self.subscribed_symbols & inactive_symbols

                data_type = "SymbolUpdate"

                if symbols_to_subscribe:
                    print("Subscribing to new symbols:", symbols_to_subscribe)
                    self.fyers.subscribe(symbols=list(symbols_to_subscribe), data_type=data_type)
                    redis_client.sadd("subscribed_symbols", *symbols_to_subscribe)
                    for symbol in symbols_to_subscribe:
                        self.log_symbol_subscription(symbol, "subscribed")

                if symbols_to_unsubscribe:
                    print("Unsubscribing from inactive symbols:", symbols_to_unsubscribe)
                    self.fyers.unsubscribe(symbols=list(symbols_to_unsubscribe), data_type=data_type)
                    
                    # Ensure symbols are properly removed from Redis
                    for symbol in symbols_to_unsubscribe:
                        redis_client.srem("subscribed_symbols", symbol)  # Remove from Redis
                        self.log_symbol_subscription(symbol, "unsubscribed")

                    # Double-check unsubscription
                    time.sleep(2)  # Give time for Fyers to process unsubscription
                    subscribed_check = redis_client.smembers("subscribed_symbols")
                    subscribed_check = {s.decode("utf-8") for s in subscribed_check}
                    for symbol in symbols_to_unsubscribe:
                        if symbol in subscribed_check:
                            print(f"WARNING: {symbol} was not unsubscribed properly! Retrying...")
                            self.fyers.unsubscribe(symbols=[symbol], data_type=data_type)
                            redis_client.srem("subscribed_symbols", symbol)

                # Update local subscribed_symbols tracking
                self.subscribed_symbols = (self.subscribed_symbols - symbols_to_unsubscribe) | symbols_to_subscribe


class WebSocketManager:
    """Manages the WebSocket client in a separate thread."""

    def __init__(self):
        self.websocket_client = WebSocketClient()
        self.websocket_thread = threading.Thread(target=self.websocket_client.connect)

    def start(self):
        """Starts the WebSocket client in a new thread."""
        self.websocket_thread.start()

    def stop(self):
        """Stops the WebSocket client."""
        self.websocket_client.running = False
        self.websocket_thread.join()


def main():
    """Main function to start the WebSocket manager."""
    manager = WebSocketManager()
    manager.start()


if __name__ == "__main__":
    main()
