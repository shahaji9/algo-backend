import os
import json
import logging
import django
import websockets
import asyncio
from asgiref.sync import sync_to_async  # Import for running ORM queries in an async function

import pandas as pd

# Set Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')
django.setup()

from s2trade.settings import redis_client

from s2trade.apps.broker.models import Brokers
from copy_trading_handler import CopyTradingBrokerOrderProcessor
from copy_trading_cancel_order import CancelBuyOrders, CancelSellOrders
from copy_trading_modified_order import ModifyBuyOrders, ModifiedSellOrder
from s2trade.apps.strategy.tasks import copy_trading_logs
from s2trade.apps.strategy.tasks import cancel_order_logs


# Logging Setup
logging.basicConfig(level=logging.INFO)

class DhanWebSocketClient:
    """Handles Dhan WebSocket connections and order updates for multiple users."""

    def __init__(self, client_id, access_token):
        """Initialize WebSocket client."""
        self.client_id = client_id
        self.access_token = access_token
        self.order_feed_wss = "wss://api-order-update.dhan.co"
        self.websocket = None  
        self.brokers_dict = {}

        self.order_manager = CopyTradingBrokerOrderProcessor()

        self.cancel_buy_order = CancelBuyOrders()
        self.cancel_sell_order = CancelSellOrders()

        self.modified_buy_order = ModifyBuyOrders()
        self.modified_sell_order = ModifiedSellOrder()

    def read_csv_file(self, file_path, column_name, value):
       
        """
        Utility function to read CSV file and filter by column value.
        """
        try:
            df = pd.read_csv(file_path, low_memory=False)
            
            result = df[df[column_name] == value]
            
            return result
        except FileNotFoundError:
            return None


    def extract_token_from_result(self, result, token_column):
        """
        Extract token from filtered result and handle missing values.
        Returns None if result is None / empty / column missing.
        """
        if result is None or result.empty:
            return None
        if token_column not in result.columns:
            return None
        if pd.isna(result[token_column].iloc[0]):
            return None
        return result[token_column].iloc[0]

    @staticmethod
    def _to_scalar(value):
        """Coerce numpy scalar to plain python scalar; pass through None."""
        if value is None:
            return None
        return value.item() if hasattr(value, "item") else value

    def extract_token(self, trade_token):
        # Reset per-message so prior orders' broker data does not leak across.
        brokers = {}

        # Process Fyers CSV
        fyer_result = self.read_csv_file("symbolmaster/fyers_for_sym_master.csv", 'exToken', int(trade_token))
        if fyer_result is None:
            logging.error("File not found: symbolmaster/fyers_for_sym_master.csv")

        f_symbol = self.extract_token_from_result(fyer_result, 'symTicker')
        f_token = self._to_scalar(self.extract_token_from_result(fyer_result, 'exToken'))
        f_exch_seg = self.extract_token_from_result(fyer_result, 'exSymbol')

        if f_symbol is None or f_token is None:
            logging.error(f"FYERS row not found for exToken={trade_token}")

        brokers[Brokers.BrokerNames.FYERS.value] = {
            'symbol': f_symbol, 'token': f_token, 'exch_seg': f_exch_seg,
        }

        # Process AngelOne CSV
        angel_result = self.read_csv_file("symbolmaster/angelone_for_sym_master.csv", 'token', str(trade_token))
        if angel_result is None:
            logging.error("File not found: symbolmaster/angelone_for_sym_master.csv")

        symbol = self.extract_token_from_result(angel_result, 'symbol')
        token = self.extract_token_from_result(angel_result, 'token')
        exch_seg = self.extract_token_from_result(angel_result, 'exch_seg')
        lotsize = self._to_scalar(self.extract_token_from_result(angel_result, 'lotsize'))

        if symbol is None or token is None:
            logging.error(f"ANGELONE row not found for token={trade_token}")

        brokers[Brokers.BrokerNames.ANGELONE.value] = {
            'symbol': symbol, 'token': token, 'exch_seg': exch_seg, 'lotsize': lotsize,
        }

        self.brokers_dict = brokers
        return brokers
       

    async def connect(self):
        """Connect to Dhan WebSocket and maintain a connection."""
        while True:
            try:
                logging.info(f"🔗 Connecting to WebSocket for {self.client_id}...")

                async with websockets.connect(self.order_feed_wss) as self.websocket:
                    logging.info(f"✅ Connected to WebSocket for {self.client_id}!")

                    # Authenticate
                    await self.authenticate()

                    # Subscribe to order updates
                    await self.subscribe()

                    # Listen for messages
                    await self.listen_messages()

            except websockets.exceptions.ConnectionClosed as e:
                logging.error(f"🔴 Connection closed for {self.client_id}: {e}. Reconnecting in 5s...")
                await asyncio.sleep(5)
            except Exception as e:
                logging.error(f"❌ WebSocket Error for {self.client_id}: {e}. Retrying in 5s...")
                await asyncio.sleep(5)

    async def authenticate(self):
        """Send authentication request to WebSocket."""
        auth_message = {
            "LoginReq": {
                "MsgCode": 42,
                "ClientId": self.client_id,
                "Token": self.access_token
            },
            "UserType": "SELF"
        }
        await self.websocket.send(json.dumps(auth_message))
        logging.info(f"📩 Authentication request sent for {self.client_id}.")

    async def subscribe(self):
        """Subscribe to order updates."""
        subscribe_message = {
            "action": "subscribe",
            "type": "orderUpdate"
        }
        await self.websocket.send(json.dumps(subscribe_message))
        logging.info(f"📩 Subscribed to order updates for {self.client_id}.")

    async def listen_messages(self):
        """Continuously listen for incoming WebSocket messages."""
        async for message in self.websocket:
            logging.info(f"🔹 Received WebSocket Message for {self.client_id}: {message}")
            try:
                data = json.loads(message)
                await self.on_message(data)
            except json.JSONDecodeError:
                logging.error(f"⚠️ Invalid JSON received for {self.client_id}!")

    async def on_message(self, data):
        """Handle incoming order update messages."""
        # data ={"Data":{"exchange":"MCX","segment":"M","source":"N","securityId":"447904","clientId":"1102432813","exchOrderNo":"508619325469528","orderNo":"5803273279422","product":"M","txnType":"B","orderType":"LMT","validity":"DAY","quantity":1,"price":2,"offMktFlag":"0","orderDateTime":"2025-03-27 18:31:10","exchOrderTime":"2025-03-27 18:31:10","lastUpdatedTime":"2025-03-27 18:31:10","remarks":" ","mktType":"NL","reasonDescription":"EXCH:Order Cancelled","legNo":1,"instrument":"OPTFUT","symbol":"NATURALGAS-23Ap","productName":"MARGIN","status":"Cancelled","lotSize":1,"strikePrice":330,"expiryDate":"2025-04-23 00:00:00","optType":"XX","displayName":"NATURALGAS 23 APR 330 CALL","isin":"NA","series":"XX","goodTillDaysDate":"2025-03-27","refLtp":19.75,"tickSize":0.05,"algoId":"0","multiplier":1250,"correlationId":"NA"},"Type":"order_alert"}
        order_data = data.get("Data", {})

        if not order_data:
            logging.warning(f"⚠️ No 'Data' field in message for {self.client_id}. Ignoring.")
            return

        extracted_data = {
            "exchange": order_data.get("exchange"),
            "symbol": order_data.get("symbol", "Unknown"),
            "security_id": order_data.get("securityId"),
            "instrument": order_data.get("instrument"),
            "strike_price": order_data.get("strikePrice"),
            "expiry_date": order_data.get("expiryDate"),
            "option_type": order_data.get("optType"),
            "order_no": order_data.get("orderNo"),
            "txn_type": order_data.get("txnType"),
            "order_type": order_data.get("orderType"),
            "status": order_data.get("status"),
            "quantity": order_data.get("quantity"),
            "lot_size": order_data.get("lotSize"),
            "order_date": order_data.get("orderDateTime"),
            "ltp": order_data.get("refLtp"),
            "price": order_data.get("price"),
            "display_name": order_data.get("displayName"),
            "reason": order_data.get("reasonDescription"),
            "clientId": order_data.get("clientId"),
        }
       
        logging.info(f"📊 Order Update for {self.client_id}: {json.dumps(extracted_data, indent=2)}")

        # Process order update
        await self.handle_order_update(extracted_data)

    async def handle_order_update(self, order_data):
       
        try:
          
            follower_id = order_data.get("clientId")
            security_id = order_data.get("security_id")
            symbol = order_data.get("symbol")
            exchange = order_data.get("exchange")
            txn_type = order_data.get("txn_type")
            quantity = order_data.get("quantity")
            order_type = order_data.get("order_type")
            live_ltp = order_data.get("price")
            lot_size = order_data.get("lot_size")
            order_no = order_data.get("order_no")
            status = order_data.get("status")
            instrument = order_data.get("instrument")

            if order_type == "MKT":
                live_ltp = order_data.get("ltp")

            if follower_id:
                master_id = redis_client.keys(f"copy_trading_{follower_id}*")

                if len(master_id) == 1:
                    following_users = json.loads(redis_client.get(master_id[0]).decode('utf-8'))

                    fyres_and_anglone = self.extract_token(security_id)

                    self.brokers_dict[Brokers.BrokerNames.DHAN.value] = {'symbol': symbol, 'token': security_id, 'exch_seg': exchange, 'instrument':instrument}
                    self.brokers_dict.update(fyres_and_anglone)
                    
                    if not status == "Rejected": 
                                               
                        if txn_type == "B":
                            signal = "BUY"
                            when_called = "BUY"

                            if status == "Cancelled":
                                self.cancel_buy_order.master_dhan_order_id = order_no
                                self.cancel_buy_order.brokers_dict = self.brokers_dict
                                cancel_order_logs.delay(order_no, Brokers.BrokerNames.DHAN, follower_id, order_data)
                                
                                self.cancel_buy_order.cancel_buy_broker_order()
                            elif status == "Modified":  
                                self.modified_buy_order.master_dhan_order_id = order_no
                                self.modified_buy_order.brokers_dict = self.brokers_dict
                                self.modified_buy_order.price = live_ltp
                                copy_trading_logs.delay(order_no, Brokers.BrokerNames.DHAN, follower_id, "Modified Buy Pending Order.", "BUY", symbol, quantity, live_ltp, "BUY", order_data)
                                
                                self.modified_buy_order.modify_buy_broker_order() 
                            else:    
                                self.order_manager.users = following_users
                                self.order_manager.quantity = quantity
                                self.order_manager.order_type = order_type
                                self.order_manager.live_ltp = live_ltp
                                self.order_manager.stop_price = float(0)
                                self.order_manager.freeze_qty = float(0)
                                self.order_manager.when_called = when_called
                                self.order_manager.to_dict = order_data
                                self.order_manager.signal = signal
                                self.order_manager.broker_json = self.brokers_dict
                                self.order_manager.lot_size = lot_size
                                self.order_manager.dhan_master_order_no = order_no
                                self.order_manager.order_status = status
                                print("self.order_manager.order_status:::::",self.order_manager.order_status)
                                copy_trading_logs.delay(order_no, Brokers.BrokerNames.DHAN, follower_id, "", "BUY", symbol, quantity, live_ltp, when_called, order_data)
                                self.order_manager.place_buy_orders()

                        elif txn_type =="S":
                            
                            signal = "SELL"
                            when_called = "SELL"

                            if status == "Cancelled":
                                self.cancel_sell_order.master_dhan_order_id = order_no
                                self.cancel_sell_order.order_type = order_type
                                cancel_order_logs.delay(order_no, Brokers.BrokerNames.DHAN, follower_id, order_data)
                                
                                self.cancel_sell_order.cancel_sell_broker_order()

                            elif status == "Modified":
                                self.modified_sell_order.master_dhan_order_id = order_no
                                self.modified_sell_order.order_type = order_type
                                self.modified_sell_order.quantity = quantity
                                self.modified_sell_order.live_ltp = live_ltp
                                self.modified_sell_order.disclosed_quantity = 0
                                self.modified_sell_order.trigger_price = 0
                                self.modified_sell_order.validity = "DAY"
                                self.modified_sell_order.symbol = symbol
                                copy_trading_logs.delay(order_no, Brokers.BrokerNames.DHAN, follower_id, "Modified SELL Pending Order.", "SELL", symbol, quantity, live_ltp, "SELL", order_data)
                                
                                self.modified_sell_order.modified_sell_broker_order()

                            else:    
                                self.order_manager.users = following_users
                                self.order_manager.quantity = quantity
                                self.order_manager.order_type = order_type
                                self.order_manager.live_ltp = live_ltp
                                self.order_manager.stop_price = float(0)
                                self.order_manager.freeze_qty = float(0)
                                self.order_manager.when_called = when_called
                                self.order_manager.to_dict = order_data
                                self.order_manager.signal = signal
                                self.order_manager.broker_json = self.brokers_dict
                                self.order_manager.lot_size = lot_size
                                self.order_manager.order_status = status
                                self.order_manager.dhan_master_order_no = order_no
                               
                                copy_trading_logs.delay(order_no, Brokers.BrokerNames.DHAN, follower_id, "", "SELL", symbol, quantity, live_ltp, when_called, order_data)

                                self.order_manager.place_sell_orders()

                        else:
                            pass
                    else:
                        pass    

        except Exception as e:
            logging.error(f"{self.client_id}: {e}")


