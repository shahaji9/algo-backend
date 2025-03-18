import os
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
from s2trade.apps.strategy.tasks import broker_orders_logs, client_orders_logs
from s2trade.apps.broker.models import Brokers


# Custom function to log success in bold green
def success(message):
    logging.info('\033[1;32m%s\033[0m', message)

# Custom function to log error in bold red
def error(message):
    logging.error('\033[1;31m%s\033[0m', message)

# AngeloneOrderManager
class CopyTradingAngeloneOrderManager:

    def __init__(self, user=None, angelone_symbol=None, quantity=None, order_type=None, price=None, stop_price=None, freeze_qty=None, when_called=None, to_dict=None, exch_seg=None, signal=None, angelone_token=None, lotsize=None):
        
        self.user = user
        self.angelone_symbol = angelone_symbol
        self.quantity = quantity
        self.order_type = order_type
        self.price = price
        self.stop_price = stop_price
        self.freeze_qty = freeze_qty
        self.when_called = when_called
        self.to_dict = to_dict
        self.exch_seg = exch_seg
        self.signal = signal
        self.angelone_token = angelone_token
        self.lotsize = lotsize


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
                    "ordertype": "MARKET",
                    "producttype": "INTRADAY",
                    "duration": "DAY",
                    "price": self.price,
                    "squareoff": "0",
                    "stoploss": "0",
                    "quantity": quantity
                }

                response = smartApi.placeOrderFullResponse(orderparams)
                print(f"PlaceBuyOrder Response : {response}")

                order_id = response.get('data', {}).get('orderid')
                message = response.get('message')

                if response.get("message") == "SUCCESS":
                    broker_orders_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, client_id, message, "BUY", self.angelone_symbol, self.quantity, self.price, self.when_called, self.to_dict)
                else:
                    broker_orders_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, client_id, message, "BUY", self.angelone_symbol, self.quantity, self.price, self.when_called, self.to_dict)
                            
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
                    "ordertype": "MARKET",
                    "producttype": "INTRADAY",
                    "duration": "DAY",
                    "price": self.price,
                    "squareoff": "0",
                    "stoploss": "0",
                    "quantity": quantity
                }


                response = smartApi.placeOrderFullResponse(orderparams)
                success(f"PlaceBuyOrder Response : {response}")
                print(response)

                order_id = response.get('data', {}).get('orderid')
                message = response.get('message')

                if response.get("message") == "SUCCESS":
                    broker_orders_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, client_id, message, "SELL", self.angelone_symbol, quantity, self.price, self.when_called, self.to_dict)
                else:
                    broker_orders_logs.delay(order_id, Brokers.BrokerNames.ANGELONE, client_id, message, "SELL", self.angelone_symbol, quantity, self.price, self.when_called, self.to_dict)

        except Exception as e:
            error(f"SELL order placement failed: {e}")
            pass


