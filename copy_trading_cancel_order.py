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

from s2trade.apps.broker.models import Brokers

from s2trade.settings import redis_client
from s2trade.apps.strategy.tasks import cancel_order_logs

from copy_trading_buy_sell import BUY_TYPE, SELL_TYPE

# Custom function to log success in bold green
def success(message):
    logging.info('\033[1;32m%s\033[0m', message)

# Custom function to log error in bold red
def error(message):
    logging.error('\033[1;31m%s\033[0m', message)


# CancelBuyOrders
class CancelBuyOrders:

    def __init__(self, master_dhan_order_id=None, brokers_dict=None):
        self.master_dhan_order_id = master_dhan_order_id
        self.brokers_dict = brokers_dict

    def cancel_angleone_order(self, broker, client_id, order_id):
        user_data = redis_client.get(f"demat_users_{client_id}")
        if user_data:
            user_data = json.loads(user_data.decode('utf-8'))

            client_id = user_data.get("client_id")
            api_key = user_data.get("broker_credentials").get("api_key")
            totp_key = user_data.get("broker_credentials").get("totp_key")
            password = user_data.get("broker_credentials").get("password")

            totp = pyotp.TOTP(totp_key).now()
            smartApi = SmartConnect(api_key)
            smartApi.generateSession(client_id, password, totp)
            # data = {"orderid":order_id, "variety":"NORMAL",}
            response = smartApi.cancelOrder(order_id, "NORMAL")
            print(response)
            cancel_order_logs.delay(order_id, broker, client_id, response)

        else:
            user_data = None
         

    def cancel_dhan_order(self, broker, client_id, order_id):
        # data = json.loads(redis_client.get(f"{Brokers.BrokerNames.DHAN}_{dhan_symbol}_{client_id}")) if redis_client.get(f"{Brokers.BrokerNames.DHAN}_{dhan_symbol}_{client_id}") else None

        user_data = redis_client.get(f"demat_users_{client_id}")
        if user_data:
            user_data = json.loads(user_data.decode('utf-8'))
            client_id = user_data.get("client_id")
            access_token = user_data.get("access_token")
            symbol = self.brokers_dict.get(Brokers.BrokerNames.DHAN).get("symbol")
            
            redis_client.delete(f"{Brokers.BrokerNames.DHAN}_{symbol}_{client_id}")

            dhan = dhanhq(client_id, access_token)
            response = dhan.cancel_order(order_id)
            print(response)
            cancel_order_logs.delay(order_id, broker, client_id, response)
        else:
            user_data = None
       
    def cancel_fyers_order(self, broker, client_id, order_id):
        prefix_client_id, _ = client_id.split('-')  # We only care about the prefix
        user_data = redis_client.get(f"demat_users_{prefix_client_id}")
        if user_data:
            user_data = json.loads(user_data.decode('utf-8'))

            client_id = user_data.get("client_id")
            access_token = user_data.get("access_token")

            fyers = fyersModel.FyersModel(client_id=client_id, is_async=False, token=access_token, log_path="")

            data = {"id":order_id}

            response = fyers.cancel_order(data=data)
            print(response)
            cancel_order_logs.delay(order_id, broker, client_id, response)
        else:
            user_data = None
       
    def _parse_order(self, order):
        """Helper function to parse order and return client_id and order_id."""
        parts = order.split('_')
        return parts[0], parts[1]

    def cancel_buy_broker_order(self):
        existing_data = redis_client.get(f"{BUY_TYPE}_{self.master_dhan_order_id}")

        if existing_data:
            # Parse the existing JSON data from Redis
            order_dict = json.loads(existing_data)
            
            # Dictionary to map broker names to cancel methods
            broker_cancel_methods = {
                Brokers.BrokerNames.ANGELONE: self.cancel_angleone_order,
                Brokers.BrokerNames.DHAN: self.cancel_dhan_order,
                Brokers.BrokerNames.FYERS: self.cancel_fyers_order
            }

            # Loop through the order dictionary to process each broker's orders
            for broker, orders in order_dict.items():
                cancel_method = broker_cancel_methods.get(broker)
                
                if cancel_method:
                    for order in orders:
                        client_id, order_id = self._parse_order(order)
                        cancel_method(broker, client_id, order_id)
                else:
                    print(f"Unsupported broker: {broker}")

            redis_client.delete(f"{BUY_TYPE}_{self.master_dhan_order_id}")
            print(f"Deleted key: {BUY_TYPE}_{self.master_dhan_order_id}")
        else:
            print(f"No data found for {BUY_TYPE}_{self.master_dhan_order_id}")

