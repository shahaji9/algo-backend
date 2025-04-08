import os
import json
import django
import logging

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')

# Initialize Django
django.setup()

# Import external libraries
from fyers_apiv3 import fyersModel
import pyotp
from SmartApi import SmartConnect
from dhanhq import dhanhq

# Import Django models and tasks after initializing Django
from s2trade.apps.strategy.tasks import copy_trading_logs
from s2trade.apps.broker.models import Brokers
from s2trade.settings import redis_client


# Custom function to log success in bold green
def success(message):
    logging.info('\033[1;32m%s\033[0m', message)

# Custom function to log error in bold red
def error(message):
    logging.error('\033[1;31m%s\033[0m', message)

# constant
BUY_TYPE = "BUY"
SELL_TYPE = "SELL"

# AngeloneOrderManager
class CopyTradingAngeloneOrderManager:

    def __init__(self, user=None, angelone_symbol=None, quantity=None, order_type=None, live_ltp=None, stop_price=None, freeze_qty=None, when_called=None, to_dict=None, exch_seg=None, signal=None, angelone_token=None, lotsize=None, dhan_master_order_no=None):
        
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
        self.lotsize = lotsize
        self.dhan_master_order_no = dhan_master_order_no


    def angelone_place_buy_order(self):
       
        try:     

            client_id = self.user.get("client_id")
            api_key = self.user.get("broker_credentials").get("api_key")
            totp_key = self.user.get("broker_credentials").get("totp_key")
            password = self.user.get("broker_credentials").get("password")
           
            totp = pyotp.TOTP(totp_key).now()
                                
            smartApi = SmartConnect(api_key)
            smartApi.generateSession(client_id, password, totp)

            if self.exch_seg == "MCX":
                quantity = self.quantity * self.lotsize
            else:
                quantity = self.quantity
                
            if quantity >= 1:
                    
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

                response = smartApi.placeOrderFullResponse(orderparams)
                success(f"ANGELONE Place Buy Order Response : {response}")
                success(f" Client: {client_id}")
                print(response)

                order_id = response.get('data', {}).get('orderid')
                message = response.get('message')

                if response.get("message") == "SUCCESS":

                    cancelled_order_id = f"{client_id}_{order_id}"

                    existing_data = redis_client.get(f"{BUY_TYPE}_{self.dhan_master_order_no}")
                    if existing_data:
                        order_dict = json.loads(existing_data)
                    else:
                        order_dict = {}
                    
                    if Brokers.BrokerNames.ANGELONE.value not in order_dict:
                        order_dict[Brokers.BrokerNames.ANGELONE.value] = []
                    
                    order_dict[Brokers.BrokerNames.ANGELONE.value].append(cancelled_order_id)  

                    redis_client.set(f"{BUY_TYPE}_{self.dhan_master_order_no}", json.dumps(order_dict))

                    copy_trading_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, client_id, message, "BUY", self.angelone_symbol, self.quantity, self.live_ltp, self.when_called, self.to_dict)
                else:
                    copy_trading_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, client_id, message, "BUY", self.angelone_symbol, self.quantity, self.live_ltp, self.when_called, self.to_dict)
                            
            else:
                # quntity 0 then pass
                error(f"Quantity is {self.quantity}.")
                pass

        except Exception as e:
            error(f"Buy order placement failed: {e}")
            pass

    def angelone_place_sell_order(self):
        
        try:
            
            client_id = self.user.get("client_id")
            api_key = self.user.get("broker_credentials").get("api_key")
            totp_key = self.user.get("broker_credentials").get("totp_key")
            password = self.user.get("broker_credentials").get("password")

            totp = pyotp.TOTP(totp_key).now()
                                
            smartApi = SmartConnect(api_key)
            smartApi.generateSession(client_id, password, totp)

            if self.exch_seg == "MCX":
                quantity = self.quantity * self.lotsize
            else:
                quantity = self.quantity

            if quantity >= 1:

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


                response = smartApi.placeOrderFullResponse(orderparams)
                success(f"ANGELONE PlaceSell Order Response : {response}")
                success(f" Client: {client_id}")
                print(response)

                order_id = response.get('data', {}).get('orderid')
                message = response.get('message')

                if response.get("message") == "SUCCESS":

                    cancelled_order_id = f"{client_id}_{order_id}"

                    existing_data = redis_client.get(f"{SELL_TYPE}_{self.dhan_master_order_no}")
                    if existing_data:
                        order_dict = json.loads(existing_data)
                    else:
                        order_dict = {}
                    
                    if Brokers.BrokerNames.ANGELONE.value not in order_dict:
                        order_dict[Brokers.BrokerNames.ANGELONE.value] = []
                    
                    order_dict[Brokers.BrokerNames.ANGELONE.value].append(cancelled_order_id)  

                    redis_client.set(f"{SELL_TYPE}_{self.dhan_master_order_no}", json.dumps(order_dict))

                    copy_trading_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, client_id, message, "SELL", self.angelone_symbol, quantity, self.live_ltp, self.when_called, self.to_dict)
                else:
                    copy_trading_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, client_id, message, "SELL", self.angelone_symbol, quantity, self.live_ltp, self.when_called, self.to_dict)

        except Exception as e:
            error(f"SELL order placement failed: {e}")
            pass