# DhanOrderManager
class CopyTradingDhanOrderManager:
    
    def __init__(self, user=None, dhan_symbol=None, quantity=None, order_type=None, price=None, stop_price=None, freeze_qty=None, when_called=None, to_dict=None, exch_seg=None, dhan_token=None):
        
        self.user = user
        self.dhan_symbol = dhan_symbol
        self.quantity = quantity
        self.order_type = order_type
        self.price = price
        self.stop_price = stop_price
        self.freeze_qty = freeze_qty
        self.when_called = when_called
        self.to_dict = to_dict
        self.exch_seg = exch_seg
        self.dhan_token = dhan_token


    def dhan_place_buy_order(self):

        try:

            client_id = self.user.get("client_id")
            access_token = self.user.get("access_token")
            
            dhan = dhanhq(client_id, access_token)
            
            if self.quantity >= 1:
            
                response = dhan.place_order(
                    security_id=self.dhan_token,          
                    exchange_segment=self.exch_seg,
                    transaction_type=dhan.BUY,
                    quantity=int(self.quantity),
                    order_type=self.order_type,
                    product_type=dhan.INTRA,
                    price=self.price
                )

                print(f"{response}")
                order_id = response.get('data', {}).get('orderId')
                message = response.get('data', {})

                if response.get('status') == "success":
                    broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "BUY", self.dhan_symbol, self.quantity, self.price, self.when_called, self.to_dict)
                else:
                    broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "BUY", self.dhan_symbol, self.quantity, self.price, self.when_called, self.to_dict)
                                    
            else:
                # quntity 0 then pass
                error(f"Quantity is {self.quantity}.")
                pass

        except Exception as e:
            error(f"Buy order placement failed: {e}")
            pass


    def dhan_place_sell_order(self):
        
        try:
                
            client_id = self.user.get("client_id")
            access_token = self.user.get("access_token")
            
            dhan = dhanhq(client_id, access_token)

            if self.quantity >= 1:
                
                response = dhan.place_order(
                    security_id=self.dhan_token,          
                    exchange_segment=self.exch_seg,
                    transaction_type=dhan.SELL,
                    quantity=self.quantity,
                    order_type=self.order_type,
                    product_type=dhan.INTRA,
                    price=self.price
                )

                success(f"{response}")
            
                order_id = response.get('data', {}).get('orderId')
                message = response.get('data', {})

                if response.get('status') == "success":
                    broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "SELL", self.dhan_symbol, self.quantity, self.price, self.when_called, self.to_dict)
                else:
                    broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "SELL", self.dhan_symbol, self.quantity, self.price, self.when_called, self.to_dict)
                                    
            else:
                # quntity 0 then pass
                error(f"Quantity is {self.quantity}.")
                pass

        except Exception as e:
            error(f"Sell order placement failed: {e}")



# Fyers order manager
class CopyTradingFyersOrderManager:
    
    def __init__(self, user=None, symbol=None, quantity=None, order_type=None, price=None, stop_price=None, freeze_qty=None, when_called=None, to_dict=None, signal=None, live_ltp=None):
        self.user = user
        self.symbol= symbol
        self.quantity = quantity
        self.order_type = order_type
        self.price = price
        self.stop_price =  stop_price
        self.freeze_qty  = freeze_qty
        self.when_called = when_called
        self.to_dict = when_called 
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

            # if order_type == "LIMIT":
            #     od=1

            # if order_type == "MARKET":
            #     od=2    

            # if order_type == "SL-M)":
            #     od=3 

            # if order_type == "SL-L":
            #     od=4    

            if self.quantity >= 1:

                data = {
                    "symbol": self.symbol,
                    "qty": int(self.quantity),
                    "type": 1,
                    "side": 1,  # 1 indicates a buy order
                    "productType": "INTRADAY",
                    "limitPrice": self.live_ltp,
                    "stopPrice": 0,
                    "validity": "DAY",
                    "disclosedQty": 0,
                    "offlineOrder": False,
                    "orderTag": "tag1",
                }

                print(data)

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
            sell_price = self.price

            # if order_type == "LIMIT":
            #     od=1

            # if order_type == "MARKET":
            #     od=2 
            #     # live_ltp = 0   
            #     sell_price = 0

            # if order_type == "SL-M":
            #     od=3 

            # if order_type == "SL-L":
            #     od=4    


            if self.quantity >= 1:
            
                data = {
                    "symbol": self.symbol,
                    "qty": self.quantity,
                    "type": 2,
                    "side": -1,  # 1 indicates a sell order
                    "productType": "INTRADAY",
                    "limitPrice": 0,
                    "stopPrice": self.stop_price,
                    "validity": "DAY",
                    "disclosedQty": 0,
                    "offlineOrder": False,
                    "orderTag": "tag1",
                }

                success("Executing single SELL orders.")
                client_orders_logs.delay(client_id,self.signal,self.symbol,int(self.quantity),self.live_ltp,self.when_called,self.to_dict)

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
                # quntity 0 then pass
                error(f"Quantity is {self.quantity}.")
                pass

        except Exception as e:
            error(f"SELL order placement failed: {e}")
            pass 

   