# CancelSellOrders
class CancelSellOrders:

    def __init__(self, master_dhan_order_id=None, order_type=None):

        self.master_dhan_order_id = master_dhan_order_id
        self.order_type = order_type

    def cancel_angleone_order(self, broker, client_id, order_id):
        user_data = redis_client.get(f"demat_users_{client_id}")
        if user_data:
            user_data = json.loads(user_data.decode('utf-8'))

            client_id = user_data.get("client_id")
            api_key = user_data.get("broker_credentials").get("api_key")
            totp_key = user_data.get("broker_credentials").get("totp_key")
            password = user_data.get("broker_credentials").get("password")

            totp = pyotp.TOTP(totp_key).now()
            smartApi = SmartConnect(api_key)
            smartApi.generateSession(client_id, password, totp)
            # data = {"orderid":order_id, "variety":"NORMAL",}
            response = smartApi.cancelOrder(order_id, "NORMAL")
            print(response)
            cancel_order_logs.delay(order_id, broker, client_id, response)

        else:
            user_data = None
         

    def cancel_dhan_order(self, broker, client_id, order_id):
        user_data = redis_client.get(f"demat_users_{client_id}")
        if user_data:
            user_data = json.loads(user_data.decode('utf-8'))
            client_id = user_data.get("client_id")
            access_token = user_data.get("access_token")

            dhan = dhanhq(client_id, access_token)
            response = dhan.cancel_order(order_id)
            print(response)
            cancel_order_logs.delay(order_id, broker, client_id, response)
        else:
            user_data = None
       
    def cancel_fyers_order(self, broker, client_id, order_id):
        prefix_client_id, _ = client_id.split('-')  # We only care about the prefix
        user_data = redis_client.get(f"demat_users_{prefix_client_id}")
        if user_data:
            user_data = json.loads(user_data.decode('utf-8'))

            client_id = user_data.get("client_id")
            access_token = user_data.get("access_token")

            fyers = fyersModel.FyersModel(client_id=client_id, is_async=False, token=access_token, log_path="")

            data = {"id":order_id}

            response = fyers.cancel_order(data=data)
            print(response)
            cancel_order_logs.delay(order_id, broker, client_id, response)
        else:
            user_data = None
        
    def _parse_order(self, order):
        """Helper function to parse order and return client_id and order_id."""
        parts = order.split('_')
        return parts[0], parts[1]

    def cancel_sell_broker_order(self):
        existing_data = redis_client.get(f"{SELL_TYPE}_{self.master_dhan_order_id}")
        print("self.master_dhan_order_id:::")
        print(self.master_dhan_order_id)
        print("existing_data:::")
        print(existing_data)
        if existing_data:
            
            # Parse the existing JSON data from Redis
            order_dict = json.loads(existing_data)
            
            # Dictionary to map broker names to cancel methods
            broker_cancel_methods = {
                Brokers.BrokerNames.ANGELONE: self.cancel_angleone_order,
                Brokers.BrokerNames.DHAN: self.cancel_dhan_order,
                Brokers.BrokerNames.FYERS: self.cancel_fyers_order
            }

            # Loop through the order dictionary to process each broker's orders
            for broker, orders in order_dict.items():
                cancel_method = broker_cancel_methods.get(broker)
                
                if cancel_method:
                    for order in orders:
                        client_id, order_id = self._parse_order(order)
                        cancel_method(broker, client_id, order_id)
                else:
                    print(f"Unsupported broker: {broker}")
            if not self.order_type == "SL":
                redis_client.delete(f"{SELL_TYPE}_{self.master_dhan_order_id}")
                print(f"Deleted key: {SELL_TYPE}_{self.master_dhan_order_id}")
        else:
            print(f"No data found for {SELL_TYPE}_{self.master_dhan_order_id}")

# cancel_orders = CancelOrders(9803283304882)
# cancel_orders.cancel_broker_order()
