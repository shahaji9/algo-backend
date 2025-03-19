import os
import django
import logging

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')

# Initialize Django
django.setup()

# Import external libraries
from fyers_apiv3 import fyersModel

# Import Django models and tasks after initializing Django
from s2trade.apps.strategy.tasks import broker_orders_logs, client_orders_logs
from s2trade.apps.broker.models import Brokers

# Custom function to log success in bold green
def success(message):
    logging.info('\033[1;32m%s\033[0m', message)

# Custom function to log error in bold red
def error(message):
    logging.error('\033[1;31m%s\033[0m', message)


# number_split
def number_split(qty, freeze_quantity):
    if freeze_quantity <= 0:
        raise ValueError("freeze_quantity must be greater than 0")
    
    # Calculate full chunks and remainder
    full_chunks = qty // freeze_quantity
    remainder = qty % freeze_quantity

    # Create the result list
    result = [freeze_quantity] * full_chunks

    if remainder > 0:
        result.append(remainder)

    return result

class FyersOrderManager:

    def __init__(self, user=None, symbol=None, quantity=None, order_type=None, live_ltp=None, stop_price=None, freeze_qty=None, when_called=None, to_dict=None, signal=None):
        self.user = user
        self.symbol = symbol
        self.quantity = quantity
        self.order_type = order_type
        self.live_ltp = live_ltp
        self.stop_price = stop_price
        self.freeze_qty = freeze_qty
        self.when_called = when_called
        self.to_dict = to_dict
        self.signal = signal
        self.live_ltp = live_ltp

    # Place BUY order 
    def fyers_place_buy_orders(self):
        try:
            APP_ID = self.user.get("client_id")
            APP_TYPE = self.user.get("broker_credentials", {}).get("app_type") 
            client_id = f'{APP_ID}-{APP_TYPE}' if APP_ID and APP_TYPE else None
            access_token = self.user.get("access_token")

            # Initialize the FyersModel instance
            fyers = fyersModel.FyersModel(client_id=client_id, token=access_token, is_async=False, log_path="")

            if self.order_type == "LIMIT":
                od = 1
            elif self.order_type == "MARKET":
                od = 2    
            elif self.order_type == "SL-M":
                od = 3 
            elif self.order_type == "SL-L":
                od = 4    

            if self.quantity >= 1:
                if self.quantity > self.freeze_qty:
                    quantity_list = number_split(self.quantity, self.freeze_qty)
                
                    for order_qty in quantity_list:
                        # Prepare the order data
                        data = {
                            "symbol": self.symbol,
                            "qty": int(order_qty),
                            "type": od,
                            "side": 1,  # 1 indicates a buy order
                            "productType": "INTRADAY",
                            "limitPrice": self.live_ltp,
                            "stopPrice": 0,
                            "validity": "DAY",
                            "disclosedQty": 0,
                            "offlineOrder": False,
                            "orderTag": "tag1",
                        }

                        success("Executing multiple BUY orders.") 
                        # Place the order
                        response = fyers.place_order(data=data)
                        success(f"{response}")
                    
                        order_id = response.get("id")
                        message = response.get("message")
                        if response.get("s") == "ok":
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.FYERS, client_id, message, "BUY", self.symbol, order_qty, self.live_ltp, self.when_called, self.to_dict)
                        else:
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.FYERS, client_id, message, "BUY", self.symbol, order_qty, self.live_ltp, self.when_called, self.to_dict)
                else:
                    data = {
                        "symbol": self.symbol,
                        "qty": int(self.quantity),
                        "type": od,
                        "side": 1,  # 1 indicates a buy order
                        "productType": "INTRADAY",
                        "limitPrice": self.live_ltp,
                        "stopPrice": 0,
                        "validity": "DAY",
                        "disclosedQty": 0,
                        "offlineOrder": False,
                        "orderTag": "tag1",
                    }

                    print("Executing single BUY orders.")
                
                    # Place the order
                    response = fyers.place_order(data=data)
                    print(f"{response}")
                    
                    order_id = response.get("id")
                    message = response.get("message")
                    if response.get("s") == "ok":                    
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.FYERS, client_id, message, "BUY", self.symbol, self.quantity, self.live_ltp, self.when_called, self.to_dict)
                    else:
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.FYERS, client_id, message, "BUY", self.symbol, self.quantity, self.live_ltp, self.when_called, self.to_dict)
            else:
                # Quantity 0, pass
                error(f"Quantity is {self.quantity}.")
                pass

        except Exception as e:
            error(f"Buy order placement failed: {e}")
            pass

    # Place SELL order
    def fyers_place_sell_orders(self):
        try:
            APP_ID = self.user.get("client_id")
            APP_TYPE = self.user.get("broker_credentials", {}).get("app_type") 
            client_id = f'{APP_ID}-{APP_TYPE}' if APP_ID and APP_TYPE else None
            access_token = self.user.get("access_token")

            fyers = fyersModel.FyersModel(client_id=client_id, token=access_token, is_async=False, log_path="")
            sell_price = self.live_ltp

            if self.order_type == "LIMIT":
                od = 1
            elif self.order_type == "MARKET":
                od = 2 
                sell_price = 0
            elif self.order_type == "SL-M":
                od = 3 
            elif self.order_type == "SL-L":
                od = 4    

            if self.quantity >= 1:
                if self.quantity > self.freeze_qty:
                    quantity_list = number_split(self.quantity, self.freeze_qty)
                    print("quantity_list", quantity_list)
                    for order_qty in quantity_list:
                        # Prepare the order data
                        data = {
                            "symbol": self.symbol,
                            "qty": int(order_qty),
                            "type": od,
                            "side": -1,  # -1 indicates a sell order
                            "productType": "INTRADAY",
                            "limitPrice": sell_price,
                            "stopPrice": self.stop_price,
                            "validity": "DAY",
                            "disclosedQty": 0,
                            "offlineOrder": False,
                            "orderTag": "tag1",
                        }

                        success("Executing multiple SELL orders.")
                        client_orders_logs.delay(client_id, self.signal, self.symbol, int(order_qty), self.live_ltp, self.when_called, self.to_dict)

                        # Place the order
                        response = fyers.place_order(data=data)
                        success(f"{response}")
                        
                        order_id = response.get("id")
                        message = response.get("message")
                        if response.get("s") == "ok":
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.FYERS, client_id, message, "SELL", self.symbol, order_qty, self.live_ltp, self.when_called, self.to_dict)
                        else:
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.FYERS, client_id, message, "SELL", self.symbol, order_qty, self.live_ltp, self.when_called, self.to_dict)

                else:
                    data = {
                        "symbol": self.symbol,
                        "qty": self.quantity,
                        "type": od,
                        "side": -1,  # -1 indicates a sell order
                        "productType": "INTRADAY",
                        "limitPrice": sell_price,
                        "stopPrice": self.stop_price,
                        "validity": "DAY",
                        "disclosedQty": 0,
                        "offlineOrder": False,
                        "orderTag": "tag1",
                    }

                    success("Executing single SELL orders.")
                    client_orders_logs.delay(client_id, self.signal, self.symbol, int(self.quantity), self.live_ltp, self.when_called, self.to_dict)

                    # Place the order
                    response = fyers.place_order(data=data)
                    success(f"{response}")
                    
                    order_id = response.get("id")
                    message = response.get("message")
                    if response.get("s") == "ok":
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.FYERS, client_id, message, "SELL", self.symbol, self.quantity, self.live_ltp, self.when_called, self.to_dict)
                    else:
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.FYERS, client_id, message, "SELL", self.symbol, self.quantity, self.live_ltp, self.when_called, self.to_dict)
            else:
                # Quantity 0, pass
                error(f"Quantity is {self.quantity}.")
                pass

        except Exception as e:
            error(f"Sell order placement failed: {e}")
            pass 


if __name__ == '__main__':
    pass
    
    # symbol= "NSE:NIFTY2511623200CE" 
    # symbol= "NSE:BANKNIFTY25JAN49000CE" 
    # symbol= "MCX:CRUDEOIL25FEB6500PE" 
    # quantity=4
    # order_type="LIMIT"
    # live_ltp=228
    # stop_price=0
    # freeze_qty=10000
    # lot_size=100
    # capital=100000
    # when_called="Full exit"
    # to_dict={}

    # place_sell_orders(symbol, quantity, order_type, live_ltp, stop_price, freeze_qty, when_called, to_dict,"BUY")