# DhanOrderManager
class CopyTradingDhanOrderManager:

    def __init__(self, user=None, dhan_symbol=None, quantity=None, order_type=None, live_ltp=None, stop_price=None, freeze_qty=None, when_called=None, to_dict=None, exch_seg=None, dhan_token=None, dhan_master_order_no=None, instrument=None):
        self.user = user
        self.dhan_symbol = dhan_symbol
        self.quantity = quantity
        self.order_type = order_type
        self.live_ltp = live_ltp
        self.stop_price = stop_price
        self.freeze_qty = freeze_qty
        self.when_called = when_called
        self.to_dict = to_dict
        self.exch_seg = exch_seg
        self.dhan_token = dhan_token
        self.dhan_master_order_no = dhan_master_order_no
        self.instrument = instrument

    def get_exchange_segment(self):
        """Determine the exchange segment based on exch_seg value."""
        if self.exch_seg == 'NSE' and (self.instrument == "OPTIDX" or self.instrument == "OPTSTK"):
            return 'NSE_FNO'
        
        elif self.exch_seg == 'BSE' and self.instrument == "OPTIDX":
            return 'BSE_FNO'
        
        elif self.exch_seg == 'MCX' and self.instrument == "OPTFUT":
            return 'MCX_COMM'

        elif self.exch_seg == 'CUR':
            return 'NSE_CURRENCY'
        elif self.exch_seg == 'FNO':
            return 'NSE_FNO'
        elif self.exch_seg == 'NSE_FNO':
            return 'NSE_FNO'
        elif self.exch_seg == 'BSE_FNO':
            return 'BSE_FNO'
        elif self.exch_seg == 'INDEX':
            return 'IDX_I'
        else:
            raise ValueError(f"Unknown exchange segment: {self.exch_seg}")

    def get_order_type(self):
        """Determine the order type based on order_type value."""
        if self.order_type == 'LIMIT' or self.order_type == "LMT":
            return dhanhq.LIMIT
        elif self.order_type == 'MARKET' or self.order_type == "MKT":
            return dhanhq.MARKET
        elif self.order_type == 'SL':
            return dhanhq.SL
        elif self.order_type == 'SLM':
            return dhanhq.SLM
        else:
            raise ValueError(f"Unknown order type: {self.order_type}")

    def dhan_place_buy_order(self):
        try:
            client_id = self.user.get("client_id")
            access_token = self.user.get("access_token")
            
            dhan = dhanhq(client_id, access_token)
            exch_seg = self.get_exchange_segment()
            order_type = self.get_order_type()

            existing_data = redis_client.get(f"{BUY_TYPE}_{self.dhan_master_order_no}")
            match_found = False
            if existing_data:
                order_dict = json.loads(existing_data)
                dhan_orders = order_dict.get(Brokers.BrokerNames.DHAN.value, [])
                
                for order_entry in dhan_orders:
                    if order_entry.startswith(f"{client_id}_"):
                        print("Client Id Found In Redis.....................")
                        match_found = True
                        break

            if match_found:
                print(f"Order already exists for client: {client_id}")
                message = "Traded Pending Order."
                order_id = None
                copy_trading_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "BUY", self.dhan_symbol, self.quantity, self.live_ltp, self.when_called, self.to_dict)

            else:
                print(f"No existing order for client: {client_id}")
                if self.quantity >= 1:
                    response = dhan.place_order(
                        security_id=self.dhan_token,
                        exchange_segment=exch_seg,
                        transaction_type=dhan.BUY,
                        quantity=int(self.quantity),
                        order_type=order_type,
                        product_type=dhan.INTRA,
                        price=self.live_ltp
                    )

                    success(f"DHAN PlaceBuy Order Response : {response}")
                    success(f" Client: {client_id}")
                    print(f"{response}")
                    print("**********END*********")

                    order_id = response.get('data', {}).get('orderId')
                    message = response.get('data', {})

                    if response.get('status') == "success":
                        
                        cancelled_order_id = f"{client_id}_{order_id}"

                        existing_data = redis_client.get(f"{BUY_TYPE}_{self.dhan_master_order_no}")
                        if existing_data:
                            order_dict = json.loads(existing_data)
                        else:
                            order_dict = {}
                        
                        if Brokers.BrokerNames.DHAN.value not in order_dict:
                            order_dict[Brokers.BrokerNames.DHAN.value] = []
                        
                        order_dict[Brokers.BrokerNames.DHAN.value].append(cancelled_order_id)  

                        redis_client.set(f"{BUY_TYPE}_{self.dhan_master_order_no}", json.dumps(order_dict))

                        copy_trading_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "BUY", self.dhan_symbol, self.quantity, self.live_ltp, self.when_called, self.to_dict)
                    else:
                        copy_trading_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "BUY", self.dhan_symbol, self.quantity, self.live_ltp, self.when_called, self.to_dict)
                else:
                    # quantity 0 then pass
                    error(f"Quantity is {self.quantity}.")
                    pass
            
               

        except Exception as e:
            error(f"Buy order placement failed: {e}")
            pass

    def dhan_place_sell_order(self):
        try:
            print("In Dhan Sell ")
            client_id = self.user.get("client_id")
            access_token = self.user.get("access_token")
            
            dhan = dhanhq(client_id, access_token)
            existing_data = redis_client.get(f"{SELL_TYPE}_{self.dhan_master_order_no}")
            match_found = False
            if existing_data:
                order_dict = json.loads(existing_data)
                dhan_orders = order_dict.get(Brokers.BrokerNames.DHAN.value, [])
                
                for order_entry in dhan_orders:
                    if order_entry.startswith(f"{client_id}_"):
                        print("Client Id Found In Redis.....................")
                        match_found = True
                        break

            if match_found:
                message = "Traded Pending Sell Order."
                print("message:::")
                print(message)
                order_id = None
                copy_trading_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "SELL", self.dhan_symbol, self.quantity, self.live_ltp, self.when_called, self.to_dict)

            else:
                print(f"No existing order for client: {client_id}")

                exch_seg = self.get_exchange_segment()  # Common exchange segment logic
                order_type = self.get_order_type()  # Common order type logic
                payload = {
                    "security_id": self.dhan_token,
                    "exchange_segment": exch_seg,
                    "transaction_type": dhan.SELL,
                    "quantity": self.quantity,
                    "order_type": order_type,
                    "product_type": dhan.INTRA,
                    "price": self.live_ltp
                }

                print("Order Payload:", payload)

                if self.quantity >= 1:
                    if order_type == "STOP_LOSS":
                            response = dhan.place_order(
                            security_id=self.dhan_token,
                            exchange_segment=exch_seg,
                            transaction_type=dhan.SELL,
                            quantity=self.quantity,
                            order_type=order_type,
                            product_type=dhan.INTRA,
                            price=self.live_ltp,
                            trigger_price=self.live_ltp + 0.5  # Required for STOP_LOSS order

                        )
                    else:  
                            response = dhan.place_order(
                                security_id=self.dhan_token,
                                exchange_segment=exch_seg,
                                transaction_type=dhan.SELL,
                                quantity=self.quantity,
                                order_type=order_type,
                                product_type=dhan.INTRA,
                                price=self.live_ltp
                            )

                    success(f"DHAN Sell Order Response : {response}")
                    success(f" Client: {client_id}")
                    print(f"{response}")

                    order_id = response.get('data', {}).get('orderId')
                    message = response.get('data', {})

                    if response.get('status') == "success":

                        cancelled_order_id = f"{client_id}_{order_id}"

                        existing_data = redis_client.get(f"{SELL_TYPE}_{self.dhan_master_order_no}")
                        if existing_data:
                            order_dict = json.loads(existing_data)
                        else:
                            order_dict = {}
                        
                        if Brokers.BrokerNames.DHAN.value not in order_dict:
                            order_dict[Brokers.BrokerNames.DHAN.value] = []
                        
                        order_dict[Brokers.BrokerNames.DHAN.value].append(cancelled_order_id)  
                        print("order_dict::::::::::::::::")
                        print(order_dict)
                        print("dhan_master_order_no::::")
                        print(self.dhan_master_order_no)
                        redis_client.set(f"{SELL_TYPE}_{self.dhan_master_order_no}", json.dumps(order_dict))
                    
                        copy_trading_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "SELL", self.dhan_symbol, self.quantity, self.live_ltp, self.when_called, self.to_dict)
                    else:
                        copy_trading_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "SELL", self.dhan_symbol, self.quantity, self.live_ltp, self.when_called, self.to_dict)
                else:
                    # quantity 0 then pass
                    error(f"Quantity is {self.quantity}.")
                    pass
             
                

        except Exception as e:
            error(f"Sell order placement failed: {e}")



