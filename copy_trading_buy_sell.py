import os
import django
import json
import logging
import pyotp

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')

# Initialize Django
django.setup()

# Import external libraries
from fyers_apiv3 import fyersModel
from dhanhq import dhanhq
from SmartApi import SmartConnect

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

class FyersCopyTradingOrderManager:
    
    def __init__(self):
        pass

    # Place BUY order 
    def fyers_copy_trading_place_buy_orders(self,user, symbol, quantity, order_type, price, stop_price, freeze_qty, when_called, to_dict, signal, live_ltp):

        try:
                   
            APP_ID = user.get("client_id")
            APP_TYPE = user.get("broker_credentials", {}).get("app_type") 
            client_id = f'{APP_ID}-{APP_TYPE}' if APP_ID and APP_TYPE else None
            access_token = user.get("access_token")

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

        except Exception as e:
            error(f"Buy order placement failed: {e}")
            pass


    # Place SALE order
    def fyers_copy_trading_place_sell_orders(self,user, symbol, quantity, order_type, live_ltp, stop_price, freeze_qty, when_called,to_dict,signal):
        
        try:
            APP_ID = user.get("client_id")
            APP_TYPE = user.get("broker_credentials", {}).get("app_type") 
            client_id = f'{APP_ID}-{APP_TYPE}' if APP_ID and APP_TYPE else None
            access_token = user.get("access_token")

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

        except Exception as e:
            error(f"Buy order placement failed: {e}")
            pass 

class DhanCopyTradingOrderManager:

    
    def __init__(self):
        pass

    def dhan_copy_trading_place_buy_order(self,user, dhan_symbol, quantity, order_type, price, stop_price, freeze_qty, when_called, to_dict, exch_seg, dhan_token):
        
        try:
            print("user:::")
            print(user)   
            client_id = user.get("client_id")
            access_token = user.get("access_token")
            
            dhan = dhanhq(client_id, access_token)

            if quantity >= 1:
                
                    response = dhan.place_order(
                        security_id=dhan_token,          
                        exchange_segment=exch_seg,
                        transaction_type=dhan.BUY,
                        quantity=int(quantity),
                        order_type=order_type,
                        product_type=dhan.INTRA,
                        price=price
                    )

                    print(f"{response}")
                    order_id = response.get('data', {}).get('orderId')
                    message = response.get('data', {})

                    if response.get('status') == "success":
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "BUY", dhan_symbol, quantity, price, when_called, to_dict)
                    else:
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "BUY", dhan_symbol, quantity, price, when_called, to_dict)
                                    
            else:
                # quntity 0 then pass
                error(f"Quantity is {quantity}.")
                pass

        except Exception as e:
            error(f"Buy order placement failed: {e}")
            pass


    def dhan_copy_trading_place_sell_order(self,user, dhan_symbol, quantity, order_type, live_ltp, stop_price, freeze_qty, when_called, to_dict, signal, exch_seg, dhan_token):
        
        try:
                
            client_id = user.get("client_id")
            access_token = user.get("access_token")
            
            dhan = dhanhq(client_id, access_token)

            if quantity >= 1:
                    response = dhan.place_order(
                        security_id=dhan_token,          
                        exchange_segment=exch_seg,
                        transaction_type=dhan.SELL,
                        quantity=quantity,
                        order_type=order_type,
                        product_type=dhan.INTRA,
                        price=live_ltp
                    )

                    success(f"{response}")
                
                    order_id = response.get('data', {}).get('orderId')
                    message = response.get('data', {})

                    if response.get('status') == "success":
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "SELL", dhan_symbol, quantity, live_ltp, when_called, to_dict)
                    else:
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "SELL", dhan_symbol, quantity, live_ltp, when_called, to_dict)
                                    
            else:
                # quntity 0 then pass
                error(f"Quantity is {quantity}.")
                pass

        except Exception as e:
            error(f"Sell order placement failed: {e}")    


class AngeloneCopyTradingOrderManager:

    
    def __init__(self):
        pass
        
    def angelone_copy_trading_place_buy_order(self, user,angelone_symbol, quantity,  order_type, price, stop_price, freeze_qty, when_called, to_dict, exch_seg, signal, angelone_token):
        
        try:
          
            if exch_seg == "MCX":
                quantity = quantity * to_dict.get("lot_size")
                
            client_id = user.get("client_id")
            api_key = user.get("broker_credentials").get("api_key")
            totp_key = user.get("broker_credentials").get("totp_key")
            password = user.get("broker_credentials").get("password")
    
            totp = pyotp.TOTP(totp_key).now()
                            
            smartApi = SmartConnect(api_key)
            smartApi.generateSession(client_id, password, totp)
            
            if quantity >= 1:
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


    def angelone_Copy_trading_place_sell_order(self,user, angelone_symbol, quantity,  order_type, live_ltp, stop_price, freeze_qty, when_called, to_dict, signal, exch_seg, angelone_token):
        
        try:

            client_id = user.get("client_id")
            api_key = user.get("broker_credentials").get("api_key")
            totp_key = user.get("broker_credentials").get("totp_key")
            password = user.get("broker_credentials").get("password")
            
            totp = pyotp.TOTP(totp_key).now()
                            
            smartApi = SmartConnect(api_key)
            smartApi.generateSession(client_id, password, totp)

            if exch_seg == "MCX":
                quantity = quantity * to_dict.get("lot_size")
                
            if quantity >= 1:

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
            error(f"Buy order placement failed: {e}")
            pass

