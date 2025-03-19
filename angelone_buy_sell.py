import os
import logging
import pyotp

# Initialize Django
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')
django.setup()

# Import custom modules after Django setup
from SmartApi import SmartConnect
from s2trade.apps.broker.models import Brokers
from fyers_buy_sell import number_split
from s2trade.apps.strategy.tasks import broker_orders_logs

# Custom function to log success in bold green
def success(message):
    logging.info('\033[1;32m%s\033[0m', message)

# Custom function to log error in bold red
def error(message):
    logging.error('\033[1;31m%s\033[0m', message)

class AngeloneOrderManager:

    def __init__(self, user=None, angelone_symbol=None, quantity=None, order_type=None, live_ltp=None, stop_price=None, freeze_qty=None, when_called=None, to_dict=None, exch_seg=None, signal=None, angelone_token=None):
        
        self.user = user
        self.angelone_symbol = angelone_symbol
        self.quantity = quantity
        self.order_type = order_type
        self.live_ltp = live_ltp
        self.stop_price = stop_price
        self.freeze_qty = freeze_qty
        self.when_called = when_called
        self.to_dict = to_dict
        self.exch_seg = exch_seg
        self.signal = signal
        self.angelone_token = angelone_token


    def angelone_place_buy_order(self):
        try:

            self.client_id = self.user.get("client_id")
            self.api_key = self.user.get("broker_credentials").get("api_key")
            self.totp_key = self.user.get("broker_credentials").get("totp_key")
            self.password = self.user.get("broker_credentials").get("password")

            self.totp = pyotp.TOTP(self.totp_key).now()
            self.smartApi = SmartConnect(self.api_key)
            self.smartApi.generateSession(self.client_id, self.password, self.totp)

            quantity = self.quantity
            if self.exch_seg == "MCX":
                quantity = self.quantity * self.to_dict.get("lot_size")

            if quantity >= 1:
                if quantity > self.freeze_qty:
                    quantity_list = number_split(quantity, self.freeze_qty)

                    for order_qty in quantity_list:
                        orderparams = {
                            "variety": "NORMAL",
                            "tradingsymbol": self.angelone_symbol,
                            "symboltoken": self.angelone_token,
                            "transactiontype": "BUY",
                            "exchange": self.exch_seg,
                            "ordertype": self.order_type,
                            "producttype": "INTRADAY",
                            "duration": "DAY",
                            "price": self.live_ltp,
                            "squareoff": "0",
                            "stoploss": "0",
                            "quantity": int(order_qty)
                        }

                        response = self.smartApi.placeOrderFullResponse(orderparams)
                        success(f"PlaceBuyOrder Response: {response}")

                        order_id = response.get('data', {}).get('orderid')
                        message = response.get('message')

                        if response.get("message") == "SUCCESS":
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, self.client_id, message, "BUY", self.angelone_symbol, order_qty, self.live_ltp, self.when_called, self.to_dict)
                        else:
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, self.client_id, message, "BUY", self.angelone_symbol, order_qty, self.live_ltp, self.when_called, self.to_dict)

                else:
                    orderparams = {
                        "variety": "NORMAL",
                        "tradingsymbol": self.angelone_symbol,
                        "symboltoken": self.angelone_token,
                        "transactiontype": "BUY",
                        "exchange": self.exch_seg,
                        "ordertype": self.order_type,
                        "producttype": "INTRADAY",
                        "duration": "DAY",
                        "price": self.live_ltp,
                        "squareoff": "0",
                        "stoploss": "0",
                        "quantity": quantity
                    }

                    response = self.smartApi.placeOrderFullResponse(orderparams)
                    print(f"PlaceBuyOrder Response: {response}")

                    order_id = response.get('data', {}).get('orderid')
                    message = response.get('message')

                    if response.get("message") == "SUCCESS":
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, self.client_id, message, "BUY", self.angelone_symbol, quantity, self.live_ltp, self.when_called, self.to_dict)
                    else:
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, self.client_id, message, "BUY", self.angelone_symbol, quantity, self.live_ltp, self.when_called, self.to_dict)
            else:
                # Quantity 0 then pass
                error(f"Quantity is {quantity}.")
                pass

        except Exception as e:
            error(f"Buy order placement failed: {e}")
            pass

    def angelone_place_sell_order(self):
        try:
            self.client_id = self.user.get("client_id")
            self.api_key = self.user.get("broker_credentials").get("api_key")
            self.totp_key = self.user.get("broker_credentials").get("totp_key")
            self.password = self.user.get("broker_credentials").get("password")

            self.totp = pyotp.TOTP(self.totp_key).now()
            self.smartApi = SmartConnect(self.api_key)
            self.smartApi.generateSession(self.client_id, self.password, self.totp)
            
            quantity = self.quantity
            if self.exch_seg == "MCX":
                quantity = self.quantity * self.to_dict.get("lot_size")

            if quantity >= 1:
                if quantity > self.freeze_qty:
                    quantity_list = number_split(quantity, self.freeze_qty)

                    for order_qty in quantity_list:
                        orderparams = {
                            "variety": "NORMAL",
                            "tradingsymbol": self.angelone_symbol,
                            "symboltoken": self.angelone_token,
                            "transactiontype": "SELL",
                            "exchange": self.exch_seg,
                            "ordertype": self.order_type,
                            "producttype": "INTRADAY",
                            "duration": "DAY",
                            "price": self.live_ltp,
                            "squareoff": "0",
                            "stoploss": "0",
                            "quantity": int(order_qty)
                        }

                        response = self.smartApi.placeOrderFullResponse(orderparams)
                        success(f"PlaceSellOrder Response: {response}")

                        order_id = response.get('data', {}).get('orderid')
                        message = response.get('message')

                        if response.get("message") == "SUCCESS":
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, self.client_id, message, "SELL", self.angelone_symbol, order_qty, self.live_ltp, self.when_called, self.to_dict)
                        else:
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, self.client_id, message, "SELL", self.angelone_symbol, order_qty, self.live_ltp, self.when_called, self.to_dict)

                else:
                    orderparams = {
                        "variety": "NORMAL",
                        "tradingsymbol": self.angelone_symbol,
                        "symboltoken": self.angelone_token,
                        "transactiontype": "SELL",
                        "exchange": self.exch_seg,
                        "ordertype": self.order_type,
                        "producttype": "INTRADAY",
                        "duration": "DAY",
                        "price": self.live_ltp,
                        "squareoff": "0",
                        "stoploss": "0",
                        "quantity": quantity
                    }

                    response = self.smartApi.placeOrderFullResponse(orderparams)
                    success(f"PlaceSellOrder Response: {response}")

                    order_id = response.get('data', {}).get('orderid')
                    message = response.get('message')

                    if response.get("message") == "SUCCESS":
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, self.client_id, message, "SELL", self.angelone_symbol, quantity, self.live_ltp, self.when_called, self.to_dict)
                    else:
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, self.client_id, message, "SELL", self.angelone_symbol, quantity, self.live_ltp, self.when_called, self.to_dict)

        except Exception as e:
            error(f"Sell order placement failed: {e}")
            pass


