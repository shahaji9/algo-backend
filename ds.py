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

CHECK_INTERVAL = 10  # Check every 10 seconds
LTP_TIMEOUT = 10  # If no LTP update for 10 sec, re-subscribe


class WebSocketClient:
    """
    Manages the WebSocket connection, subscriptions, and updates.
    """

    def __init__(self):
        self.fyers = None
        self.token = None
        self.subscribed_symbols = set()
        self.last_ltp_time = {}  # Track last LTP update time
        self.lock = threading.Lock()  # Prevent race conditions
        self.running = True  # Control flag for background monitoring

    def log_symbol_subscription(self, symbol, status):
        """Logs the symbol subscription status in the database."""
        symbol_subscription, created = SymbolSubscription.objects.get_or_create(symbol=symbol)
        symbol_subscription.status = status
        symbol_subscription.save()

    def connect(self):
        """Initializes the WebSocket connection and starts workers."""
        self.token = UserDematAccount.objects.filter(is_active=True).first()
        if not self.token:
            print("❌ No active broker account found.")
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

        # Start the monitoring worker
        self.monitor_thread = threading.Thread(target=self.monitor_symbols_worker, daemon=True)
        self.monitor_thread.start()

    def onopen(self):
        """Subscribes to active symbols when WebSocket connects."""
        data_type = "SymbolUpdate"
        active_symbols = redis_client.smembers("active_symbols")
        active_symbols = {symbol.decode("utf-8") for symbol in active_symbols}

        with self.lock:
            self.subscribed_symbols = active_symbols

        if active_symbols:
            print("🔄 Subscribing to initial symbols:", active_symbols)
            self.fyers.subscribe(symbols=list(active_symbols), data_type=data_type)
            redis_client.sadd("subscribed_symbols", *active_symbols)
            for symbol in active_symbols:
                self.log_symbol_subscription(symbol, "subscribed")
        else:
            print("⚠ No active symbols found in Redis.")

        self.fyers.keep_running()

    def onclose(self, message):
        """Handles WebSocket closure."""
        print("❌ WebSocket closed:", message)

    def onerror(self, message):
        """Handles WebSocket errors."""
        print("⚠ WebSocket error:", message)

    def onmessage(self, message):
        """
        Handles incoming LTP updates and ensures only subscribed symbols are processed.
        """
        ltp = message.get("ltp")
        symbol = message.get("symbol")

        if ltp is None or symbol is None:
            return

        # Fetch latest subscribed symbols from Redis
        subscribed_symbols = redis_client.smembers("subscribed_symbols")
        subscribed_symbols = {s.decode("utf-8") for s in subscribed_symbols}

        if symbol not in subscribed_symbols:
            # print(f"❌ Ignoring LTP update for {symbol}, it is unsubscribed.")
            return  # Ignore updates for unsubscribed symbols

        # Update LTP only for subscribed symbols
        redis_client.set(symbol, ltp)
        redis_client.hset(f"symbol_status:{symbol}", mapping={"ltp": ltp, "status": "subscribed"})  # Store LTP & status

        self.last_ltp_time[symbol] = time.time()
        print(f"✅ Updated LTP: {symbol} -> {ltp}")

    def monitor_symbols_worker(self):
        """
        Runs every 10 seconds:
        - Checks if all active symbols are receiving LTP.
        - Re-subscribes symbols if no LTP update for 10 sec.
        - Unsubscribes inactive symbols.
        """
        while self.running:
            time.sleep(CHECK_INTERVAL)  # Wait before checking

            with self.lock:
                # Fetch active & inactive symbols from Redis
                active_symbols = redis_client.smembers("active_symbols")
                inactive_symbols = redis_client.smembers("inactive_symbols")
                active_symbols = {s.decode("utf-8") for s in active_symbols}
                inactive_symbols = {s.decode("utf-8") for s in inactive_symbols}

                current_time = time.time()

                # Step 1: Find symbols missing LTP updates
                missing_updates = {
                    symbol for symbol in active_symbols
                    if self.last_ltp_time.get(symbol, 0) < (current_time - LTP_TIMEOUT)
                }

                # Step 2: Subscribe symbols not updating
                if missing_updates:
                    print(f"🔄 Re-subscribing symbols with no LTP updates: {missing_updates}")
                    self.fyers.subscribe(symbols=list(missing_updates), data_type="SymbolUpdate")
                    redis_client.sadd("subscribed_symbols", *missing_updates)

                    for symbol in missing_updates:  # ✅ Properly loop through symbols
                        redis_client.hset(f"symbol_status:{symbol}", "status", "subscribed")
                        self.log_symbol_subscription(symbol, "subscribed")


                # Step 3: Unsubscribe inactive symbols
                symbols_to_unsubscribe = inactive_symbols & self.subscribed_symbols

                if symbols_to_unsubscribe:
                    print(f"❌ Unsubscribing symbols: {symbols_to_unsubscribe}")
                    self.fyers.unsubscribe(symbols=list(symbols_to_unsubscribe), data_type="SymbolUpdate")

                    # Wait for Fyers to process unsubscription
                    time.sleep(2)

                    # Double-check unsubscription and remove from Redis
                    for symbol in symbols_to_unsubscribe:
                        subscribed_check = redis_client.smembers("subscribed_symbols")
                        subscribed_check = {s.decode("utf-8") for s in subscribed_check}

                        if symbol in subscribed_check:
                            print(f"⚠ WARNING: {symbol} still subscribed! Retrying unsubscribe...")
                            self.fyers.unsubscribe(symbols=[symbol], data_type="SymbolUpdate")
                            redis_client.srem("subscribed_symbols", symbol)  # ✅ Remove from Redis
                        else:
                            redis_client.srem("subscribed_symbols", symbol)
                            redis_client.hset(f"symbol_status:{symbol}", "status", "unsubscribed")  # ✅ Update status
                            self.log_symbol_subscription(symbol, "unsubscribed")

                    # Remove LTP data from Redis
                    for symbol in symbols_to_unsubscribe:
                        redis_client.delete(symbol)  # ✅ Stop tracking unsubscribed symbol LTP

                    # Update tracking
                    self.subscribed_symbols -= symbols_to_unsubscribe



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
