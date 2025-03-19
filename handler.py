import os
import json
import django

from concurrent.futures import ThreadPoolExecutor

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')
# Initialize Django
django.setup()

from s2trade.settings import redis_client
from angelone_buy_sell import AngeloneOrderManager
from fyers_buy_sell import FyersOrderManager
from dhan_buy_sell import DhanOrderManager

from s2trade.apps.broker.models import Brokers


# BrokerOrderProcessor
class BrokerOrderProcessor:

    def __init__(self,  max_workers=10):

        # self.users = []
        self.max_workers = max_workers
        
        # Loop through all Redis keys to fetch user data
        # for redis_key in redis_client.keys("demat_users_*"):
        #     user_data = redis_client.get(redis_key)
            
        #     if user_data:
        #         # Parse the JSON data for each user
        #         user_data = json.loads(user_data)
                
        #         # Check the conditions for each user
        #         if user_data.get("is_logged_in") and not user_data.get("trading_disabled"):
                    
        #             self.users.append(user_data)
        
        # if not self.users:
        #     print("Users not found")
        # print("*"*50)    
        # print(self.users)
        # print("@"*50)
        # create objects
        self.angelone = AngeloneOrderManager()   
        self.dhan = DhanOrderManager()   
        self.fyers = FyersOrderManager()    
         

    # place_buy_orders handler
    def place_buy_orders(self, symbol, quantity, order_type, price, stop_price, freeze_qty, when_called, to_dict, signal, broker_json):
        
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

                            print("*"*100)
                            print("ANGELONE execute")

                            angelone_symbol = broker_json.get(Brokers.BrokerNames.ANGELONE).get("symbol")
                            angelone_token = broker_json.get(Brokers.BrokerNames.ANGELONE).get("token")
                            exch_seg = broker_json.get(Brokers.BrokerNames.ANGELONE).get("exch_seg")
                            
                            exch_seg = broker_json.get(Brokers.BrokerNames.ANGELONE).get("exch_seg")
                            
                            strategy = user.get("strategies")

                            matching_strategy = [s for s in strategy if s["symbol"] == symbol]
                            user_quantity = matching_strategy[0].get("quantity")
                        
                            executor.submit(self.angelone.angelone_place_buy_order(user, angelone_symbol, user_quantity, order_type, price, stop_price, freeze_qty, when_called, to_dict, exch_seg, signal, angelone_token))
                            
                        if user.get("broker_name") == Brokers.BrokerNames.DHAN:

                            print("*"*100)
                            print("DHAN execute")

                            dhan_symbol = broker_json.get(Brokers.BrokerNames.DHAN).get("symbol")
                            dhan_token = broker_json.get(Brokers.BrokerNames.DHAN).get("token")
                            exch_seg = broker_json.get(Brokers.BrokerNames.DHAN).get("exch_seg")
                            print(user)    
                            strategy = user.get("strategies")
                            print(strategy)
                            matching_strategy = [s for s in strategy if s["symbol"] == symbol]
                            user_quantity = matching_strategy[0].get("quantity")

                            executor.submit(self.dhan.dhan_place_buy_order(user,dhan_symbol, user_quantity, order_type, price, stop_price, freeze_qty, when_called, to_dict, exch_seg, dhan_token))

                        if user.get("broker_name") == Brokers.BrokerNames.FYERS:

                            print("*"*100)
                            print("FYERS execute")

                            strategy = user.get("strategies")
                            print(strategy)
                            matching_strategy = [s for s in strategy if s["symbol"] == symbol]
                            user_quantity = matching_strategy[0].get("quantity")

                            live_ltp = price
                            executor.submit(self.fyers.fyers_place_buy_orders(user,symbol, user_quantity, order_type, price, stop_price, freeze_qty, when_called, to_dict, signal, live_ltp))

                        else:
                            pass
            else:
                            pass            

    # place_sell_orders handler
    def place_sell_orders(self, symbol, quantity, order_type, live_ltp, stop_price, freeze_qty, when_called, to_dict, signal, broker_json):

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

                            angelone_symbol = broker_json.get(Brokers.BrokerNames.ANGELONE).get("symbol")
                            angelone_token = broker_json.get(Brokers.BrokerNames.ANGELONE).get("token")
                            exch_seg = broker_json.get(Brokers.BrokerNames.ANGELONE).get("exch_seg")

                            strategy = user.get("strategies")

                            matching_strategy = [s for s in strategy if s["symbol"] == symbol]
                            user_quantity = matching_strategy[0].get("quantity")


                            executor.submit(self.angelone.angelone_place_sell_order(user,angelone_symbol, user_quantity, order_type, live_ltp, stop_price, freeze_qty, when_called, to_dict, signal, exch_seg, angelone_token))

                        elif user.get("broker_name") == Brokers.BrokerNames.DHAN:

                            dhan_symbol = broker_json.get(Brokers.BrokerNames.DHAN).get("symbol")
                            dhan_token = broker_json.get(Brokers.BrokerNames.DHAN).get("token")
                            exch_seg = broker_json.get(Brokers.BrokerNames.DHAN).get("exch_seg")

                            strategy = user.get("strategies")

                            matching_strategy = [s for s in strategy if s["symbol"] == symbol]
                            user_quantity = matching_strategy[0].get("quantity")

                            executor.submit(self.dhan.dhan_place_sell_order(user,dhan_symbol, user_quantity, order_type, live_ltp, stop_price, freeze_qty, when_called, to_dict, signal, exch_seg, dhan_token))

                        elif user.get("broker_name") == Brokers.BrokerNames.FYERS:
                            
                            strategy = user.get("strategies")
                            matching_strategy = [s for s in strategy if s["symbol"] == symbol]
                            user_quantity = matching_strategy[0].get("quantity")
                        
                            executor.submit(self.fyers.fyers_place_sell_orders(user,symbol, user_quantity, order_type, live_ltp, stop_price, freeze_qty, when_called, to_dict, signal))

                        else:
                            pass
            else:
                pass
