import os
import django
import json
import logging

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')

# Initialize Django
django.setup()

# Import external libraries
from fyers_apiv3 import fyersModel

# Import Django models and tasks after initializing Django
from s2trade.apps.strategy.tasks import broker_orders_logs,client_orders_logs
from s2trade.apps.broker.models import Brokers

from s2trade.settings import redis_client

# Set up logging configuration with red bold for errors and green bold for success
# logging.basicConfig(level=logging.DEBUG)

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
    
    def __init__(self):

        self.users = []
        
        # Loop through all Redis keys to fetch user data
        for redis_key in redis_client.keys("demat_users_*"):
            user_data = redis_client.get(redis_key)
            
            if user_data:
                # Parse the JSON data for each user
                user_data = json.loads(user_data)
                
                # Check the conditions for each user
                if (user_data.get("is_logged_in") and not user_data.get("trading_disabled") and  user_data.get("broker_name") == Brokers.BrokerNames.FYERS):
                    
                    self.users.append(user_data)
        
        if not self.users:
            error("Users not found")


    # Place BUY order 
    def fyers_place_buy_orders(self,user, symbol, quantity, order_type, price, stop_price, freeze_qty, when_called, to_dict, signal, live_ltp):

        # for user in self.users:
            
            APP_ID = user.get("client_id")
            APP_TYPE = user.get("broker_credentials", {}).get("app_type") 
            client_id = f'{APP_ID}-{APP_TYPE}' if APP_ID and APP_TYPE else None
            access_token = user.get("access_token")

            # if not client_id or not access_token:
            #     error(f"Missing credentials for user {user.get('client_id')}")
            #     continue  # Skip this user if credentials are missing


            # Initialize the FyersModel instance
            fyers = fyersModel.FyersModel(client_id=client_id, token=access_token, is_async=False, log_path="")

            if order_type == "LIMIT":
                od=1

            if order_type == "MARKET":
                od=2    

            if order_type == "SL-M)":
                od=3 

            if order_type == "SL-L":
                od=4    

            if quantity >= 1:
                if quantity > freeze_qty:
                    quantity_list = number_split(quantity, freeze_qty)
                
                    for order_qty in quantity_list:
                        # Prepare the order data
                        data = {
                            "symbol": symbol,
                            "qty": int(order_qty),
                            "type": od,
                            "side": 1,  # 1 indicates a buy order
                            "productType": "INTRADAY",
                            "limitPrice": live_ltp,
                            "stopPrice": 0,
                            "validity": "DAY",
                            "disclosedQty": 0,
                            "offlineOrder": False,
                            "orderTag": "tag1",
                        }

                        success("Executing multiple BUY orders.")
                        # client_orders_logs.delay(client_id,signal,symbol,int(order_qty),live_ltp,"buy",to_dict)
                        print("akshay")    
                        # Place the order
                        response = fyers.place_order(data=data)
                        success(f"{response}")
                    
                        order_id = response.get("id")
                        message = response.get("message")
                        if response.get("s") == "ok":
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.FYERS, client_id, message, "BUY", symbol, order_qty, live_ltp, when_called, to_dict)
                        else:
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.FYERS, client_id, message, "BUY", symbol, order_qty, live_ltp, when_called, to_dict)
                                        
                else:
                    
                    data = {
                        "symbol": symbol,
                        "qty": int(quantity),
                        "type": od,
                        "side": 1,  # 1 indicates a buy order
                        "productType": "INTRADAY",
                        "limitPrice": live_ltp,
                        "stopPrice": 0,
                        "validity": "DAY",
                        "disclosedQty": 0,
                        "offlineOrder": False,
                        "orderTag": "tag1",
                    }

                    print("Executing single BUY orders.")
                    # client_orders_logs.delay(client_id,signal,symbol,int(quantity),live_ltp,"buy",to_dict)
                    
                    print(data)
                    # Place the order
                    response = fyers.place_order(data=data)
                    print(f"{response}")
                    
                    order_id = response.get("id")
                    message = response.get("message")
                    if response.get("s") == "ok":                    
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.FYERS, client_id, message, "BUY", symbol, quantity, live_ltp, when_called, to_dict)
                    else:
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.FYERS, client_id, message, "BUY", symbol, quantity, live_ltp, when_called, to_dict) 
            else:
                # quntity 0 then pass
                error(f"Quantity is {quantity}.")
                pass

    # Place SALE order
    def fyers_place_sell_orders(self,user, symbol, quantity, order_type, live_ltp, stop_price, freeze_qty, when_called,to_dict,signal):
        
        # for user in self.users:
        
            APP_ID = user.get("client_id")
            APP_TYPE = user.get("broker_credentials", {}).get("app_type") 
            client_id = f'{APP_ID}-{APP_TYPE}' if APP_ID and APP_TYPE else None
            access_token = user.get("access_token")

            # if not client_id or not access_token:
            #     error(f"Missing credentials for user {user.get('client_id')}")
            #     continue  # Skip this user if credentials are missing


            fyers = fyersModel.FyersModel(client_id=client_id, token=access_token, is_async=False, log_path="")
            sell_price = live_ltp

            if order_type == "LIMIT":
                od=1

            if order_type == "MARKET":
                od=2 
                # live_ltp = 0   
                sell_price = 0

            if order_type == "SL-M":
                od=3 

            if order_type == "SL-L":
                od=4    

    
            if quantity >= 1:
                if quantity > freeze_qty:
                    quantity_list = number_split(quantity, freeze_qty)
                    print("quantity_list", quantity_list)
                    for order_qty in quantity_list:
                        # Prepare the order data
                        data = {
                            "symbol": symbol,
                            "qty": int(order_qty),
                            "type": od,
                            "side": -1,  # 1 indicates a sell order
                            "productType": "INTRADAY",
                            "limitPrice": sell_price,
                            "stopPrice": stop_price,
                            "validity": "DAY",
                            "disclosedQty": 0,
                            "offlineOrder": False,
                            "orderTag": "tag1",
                        }

                        success("Executing multiple SELL orders.")
                        client_orders_logs.delay(client_id,signal,symbol,int(order_qty),live_ltp,when_called,to_dict)

                        # Place the order
                        response = fyers.place_order(data=data)
                        success(f"{response}")
                        
                        order_id = response.get("id")
                        message = response.get("message")
                        if response.get("s") == "ok":
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.FYERS, client_id, message, "SELL", symbol, order_qty, live_ltp, when_called, to_dict)
                        else:
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.FYERS, client_id, message, "SELL", symbol, order_qty, live_ltp, when_called, to_dict)

                else:
                    data = {
                        "symbol": symbol,
                        "qty": quantity,
                        "type": od,
                        "side": -1,  # 1 indicates a sell order
                        "productType": "INTRADAY",
                        "limitPrice": sell_price,
                        "stopPrice": stop_price,
                        "validity": "DAY",
                        "disclosedQty": 0,
                        "offlineOrder": False,
                        "orderTag": "tag1",
                    }

                    success("Executing single SELL orders.")
                    client_orders_logs.delay(client_id,signal,symbol,int(quantity),live_ltp,when_called,to_dict)

                    # Place the order
                    response = fyers.place_order(data=data)
                    success(f"{response}")
                    
                    order_id = response.get("id")
                    message = response.get("message")
                    if response.get("s") == "ok":
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.FYERS, client_id, message, "SELL", symbol, quantity, live_ltp, when_called, to_dict)
                    else:
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.FYERS, client_id, message, "SELL", symbol, quantity, live_ltp, when_called, to_dict)
            else:
                # quntity 0 then pass
                error(f"Quantity is {quantity}.")
                pass


    if __name__ == '__main__':
        pass

        # {'symbol': 'NSE:NIFTY2512323200CE', 'qty': 225, 'type': 2, 'side': 1, 'productType': 'INTRADAY', 'limitPrice': 196.3, 'stopPrice': 0.0, 'validity': 'DAY', 'disclosedQty': 0, 'offlineOrder': False, 'orderTag': 'tag1'}

        # symbol= "NSE:NIFTY2511623200CE" 
        # symbol= "NSE:BANKNIFTY25JAN49000CE" 
        # symbol= "MCX:CRUDEOIL25FEB6500PE" 
        # quantity=4
        # order_type="LIMIT"
        # price=228
        # stop_price=0
        # freeze_qty=10000
        # lot_size=100
        # capital=100000
        # when_called="Full exit"
        # to_dict={}

        # place_sell_orders(symbol, quantity, order_type, price, stop_price, freeze_qty, when_called, to_dict,"BUY")
    