if __name__ == "__main__":
    
    angelone_symbol="NATURALGAS24MAR25350CE"
    quantity=3
    order_type="LIMIT"
    live_ltp=24
    stop_price=0
    freeze_qty=90000
    when_called="BUY" 
    to_dict={'symbol': 'MCX:NATURALGAS25MAR350CE', 'signal': 'BUY', 'order_type': 'LIMIT', 'derivative_type': 'OPTION', 'entry': 23.1, 'sl_first': 23.0, 'target': 26.0, 'sl_second': 23.8, 'full_exit': 26.0, 'book_50': 25.0, 'buy_status': True, 'book_50_status': False, 'current_sl_status': False, 'full_exit_status': False, 'quantity': 3, 'current_quantity': 3, 'is_active_50': True, 'freeze_qty': 90000, 'lot_size': 1250, 'capital': 100000.0, 'buffer_value': 0.2, 'loop': False, 'broker_json': {'ANGELONE': {'symbol': 'NATURALGAS24MAR25350CE', 'token': '446427', 'exch_seg': 'MCX'}, 'DHAN': {'symbol': 'NATURALGAS-24Mar2025-350-CE', 'token': 446427, 'exch_seg': 'MCX_COMM'}}, 'strategy_active': True, 'is_active': True}
 
    exch_seg="MCX"
    signal="BUY"
    angelone_token="446427"

    angle = AngeloneOrderManager()
    angle.angelone_place_buy_order(angelone_symbol, quantity,  order_type, live_ltp, stop_price, freeze_qty, when_called, to_dict, exch_seg, signal, angelone_token)