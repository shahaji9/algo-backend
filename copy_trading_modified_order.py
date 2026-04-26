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
from s2trade.apps.strategy.tasks import copy_trading_logs

# Custom function to log success in bold green
def success(message):
    logging.info('\033[1;32m%s\033[0m', message)

# Custom function to log error in bold red
def error(message):
    logging.error('\033[1;31m%s\033[0m', message)

# ModifiedBuyOrder


# ModifyBuyOrders
class ModifyBuyOrders:

    def __init__(self, master_dhan_order_id=None, brokers_dict=None,price = None):
        self.master_dhan_order_id = master_dhan_order_id
        self.brokers_dict = brokers_dict
        self.price = price
    def calculate_quantity(self, client_id, indice, entry_price, symbol):

        list_symbol = symbol.split(":")
        exchange = list_symbol[0]
        
        # Fetch and decode data for demat users
        demat_data = json.loads(redis_client.get(f"demat_users_{client_id}").decode('utf-8'))
        available_funds = float(demat_data.get("fund", 0))
        used_percentage = float(demat_data.get("used_percentage", 100))  # Default to 100 if not found

        # Calculate capital to use based on available funds and the used percentage
        capital_to_invest = (available_funds * (used_percentage / 100))

        # Fetch and decode data for dhan indices
        dhan_indices_data = json.loads(redis_client.get(f"dhan_indice_{indice}").decode('utf-8'))
        lot_size = dhan_indices_data.get("lot_size")
       
        quantity_to_buy = (capital_to_invest // (entry_price * lot_size)) * lot_size

        if exchange == "MCX":
            user_quantity = quantity_to_buy // lot_size
            quantity_to_buy = user_quantity

        if quantity_to_buy <= 0:
            quantity_to_buy = 0
        print("entry_price::::::::::::::")
        print(entry_price) 
        print("lot_size:::::::::::::::::")
        print(lot_size)   
        print("available_funds::::::::::::")
        print(available_funds)   
        print("used_percentage::::::::::::::::")
        print(used_percentage)     
        print("capital_to_invest:::::::::::::")
        print(capital_to_invest)    
        print("quantity_to_buy::::::::::::::::::::")
        print(quantity_to_buy)
        return quantity_to_buy    
         
    
    def modify_dhan_order(self, broker, client_id, order_id):
        # data = json.loads(redis_client.get(f"{Brokers.BrokerNames.DHAN}_{dhan_symbol}_{client_id}")) if redis_client.get(f"{Brokers.BrokerNames.DHAN}_{dhan_symbol}_{client_id}") else None
        
        user_data = redis_client.get(f"demat_users_{client_id}")
        if user_data:
            user_data = json.loads(user_data.decode('utf-8'))
            client_id = user_data.get("client_id")
            access_token = user_data.get("access_token")
            indice = self.brokers_dict.get(Brokers.BrokerNames.FYERS).get("exch_seg")
            
            symbol = self.brokers_dict.get(Brokers.BrokerNames.DHAN).get("symbol")
            quantity_to_buy = self.calculate_quantity(client_id, indice, self.price, symbol) 
            # redis_client.set(f"{Brokers.BrokerNames.DHAN}_{symbol}_{client_id}", json.dumps({'quantity_to_sell': int(quantity_to_buy)}))
            
            order_type = "LIMIT"
            leg_name = "NA"
            payload = {
                        "dhanClientId": client_id,
                        "orderId": order_id,
                        "orderType": order_type,
                        "legName": leg_name,
                        "quantity": quantity_to_buy,
                        "price": self.price,
                        "disclosedQuantity": quantity_to_buy,
                        "triggerPrice": self.price,
                        "validity": "DAY"
                        }
            print("payload:::")
            print(payload)
            dhan = dhanhq(client_id, access_token)
            response = dhan.modify_order(order_id, order_type, leg_name, quantity_to_buy, self.price, self.price, quantity_to_buy, "DAY")
           
            print(response)
            copy_trading_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, "Modified Buy Pending Order.", "BUY", symbol, quantity_to_buy, self.price, "BUY", payload)
            

        else:
            user_data = None
       
    
    def _parse_order(self, order):
        """Helper function to parse order and return client_id and order_id."""
        parts = order.split('_')
        return parts[0], parts[1]

    def modify_buy_broker_order(self):
        existing_data = redis_client.get(f"{BUY_TYPE}_{self.master_dhan_order_id}")

        if existing_data:
            # Parse the existing JSON data from Redis
            order_dict = json.loads(existing_data)
            
            # Dictionary to map broker names to modify methods
            broker_modify_methods = {
                Brokers.BrokerNames.DHAN: self.modify_dhan_order,
            }

            # Loop through the order dictionary to process each broker's orders
            for broker, orders in order_dict.items():
                modify_method = broker_modify_methods.get(broker)
                
                if modify_method:
                    for order in orders:
                        client_id, order_id = self._parse_order(order)
                        print("OrderId for modification:::")
                        print(order_id)
                        modify_method(broker, client_id, order_id)
                else:
                    print(f"Unsupported broker: {broker}")

            # redis_client.delete(f"{BUY_TYPE}_{self.master_dhan_order_id}")
            # print(f"Deleted key: {BUY_TYPE}_{self.master_dhan_order_id}")
        else:
            print(f"No data found for {BUY_TYPE}_{self.master_dhan_order_id}")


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
        if not user_data:
            logging.warning(f"No demat record for client_id={client_id}; skipping modify.")
            return

        # Refresh per-symbol qty cache only after we know the demat exists,
        # otherwise we leave orphan keys for accounts that were removed.
        redis_client.set(
            f"{Brokers.BrokerNames.DHAN}_{self.symbol}_{client_id}",
            json.dumps({'quantity_to_sell': int(self.quantity)}),
        )

        user_data = json.loads(user_data.decode('utf-8'))
        client_id = user_data.get("client_id")
        access_token = user_data.get("access_token")

        if self.order_type == "LMT":
            order_type = "LIMIT"
            leg_name = "TARGET_LEG"
        elif self.order_type == "SL":
            order_type = "STOP_LOSS"
            leg_name = "NA"
        else:
            logging.warning(f"Unsupported order_type for modify: {self.order_type}; skipping.")
            return

        quantity_to_sell = 0
        data = json.loads(redis_client.get(f"{Brokers.BrokerNames.DHAN}_{self.symbol}_{client_id}")) if redis_client.get(f"{Brokers.BrokerNames.DHAN}_{self.symbol}_{client_id}") else None
        if data:
            quantity_to_sell = data.get("quantity_to_sell", 0)

        payload = {
            "dhanClientId": client_id,
            "orderId": order_id,
            "orderType": order_type,
            "legName": leg_name,
            "quantity": quantity_to_sell,
            "price": self.live_ltp,
            "disclosedQuantity": quantity_to_sell,
            "triggerPrice": float(self.live_ltp + 0.5),
            "validity": "DAY",
        }
        print("payload:::", payload)
        dhan = dhanhq(client_id, access_token)
        response = dhan.modify_order(order_id, order_type, leg_name, quantity_to_sell, self.live_ltp, float(self.live_ltp + 0.5), 0, "DAY")
        print("response::", response)
        copy_trading_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, "Modified Sell Pending Order.", "SELL", self.symbol, quantity_to_sell, self.live_ltp, "SELL", payload)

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
            
            # Dictionary to map broker names to modify methods
            broker_modify_methods = {
                Brokers.BrokerNames.ANGELONE: self.modified_angleone_order,
                Brokers.BrokerNames.DHAN: self.modified_dhan_order,
                Brokers.BrokerNames.FYERS: self.modified_fyers_order
            }

            # Loop through the order dictionary to process each broker's orders
            for broker, orders in order_dict.items():
                modify_method = broker_modify_methods.get(broker)
                
                if modify_method:
                    for order in orders:
                        client_id, order_id = self._parse_order(order)
                        modify_method(order, broker, client_id, order_id)
                else:
                    print(f"Unsupported broker: {broker}")
        else:
            print(f"No data found for {SELL_TYPE}_{self.master_dhan_order_id}")