# Fyers order manager
class CopyTradingFyersOrderManager:
    
    def __init__(self, user=None, symbol=None, quantity=None, order_type=None, live_ltp=None, stop_price=None, freeze_qty=None, when_called=None, to_dict=None, signal=None, dhan_master_order_no=None):
        self.user = user
        self.symbol= symbol
        self.quantity = quantity
        self.order_type = order_type
        self.live_ltp = live_ltp
        self.stop_price =  stop_price
        self.freeze_qty  = freeze_qty
        self.when_called = when_called
        self.to_dict = when_called 
        self.signal = signal
        self.live_ltp = live_ltp
        self.dhan_master_order_no = dhan_master_order_no

    # Place BUY order 
    def fyers_place_buy_orders(self):

        try:
                   
            APP_ID = self.user.get("client_id")
            APP_TYPE = self.user.get("broker_credentials", {}).get("app_type") 
            client_id = f'{APP_ID}-{APP_TYPE}' if APP_ID and APP_TYPE else None
            access_token = self.user.get("access_token")

            # Initialize the FyersModel instance
            fyers = fyersModel.FyersModel(client_id=client_id, token=access_token, is_async=False, log_path="")

            if self.quantity >= 1:

                data = {
                    "symbol": self.symbol,
                    "qty": int(self.quantity),
                    "type": self.order_type,
                    "side": 1,  # 1 indicates a buy order
                    "productType": "INTRADAY",
                    "limitPrice": self.live_ltp,
                    "stopPrice": 0,
                    "validity": "DAY",
                    "disclosedQty": 0,
                    "offlineOrder": False,
                    "orderTag": "tag1",
                }
                
                # Place the order
                response = fyers.place_order(data=data)
                print(f"{response}")
                success(f"FYERS Buy Order Response : {response}")
                success(f" Client: {client_id}")

                order_id = response.get("id")
                message = response.get("message")

                if response.get("s") == "error":   
                # if response.get("s") == "ok":
                    cancelled_order_id = f"{client_id}_{order_id}"

                    existing_data = redis_client.get(f"{BUY_TYPE}_{self.dhan_master_order_no}")
                    if existing_data:
                        order_dict = json.loads(existing_data)
                    else:
                        order_dict = {}
                    
                    if Brokers.BrokerNames.FYERS.value not in order_dict:
                        order_dict[Brokers.BrokerNames.FYERS.value] = []
                    
                    order_dict[Brokers.BrokerNames.FYERS.value].append(cancelled_order_id)  

                    redis_client.set(f"{BUY_TYPE}_{self.dhan_master_order_no}", json.dumps(order_dict))

                    copy_trading_logs.delay(order_id, Brokers.BrokerNames.FYERS, client_id, message, "BUY", self.symbol, self.quantity, self.live_ltp, self.when_called, self.to_dict)
                else:
                    copy_trading_logs.delay(order_id, Brokers.BrokerNames.FYERS, client_id, message, "BUY", self.symbol, self.quantity, self.live_ltp, self.when_called, self.to_dict) 
            else:
                # quntity 0 then pass
                error(f"Quantity is {self.quantity}.")
                pass

        except Exception as e:
            error(f"Buy order placement failed: {e}")
            pass


    def fyers_place_sell_orders(self):
        try:
            APP_ID = self.user.get("client_id")
            APP_TYPE = self.user.get("broker_credentials", {}).get("app_type") 
            client_id = f'{APP_ID}-{APP_TYPE}' if APP_ID and APP_TYPE else None
            access_token = self.user.get("access_token")

            fyers = fyersModel.FyersModel(client_id=client_id, token=access_token, is_async=False, log_path="")
           
            if self.quantity >= 1:
            
                data = {
                    "symbol": self.symbol,
                    "qty": self.quantity,
                    "type":self.order_type,
                    "side": -1,  # 1 indicates a sell order
                    "productType": "INTRADAY",
                    "limitPrice": self.live_ltp,
                    "stopPrice": self.stop_price,
                    "validity": "DAY",
                    "disclosedQty": 0,
                    "offlineOrder": False,
                    "orderTag": "tag1",
                }

                print(data)

                # Place the order
                response = fyers.place_order(data=data)
                print(f"{response}")
                success(f"FYERS Sell Order Response : {response}")
                success(f" Client: {client_id}")
                
                order_id = response.get("id")
                message = response.get("message")
                if response.get("s") == "ok":

                    cancelled_order_id = f"{client_id}_{order_id}"

                    existing_data = redis_client.get(f"{SELL_TYPE}_{self.dhan_master_order_no}")
                    if existing_data:
                        order_dict = json.loads(existing_data)
                    else:
                        order_dict = {}
                    
                    if Brokers.BrokerNames.FYERS.value not in order_dict:
                        order_dict[Brokers.BrokerNames.FYERS.value] = []
                    
                    order_dict[Brokers.BrokerNames.FYERS.value].append(cancelled_order_id)  

                    redis_client.set(f"{SELL_TYPE}_{self.dhan_master_order_no}", json.dumps(order_dict))
                
                    copy_trading_logs.delay(order_id, Brokers.BrokerNames.FYERS, client_id, message, "SELL", self.symbol, self.quantity, self.live_ltp, self.when_called, self.to_dict)
                else:
                    copy_trading_logs.delay(order_id, Brokers.BrokerNames.FYERS, client_id, message, "SELL", self.symbol, self.quantity, self.live_ltp, self.when_called, self.to_dict)
            else:
                # quntity 0 then pass
                error(f"Quantity is {self.quantity}.")
                pass

        except Exception as e:
            error(f"SELL order placement failed: {e}")
            pass 

   