# ✅ Global dictionary to manage active WebSocket clients
active_clients = {}

async def manage_websockets():
    """Continuously monitor Redis for new users and manage WebSocket connections."""
    global active_clients

    while True:
        try:
            # 🔄 Fetch current users from Redis
            redis_keys = redis_client.keys("copy_trading_*")
            current_users = {}

            for redis_key in redis_keys:
                redis_key_str = redis_key.decode('utf-8')
                key_parts = redis_key_str.split('_token_')

                client_id = key_parts[0].replace("copy_trading_", "") 
                access_token = key_parts[1]

                current_users[client_id] = access_token

            # ✅ Add new users
            for client_id, access_token in current_users.items():
                if client_id not in active_clients:
                    logging.info(f"🚀 New user detected: {client_id}. Starting WebSocket...")
                    client = DhanWebSocketClient(client_id, access_token)
                    task = asyncio.create_task(client.connect())
                    active_clients[client_id] = task  # Store task reference

            # ❌ Remove users no longer in Redis
            for client_id in list(active_clients.keys()):
                if client_id not in current_users:
                    logging.info(f"❌ User {client_id} removed from Redis. Closing WebSocket...")
                    active_clients[client_id].cancel()  # Stop WebSocket task
                    del active_clients[client_id]

        except Exception as e:
            logging.error(f"⚠️ Error managing WebSockets: {e}")

        await asyncio.sleep(10)  # 🔄 Check Redis every 10 seconds

if __name__ == "__main__":
    asyncio.run(manage_websockets())