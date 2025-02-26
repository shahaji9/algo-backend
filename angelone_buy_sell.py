import os
import json
import pyotp
from SmartApi import SmartConnect
import logging

import django
# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')

# Initialize Django
django.setup()

from s2trade.settings import redis_client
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

    
    def __init__(self):

        self.users = []
        
        # Loop through all Redis keys to fetch user data
        for redis_key in redis_client.keys("demat_users_*"):
            user_data = redis_client.get(redis_key)
            
            if user_data:
                # Parse the JSON data for each user
                user_data = json.loads(user_data)
                
                # Check the conditions for each user
                if (user_data.get("is_logged_in") and not user_data.get("trading_disabled") and  user_data.get("broker_name") == Brokers.BrokerNames.ANGELONE):
                    
                    self.users.append(user_data)
        
        if not self.users:
            print("Users not found")

    def angelone_place_buy_order(self, user,angelone_symbol, quantity,  order_type, price, stop_price, freeze_qty, when_called, to_dict, exch_seg, signal, angelone_token):
        print("angel buy_sell place_buy_orders price:",price)
            
        try:
            # print("akshay")
            # print(to_dict.get("lot_size"))
            # print(quantity)
            if exch_seg == "MCX":
                    quantity = quantity * to_dict.get("lot_size")
                
            print("quantity::::::::::")
            print(quantity)
            # for user in self.users:
                
            client_id = user.get("client_id")
            api_key = user.get("broker_credentials").get("api_key")
            totp_key = user.get("broker_credentials").get("totp_key")
            password = user.get("broker_credentials").get("password")
    
            totp = pyotp.TOTP(totp_key).now()
                            
            smartApi = SmartConnect(api_key)
            smartApi.generateSession(client_id, password, totp)
            
            if quantity >= 1:
                print("1")
                if quantity > freeze_qty:
                    print(2)
                    quantity_list = number_split(quantity, freeze_qty)
                    print("akshay quantity_list::::::::::::::::::")
                    print(quantity_list)
                    for order_qty in quantity_list:
                            
                        orderparams = {
                            "variety": "NORMAL",
                            "tradingsymbol": angelone_symbol,
                            "symboltoken": angelone_token,
                            "transactiontype": "BUY",
                            "exchange": exch_seg,
                            "ordertype": order_type,
                            "producttype": "INTRADAY",
                            "duration": "DAY",
                            "price": price,
                            "squareoff": "0",
                            "stoploss": "0",
                            "quantity": int(order_qty)
                        }

                        response = smartApi.placeOrderFullResponse(orderparams)
                        success(f"PlaceBuyOrder Response : {response}")

                        order_id = response.get('data', {}).get('orderid')
                        message = response.get('message')

                        if response.get("message") == "SUCCESS":
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, client_id, message, "BUY", angelone_symbol, order_qty, price, when_called, to_dict)
                        else:
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, client_id, message, "BUY", angelone_symbol, order_qty, price, when_called, to_dict)
                                
                else:   
                    print(3)
                    orderparams = {
                        "variety": "NORMAL",
                        "tradingsymbol": angelone_symbol,
                        "symboltoken": angelone_token,
                        "transactiontype": "BUY",
                        "exchange": exch_seg,
                        "ordertype": order_type,
                        "producttype": "INTRADAY",
                        "duration": "DAY",
                        "price": price,
                        "squareoff": "0",
                        "stoploss": "0",
                        "quantity": quantity
                    }

                    response = smartApi.placeOrderFullResponse(orderparams)
                    print(f"PlaceBuyOrder Response : {response}")

                    order_id = response.get('data', {}).get('orderid')
                    message = response.get('message')

                    if response.get("message") == "SUCCESS":
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, client_id, message, "BUY", angelone_symbol, quantity, price, when_called, to_dict)
                    else:
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, client_id, message, "BUY", angelone_symbol, quantity, price, when_called, to_dict)
                            
            else:
                # quntity 0 then pass
                error(f"Quantity is {quantity}.")
                pass

        except Exception as e:
            error(f"Buy order placement failed: {e}")
            pass


    def angelone_place_sell_order(self,user, angelone_symbol, quantity,  order_type, live_ltp, stop_price, freeze_qty, when_called, to_dict, signal, exch_seg, angelone_token):
        
        try:

            # for user in self.users:
                
                client_id = user.get("client_id")
                api_key = user.get("broker_credentials").get("api_key")
                totp_key = user.get("broker_credentials").get("totp_key")
                password = user.get("broker_credentials").get("password")
        
                totp = pyotp.TOTP(totp_key).now()
                               
                smartApi = SmartConnect(api_key)
                smartApi.generateSession(client_id, password, totp)

                if quantity >= 1:

                    if quantity > freeze_qty:

                        quantity_list = number_split(quantity, freeze_qty)
                       
                        for order_qty in quantity_list:

                            orderparams = {
                                "variety": "NORMAL",
                                "tradingsymbol": angelone_symbol,
                                "symboltoken": angelone_token,
                                "transactiontype": "SELL",
                                "exchange": exch_seg,
                                "ordertype": order_type,
                                "producttype": "INTRADAY",
                                "duration": "DAY",
                                "price": live_ltp,
                                "squareoff": "0",
                                "stoploss": "0",
                                "quantity": int(order_qty)
                            }

                            response = smartApi.placeOrderFullResponse(orderparams)
                            success(f"PlaceBuyOrder Response : {response}")

                            order_id = response.get('data', {}).get('orderid')
                            message = response.get('message')

                            if response.get("message") == "SUCCESS":
                                broker_orders_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, client_id, message, "SELL", angelone_symbol, order_qty, live_ltp, when_called, to_dict)
                            else:
                                broker_orders_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, client_id, message, "SELL", angelone_symbol, order_qty, live_ltp, when_called, to_dict)
                                    
                    else:
                        orderparams = {
                            "variety": "NORMAL",
                            "tradingsymbol": angelone_symbol,
                            "symboltoken": angelone_token,
                            "transactiontype": "SELL",
                            "exchange": exch_seg,
                            "ordertype": order_type,
                            "producttype": "INTRADAY",
                            "duration": "DAY",
                            "price": live_ltp,
                            "squareoff": "0",
                            "stoploss": "0",
                            "quantity": quantity
                        }

                        response = smartApi.placeOrderFullResponse(orderparams)
                        success(f"PlaceBuyOrder Response : {response}")

                        order_id = response.get('data', {}).get('orderid')
                        message = response.get('message')

                        if response.get("message") == "SUCCESS":
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, client_id, message, "SELL", angelone_symbol, quantity, live_ltp, when_called, to_dict)
                        else:
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, client_id, message, "SELL", angelone_symbol, quantity, live_ltp, when_called, to_dict)

        except Exception as e:
            error(f"Sell order placement failed: {e}")
            pass


