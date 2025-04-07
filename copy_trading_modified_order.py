import os
import json
import django
import logging

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')

# Initialize Django
django.setup()

# Import external libraries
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

# ModifiedBuyOrder
class ModifiedBuyOrder:

    def __init__(self, master_dhan_order_id=None, order_type=None, quantity=None, live_ltp=None, disclosed_quantity=None, trigger_price=None, validity=None, symbol=None):

        self.master_dhan_order_id = master_dhan_order_id
        self.order_type = order_type
        self.quantity = quantity
        self.live_ltp = live_ltp
        self.disclosed_quantity = disclosed_quantity
        self.trigger_price = trigger_price
        self.validity = validity
        self.symbol = symbol

    def modified_angleone_order(self, order, broker, client_id, order_id):
        pass

    def modified_dhan_order(self, order, broker, client_id, order_id):

        user_data = redis_client.get(f"demat_users_{client_id}")

        redis_client.set(f"{Brokers.BrokerNames.DHAN}_{self.symbol}_{client_id}", json.dumps({'quantity_to_sell': int(self.quantity)}))

        if user_data:
            user_data = json.loads(user_data.decode('utf-8'))
            client_id = user_data.get("client_id")
            access_token = user_data.get("access_token")

            dhan = dhanhq(client_id, access_token)
            response = dhan.place_order(
                dhanClientId=client_id,
                orderId=order_id,
                orderType=dhan.LIMIT,
                legName=self.quantity,
                quantity=self.quantity,
                price=self.live_ltp,
                disclosedQuantity=self.disclosed_quantity,
                triggerPrice=self.trigger_price,
                validity=dhan.DAY

            )
            print(response)
            cancel_order_logs.delay(order_id, broker, client_id, response)
        else:
            user_data = None
       
    def modified_fyers_order(self, order, broker, client_id, order_id):
       pass

    def _parse_order(self, order):
        """Helper function to parse order and return client_id and order_id."""
        parts = order.split('_')
        return parts[0], parts[1]    

    def modified_buy_broker_order(self):
        
        existing_data = redis_client.get(f"{SELL_TYPE}_{self.master_dhan_order_id}")
        if existing_data:
            
            # Parse the existing JSON data from Redis
            order_dict = json.loads(existing_data)
            
            # Dictionary to map broker names to cancel methods
            broker_cancel_methods = {
                Brokers.BrokerNames.ANGELONE: self.modified_angleone_order,
                Brokers.BrokerNames.DHAN: self.modified_dhan_order,
                Brokers.BrokerNames.FYERS: self.modified_fyers_order
            }

            # Loop through the order dictionary to process each broker's orders
            for broker, orders in order_dict.items():
                cancel_method = broker_cancel_methods.get(broker)
                
                if cancel_method:
                    for order in orders:
                        client_id, order_id = self._parse_order(order)
                        cancel_method(order, broker, client_id, order_id)
                else:
                    print(f"Unsupported broker: {broker}")
        else:
            print(f"No data found for {SELL_TYPE}_{self.master_dhan_order_id}")


# ModifiedSellOrder
class ModifiedSellOrder:

    def __init__(self, master_dhan_order_id=None, order_type=None, quantity=None, live_ltp=None, disclosed_quantity=None, trigger_price=None, validity=None, symbol=None):

        self.master_dhan_order_id = master_dhan_order_id
        self.order_type = order_type
        self.quantity = quantity
        self.live_ltp = live_ltp
        self.disclosed_quantity = disclosed_quantity
        self.trigger_price = trigger_price
        self.validity = validity
        self.symbol = symbol

    def modified_angleone_order(self, order, broker, client_id, order_id):
        pass

    def modified_dhan_order(self, order, broker, client_id, order_id):

        user_data = redis_client.get(f"demat_users_{client_id}")

        redis_client.set(f"{Brokers.BrokerNames.DHAN}_{self.symbol}_{client_id}", json.dumps({'quantity_to_sell': int(self.quantity)}))

        if user_data:
            user_data = json.loads(user_data.decode('utf-8'))
            client_id = user_data.get("client_id")
            access_token = user_data.get("access_token")

            dhan = dhanhq(client_id, access_token)
            response = dhan.place_order(
                dhanClientId=client_id,
                orderId=order_id,
                orderType=dhan.LIMIT,
                legName=self.quantity,
                quantity=self.quantity,
                price=self.live_ltp,
                disclosedQuantity=self.disclosed_quantity,
                triggerPrice=self.trigger_price,
                validity=dhan.DAY

            )
            print(response)
            cancel_order_logs.delay(order_id, broker, client_id, response)
        else:
            user_data = None
       
    def modified_fyers_order(self, order, broker, client_id, order_id):
       pass

    def _parse_order(self, order):
        """Helper function to parse order and return client_id and order_id."""
        parts = order.split('_')
        return parts[0], parts[1]    

    def modified_sell_broker_order(self):
        
        existing_data = redis_client.get(f"{SELL_TYPE}_{self.master_dhan_order_id}")
        if existing_data:
            
            # Parse the existing JSON data from Redis
            order_dict = json.loads(existing_data)
            
            # Dictionary to map broker names to cancel methods
            broker_cancel_methods = {
                Brokers.BrokerNames.ANGELONE: self.modified_angleone_order,
                Brokers.BrokerNames.DHAN: self.modified_dhan_order,
                Brokers.BrokerNames.FYERS: self.modified_fyers_order
            }

            # Loop through the order dictionary to process each broker's orders
            for broker, orders in order_dict.items():
                cancel_method = broker_cancel_methods.get(broker)
                
                if cancel_method:
                    for order in orders:
                        client_id, order_id = self._parse_order(order)
                        cancel_method(order, broker, client_id, order_id)
                else:
                    print(f"Unsupported broker: {broker}")
        else:
            print(f"No data found for {SELL_TYPE}_{self.master_dhan_order_id}")
