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
        Called when the WebSocket connection is established. Subscribes to the symbols.
        """
        data_type = "SymbolUpdate"
        symbols_list = list(Strategy.objects.filter(is_active=True).values_list('symbol', flat=True))

        if not symbols_list:
            print("No active symbols found to subscribe to.")
            return

        self.fyers.subscribe(symbols=symbols_list, data_type=data_type)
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

        print(f"Symbol: {symbol}, LTP: {ltp}")

        # If either 'ltp' or 'symbol' is missing, skip processing and log the error
        # if not ltp or not symbol:
        #     print(f"Invalid message: {message}. Both 'ltp' and 'symbol' are required.")
        #     return

        # # Step 2: Fetch the LTP from Redis to update SQLite
        # ltp_from_redis = redis_client.get(symbol)

        # if ltp_from_redis:
        #     # Convert bytes to float (ensure data is in the correct format for SQLite)
        #     ltp_from_redis = float(ltp_from_redis)

        #     # Step 3: Update SQLite in an optimized way
        #     try:
        #         strategy = Strategy.objects.get(symbol=symbol)
        #         # Use `save(update_fields=[...])` to only update the `live_ltp` field and avoid unnecessary writes
        #         strategy.live_ltp = ltp_from_redis
        #         strategy.save(update_fields=['live_ltp'])  # Minimize write time by updating only the relevant field
        #         print(f"SQLite updated for {symbol} with LTP: {ltp_from_redis}")
        #     except Strategy.DoesNotExist:
        #         # If symbol not found in database, skip update
        #         print(f"Symbol {symbol} not found in database. LTP not updated.")
        # else:
        #     print(f"LTP for {symbol} not found in Redis. Skipping SQLite update.")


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