if __name__ == "__main__":
    
    angelone_symbol="NATURALGAS24MAR25350CE"
    quantity=3
    order_type="LIMIT"
    price=24
    stop_price=0
    freeze_qty=90000
    when_called="BUY" 
    to_dict={'symbol': 'MCX:NATURALGAS25MAR350CE', 'signal': 'BUY', 'order_type': 'LIMIT', 'derivative_type': 'OPTION', 'entry': 23.1, 'sl_first': 23.0, 'target': 26.0, 'sl_second': 23.8, 'full_exit': 26.0, 'book_50': 25.0, 'buy_status': True, 'book_50_status': False, 'current_sl_status': False, 'full_exit_status': False, 'quantity': 3, 'current_quantity': 3, 'is_active_50': True, 'freeze_qty': 90000, 'lot_size': 1250, 'capital': 100000.0, 'buffer_value': 0.2, 'loop': False, 'broker_json': {'ANGELONE': {'symbol': 'NATURALGAS24MAR25350CE', 'token': '446427', 'exch_seg': 'MCX'}, 'DHAN': {'symbol': 'NATURALGAS-24Mar2025-350-CE', 'token': 446427, 'exch_seg': 'MCX_COMM'}}, 'strategy_active': True, 'is_active': True}
 
    exch_seg="MCX"
    signal="BUY"
    angelone_token="446427"

    angle = AngeloneOrderManager()

    angle.angelone_place_buy_order(angelone_symbol, quantity,  order_type, price, stop_price, freeze_qty, when_called, to_dict, exch_seg, signal, angelone_token)