import os
import math
import json
import django
from concurrent.futures import ThreadPoolExecutor

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')

# Initialize Django
django.setup()

# Import settings and client after Django setup
from s2trade.settings import redis_client

# Import the order manager classes after Django setup
from angelone_buy_sell import AngeloneOrderManager
from fyers_buy_sell import FyersOrderManager
from dhan_buy_sell import DhanOrderManager

# Import Django models last
from s2trade.apps.broker.models import Brokers, UserDematAccount


# BrokerOrderProcessor
class BrokerOrderProcessor:
      
    def __init__(self, max_workers=10, symbol=None, quantity=None, order_type=None, live_ltp=None, stop_price=None, freeze_qty=None, when_called=None, to_dict=None, signal=None, broker_json=None, _lot_size=None):

        self.max_workers = max_workers
        
        self.angelone = AngeloneOrderManager()   
        self.dhan = DhanOrderManager()   
        self.fyers = FyersOrderManager()    

        self.symbol = symbol
        self.quantity = quantity
        self.order_type = order_type
        self.live_ltp = live_ltp
        self.stop_price = stop_price
        self.freeze_qty = freeze_qty
        self.when_called = when_called
        self.to_dict = to_dict
        self.signal = signal
        self.broker_json = broker_json
        self._lot_size = _lot_size


    def update_quantity(symbol, new_quantity, data):
        for item in data:
            if item['symbol'] == symbol:
                item['current_quantity'] = new_quantity
                return item
        return None 

    # BUY ORDER
    def place_buy_orders(self):
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            users = []
           
            # Loop through all Redis keys to fetch user data
            for redis_key in redis_client.keys("demat_users_*"):
                user_data = redis_client.get(redis_key)
                
                if user_data:
                    # Parse the JSON data for each user
                    user_data = json.loads(user_data)
                    
                    # Check the conditions for each user
                    if user_data.get("is_logged_in") and not user_data.get("trading_disabled"):
                        
                        users.append(user_data)
            
            if users:
                for user in users:
                    
                    if not user.get("strategies") == []:
                        
                        if user.get("broker_name") == Brokers.BrokerNames.ANGELONE:

                            print("*"*100)
                            print("ANGELONE execute")

                            angelone_symbol = self.broker_json.get(Brokers.BrokerNames.ANGELONE).get("symbol")
                            angelone_token = self.broker_json.get(Brokers.BrokerNames.ANGELONE).get("token")
                            exch_seg = self.broker_json.get(Brokers.BrokerNames.ANGELONE).get("exch_seg")
                            
                            exch_seg = self.broker_json.get(Brokers.BrokerNames.ANGELONE).get("exch_seg")
                            
                            strategy = user.get("strategies")
                            matching_strategy = [s for s in strategy if s["symbol"] == self.symbol]
                            if not matching_strategy == []:
                                user_quantity = matching_strategy[0].get("quantity")

                                self.angelone.user = user
                                self.angelone.angelone_symbol = angelone_symbol
                                self.angelone.quantity = user_quantity
                                self.angelone.order_type = self.order_type
                                self.angelone.live_ltp = self.live_ltp
                                self.angelone.stop_price = self.stop_price
                                self.angelone.freeze_qty = self.freeze_qty
                                self.angelone.when_called = self.when_called
                                self.angelone.to_dict = self.to_dict
                                self.angelone.exch_seg = exch_seg
                                self.angelone.signal = self.signal
                                self.angelone.angelone_token = angelone_token

                                executor.submit(self.angelone.angelone_place_buy_order())
                            else:
                                pass    
                   
                        if user.get("broker_name") == Brokers.BrokerNames.DHAN:

                            print("*"*100)
                            print("DHAN execute")

                            dhan_symbol = self.broker_json.get(Brokers.BrokerNames.DHAN).get("symbol")
                            dhan_token = self.broker_json.get(Brokers.BrokerNames.DHAN).get("token")
                            exch_seg = self.broker_json.get(Brokers.BrokerNames.DHAN).get("exch_seg")
                           
                            strategy = user.get("strategies")
                            matching_strategy = [s for s in strategy if s["symbol"] == self.symbol]
                            if not matching_strategy == []:
                                user_quantity = matching_strategy[0].get("quantity")
                          

                                self.dhan.user = user
                                self.dhan.dhan_symbol = dhan_symbol
                                self.dhan.quantity = user_quantity
                                self.dhan.order_type = self.order_type
                                self.dhan.live_ltp = self.live_ltp
                                self.dhan.stop_price = self.stop_price
                                self.dhan.freeze_qty = self.freeze_qty
                                self.dhan.when_called = self.when_called
                                self.dhan.to_dict = self.to_dict
                                self.dhan.exch_seg = exch_seg
                                self.dhan.dhan_token = dhan_token

                                executor.submit(self.dhan.dhan_place_buy_order())
                            else:
                                pass    

                        if user.get("broker_name") == Brokers.BrokerNames.FYERS:

                            print("*"*100)
                            print("FYERS execute")
                            print(user)
                            strategy = user.get("strategies")
                            print("strategy:::::::")
                            print(strategy)
                            matching_strategy = [s for s in strategy if s["symbol"] == self.symbol]
                            print("matching_strategy:::")
                            print(matching_strategy)
                            if not matching_strategy == []:
                                user_quantity = matching_strategy[0].get("quantity")
                            
                                self.fyers.user = user
                                self.fyers.symbol = self.symbol
                                self.fyers.quantity = user_quantity
                                self.fyers.order_type = self.order_type
                                self.fyers.live_ltp = self.live_ltp
                                self.fyers.stop_price = self.stop_price
                                self.fyers.freeze_qty = self.freeze_qty
                                self.fyers.when_called = self.when_called
                                self.fyers.to_dict = self.to_dict
                                self.fyers.signal = self.signal
                                
                                executor.submit(self.fyers.fyers_place_buy_orders())
                            else:
                                pass    

                        else:
                            pass
            else:
                pass            

    # SELL ORDER
    def place_sell_orders(self):

        def update_quantity(symbol, new_quantity, data):
            
            for item in data:
                if item['symbol'] == symbol:
                    item['current_quantity'] = new_quantity  # Update the current_quantity
            return data

        def update_strategy_and_calculate(user_quantity, lot_size, symbol, user):
    
            # Calculate book50_quantity
            book50_quantity = (math.ceil(int(user_quantity * 0.5) / lot_size)) * lot_size
            
            # Split symbol to get exchange information
            list_symbol = symbol.split(":")
            exchange = list_symbol[0]

            # If it's an MCX exchange, adjust book50_quantity
            if "MCX" in exchange:
                book50_quantity = book50_quantity / lot_size

            # Calculate remaining quantity after book50_quantity
            remain_50_quantity = user_quantity - book50_quantity
            
            # Retrieve the user's client_id and Demat account
            client_id = user.get("client_id")
            user_d = UserDematAccount.objects.filter(client_id=client_id).first()
          
            # Retrieve strategies data
            strategy_data = user_d.strategies
        
            updated_item = update_quantity(symbol, remain_50_quantity, strategy_data)
            
            # Save updated strategy data back to the user
            user_d.strategies = updated_item  
            user_d.save()
            return book50_quantity  

        def update_strategy_full_exit(current_quantity, symbol, user):
            
            lot_size_full = int(current_quantity)
            quantity = int(current_quantity) - int(current_quantity)

            client_id = user.get("client_id")
            user_d = UserDematAccount.objects.filter(client_id=client_id).first()
          
            # Retrieve strategies data
            strategy_data = user_d.strategies
        
            updated_item = update_quantity(symbol, quantity, strategy_data)
            
            # Save updated strategy data back to the user
            user_d.strategies = updated_item  # This should work if strategies is a JSONField
            user_d.save()

            return lot_size_full
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            users = []
            # self.max_workers = max_workers
            
            # Loop through all Redis keys to fetch user data
            for redis_key in redis_client.keys("demat_users_*"):
                user_data = redis_client.get(redis_key)
                
                if user_data:
                    # Parse the JSON data for each user
                    user_data = json.loads(user_data)
                    
                    # Check the conditions for each user
                    if user_data.get("is_logged_in") and not user_data.get("trading_disabled"):
                        
                        users.append(user_data)
            
            if users:
                for user in users:
                    if not user.get("strategies") == []:

                        if user.get("broker_name") == Brokers.BrokerNames.ANGELONE:

                            angelone_symbol = self.broker_json.get(Brokers.BrokerNames.ANGELONE).get("symbol")
                            angelone_token = self.broker_json.get(Brokers.BrokerNames.ANGELONE).get("token")
                            exch_seg = self.broker_json.get(Brokers.BrokerNames.ANGELONE).get("exch_seg")

                            strategy = user.get("strategies")

                            matching_strategy = [s for s in strategy if s["symbol"] == self.symbol]
                            if not matching_strategy == []:
                            
                                user_quantity = matching_strategy[0].get("quantity")
                                current_quantity = matching_strategy[0].get("current_quantity")


                                if self.when_called == "BOOK_50":
                                    remain_quntity = update_strategy_and_calculate(user_quantity, self._lot_size, self.symbol, user)

                                if self.when_called == "FULL_EXIT" or self.when_called == "SL_FIRST" or self.when_called == "SL_SECOND":
                                    remain_quntity = update_strategy_full_exit(current_quantity, self.symbol, user)
                                
                                self.angelone.user = user
                                self.angelone.angelone_symbol = angelone_symbol
                                self.angelone.quantity = remain_quntity
                                self.angelone.order_type = self.order_type
                                self.angelone.live_ltp = self.live_ltp
                                self.angelone.stop_price = self.stop_price
                                self.angelone.freeze_qty = self.freeze_qty
                                self.angelone.when_called = self.when_called
                                self.angelone.to_dict = self.to_dict
                                self.angelone.signal = self.signal
                                self.angelone.exch_seg = exch_seg
                                self.angelone.angelone_token = angelone_token

                                executor.submit(self.angelone.angelone_place_sell_order())
                            else:
                                pass    

                        elif user.get("broker_name") == Brokers.BrokerNames.DHAN:

                            dhan_symbol = self.broker_json.get(Brokers.BrokerNames.DHAN).get("symbol")
                            dhan_token = self.broker_json.get(Brokers.BrokerNames.DHAN).get("token")
                            exch_seg = self.broker_json.get(Brokers.BrokerNames.DHAN).get("exch_seg")

                            strategy = user.get("strategies")

                            matching_strategy = [s for s in strategy if s["symbol"] == self.symbol]
                            if not matching_strategy == []:
                            
                                user_quantity = matching_strategy[0].get("quantity")
                                current_quantity = matching_strategy[0].get("current_quantity")


                                if self.when_called == "BOOK_50":
                                    remain_quntity = update_strategy_and_calculate(user_quantity, self._lot_size, self.symbol, user)

                                if self.when_called == "FULL_EXIT" or self.when_called == "SL_FIRST" or self.when_called == "SL_SECOND":
                                    remain_quntity = update_strategy_full_exit(current_quantity, self.symbol, user)

                                self.dhan.user = user
                                self.dhan.dhan_symbol = dhan_symbol
                                self.dhan.quantity = remain_quntity
                                self.dhan.order_type = self.order_type
                                self.dhan.live_ltp = self.live_ltp
                                self.dhan.stop_price = self.stop_price
                                self.dhan.freeze_qty = self.freeze_qty
                                self.dhan.when_called = self.when_called
                                self.dhan.to_dict = self.to_dict
                                self.dhan.exch_seg = exch_seg
                                self.dhan.dhan_token = dhan_token

                                executor.submit(self.dhan.dhan_place_sell_order())
                            else:
                                pass    

                        elif user.get("broker_name") == Brokers.BrokerNames.FYERS:
                            
                            strategy = user.get("strategies")
                            matching_strategy = [s for s in strategy if s["symbol"] == self.symbol]
                            if not matching_strategy == []:
                            
                                user_quantity = matching_strategy[0].get("quantity")
                                current_quantity = matching_strategy[0].get("current_quantity")


                                if self.when_called == "BOOK_50":
                                    remain_quntity = update_strategy_and_calculate(user_quantity, self._lot_size, self.symbol, user)   

                                if self.when_called == "FULL_EXIT" or self.when_called == "SL_FIRST" or self.when_called == "SL_SECOND":
                                    remain_quntity = update_strategy_full_exit(current_quantity, self.symbol, user)

                                self.fyers.user = user
                                self.fyers.symbol = self.symbol
                                self.fyers.quantity = remain_quntity
                                self.fyers.order_type = self.order_type
                                self.fyers.live_ltp = self.live_ltp
                                self.fyers.stop_price = self.stop_price
                                self.fyers.freeze_qty = self.freeze_qty
                                self.fyers.when_called = self.when_called
                                self.fyers.to_dict = self.to_dict
                                self.fyers.signal = self.signal

                                executor.submit(self.fyers.fyers_place_sell_orders())
                            else:
                                pass    
                        
                        else:
                            pass
            else:
                pass
