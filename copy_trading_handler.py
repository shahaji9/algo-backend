import os
import django

from concurrent.futures import ThreadPoolExecutor

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')
# Initialize Django
django.setup()


from copy_trading_buy_sell import CopyTradingDhanOrderManager, CopyTradingAngeloneOrderManager, CopyTradingFyersOrderManager
from s2trade.apps.broker.models import Brokers


# BrokerOrderProcessor
class CopyTradingBrokerOrderProcessor:

    def __init__(self, max_workers=10):

        self.max_workers = max_workers
        
        # create objects
        self.angelone = CopyTradingAngeloneOrderManager()   
        self.dhan = CopyTradingDhanOrderManager()   
        self.fyers = CopyTradingFyersOrderManager()    
         

    # place_buy_orders handler
    def place_buy_orders(self, users, quantity, order_type, price, stop_price, freeze_qty, when_called, to_dict, signal, broker_json, lot_size=None):
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
           
            for user in users:
                if not user.get("trading_disabled"):
                    if user.get("broker_name") == Brokers.BrokerNames.ANGELONE:

                        print("*"*100)
                        print("ANGELONE execute")
                    
                        angelone_symbol = broker_json.get(Brokers.BrokerNames.ANGELONE).get("symbol")
                        angelone_token = broker_json.get(Brokers.BrokerNames.ANGELONE).get("token")
                        exch_seg = broker_json.get(Brokers.BrokerNames.ANGELONE).get("exch_seg")
                        lotsize = broker_json.get(Brokers.BrokerNames.ANGELONE).get("lotsize")

                        if order_type == "LMT":
                            ord_type = "LIMIT"
                        
                        if order_type == "MKT":
                            ord_type = "MARKET"

                        if order_type == "SL-M":
                            ord_type = "STOPLOSS_MARKET"
                            
                        if order_type == "SL":
                            ord_type = "STOPLOSS_LIMIT"

                        self.angelone.user = user
                        self.angelone.angelone_symbol = angelone_symbol
                        self.angelone.quantity = quantity
                        self.angelone.order_type = ord_type
                        self.angelone.price = price
                        self.angelone.stop_price = stop_price
                        self.angelone.freeze_qty = freeze_qty
                        self.angelone.when_called = when_called
                        self.angelone.to_dict = to_dict
                        self.angelone.exch_seg = exch_seg
                        self.angelone.signal = signal
                        self.angelone.angelone_token = angelone_token
                        self.angelone.lotsize = lotsize

                        executor.submit(self.angelone.angelone_place_buy_order())
                    
                    if user.get("broker_name") == Brokers.BrokerNames.DHAN:

                        print("*"*100)
                        print("DHAN execute")

                        dhan_symbol = broker_json.get(Brokers.BrokerNames.DHAN).get("symbol")
                        dhan_token = broker_json.get(Brokers.BrokerNames.DHAN).get("token")
                        exch_seg = broker_json.get(Brokers.BrokerNames.DHAN).get("exch_seg")


                        self.dhan.user = user
                        self.dhan.dhan_symbol = dhan_symbol
                        self.dhan.quantity = quantity
                        self.dhan.order_type = order_type
                        self.dhan.price = price
                        self.dhan.stop_price = stop_price
                        self.dhan.freeze_qty = freeze_qty
                        self.dhan.when_called = when_called
                        self.dhan.to_dict = to_dict
                        self.dhan.exch_seg = exch_seg
                        self.dhan.dhan_token = dhan_token
                        
                        executor.submit(self.dhan.dhan_place_buy_order())

                    if user.get("broker_name") == Brokers.BrokerNames.FYERS:

                        print("*"*100)
                        print("FYERS execute")

                        fyers_symbol = broker_json.get(Brokers.BrokerNames.FYERS).get("symbol")

                        if order_type == "LMT":
                            ord_type = 1
                        
                        if order_type == "MKT":
                            ord_type = 2

                        if order_type == "SL-M":
                            ord_type = 3

                        if order_type == "SL":
                            ord_type = 4

                        
                        live_ltp = price
                        self.fyers.live_ltp = live_ltp 
                        self.fyers.symbol = fyers_symbol
                        self.fyers.signal = signal
                        self.fyers.quantity = quantity
                        self.fyers.order_type = ord_type
                        self.fyers.price = price
                        self.fyers.stop_price = stop_price
                        self.fyers.freeze_qty = freeze_qty
                        self.fyers.when_called = when_called
                        self.fyers.to_dict= to_dict
                        self.fyers.user = user
                    
                        executor.submit(self.fyers.fyers_place_buy_orders())

                    else:
                        pass
                else:
                    pass    

    # place_sell_orders handler
    def place_sell_orders(self, users, quantity, order_type, price, stop_price, freeze_qty, when_called, to_dict, signal, broker_json, lot_size=None):

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            for user in users:
                if not user.get("trading_disabled"):
                    if user.get("broker_name") == Brokers.BrokerNames.ANGELONE:

                        angelone_symbol = broker_json.get(Brokers.BrokerNames.ANGELONE).get("symbol")
                        angelone_token = broker_json.get(Brokers.BrokerNames.ANGELONE).get("token")
                        exch_seg = broker_json.get(Brokers.BrokerNames.ANGELONE).get("exch_seg")
                        lotsize = broker_json.get(Brokers.BrokerNames.ANGELONE).get("lotsize")

                        if order_type == "LMT":
                            ord_type = "LIMIT"
                        
                        if order_type == "MKT":
                            ord_type = "MARKET"

                        if order_type == "SL-M":
                            ord_type = "STOPLOSS_MARKET"
                            
                        if order_type == "SL":
                            ord_type = "STOPLOSS_LIMIT"

                    
                        self.angelone.user = user
                        self.angelone.angelone_symbol = angelone_symbol
                        self.angelone.quantity = quantity
                        self.angelone.order_type = ord_type
                        self.angelone.price = price
                        self.angelone.stop_price = stop_price
                        self.angelone.freeze_qty = freeze_qty
                        self.angelone.when_called = when_called
                        self.angelone.to_dict = to_dict
                        self.angelone.exch_seg = exch_seg
                        self.angelone.signal = signal
                        self.angelone.angelone_token = angelone_token
                        self.angelone.lotsize = lotsize
                        
                        executor.submit(self.angelone.angelone_place_sell_order())

                    elif user.get("broker_name") == Brokers.BrokerNames.DHAN:

                        dhan_symbol = broker_json.get(Brokers.BrokerNames.DHAN).get("symbol")
                        dhan_token = broker_json.get(Brokers.BrokerNames.DHAN).get("token")
                        exch_seg = broker_json.get(Brokers.BrokerNames.DHAN).get("exch_seg")

                        self.dhan.user = user
                        self.dhan.dhan_symbol = dhan_symbol
                        self.dhan.quantity = quantity
                        self.dhan.order_type = order_type
                        self.dhan.price = price
                        self.dhan.stop_price = stop_price
                        self.dhan.freeze_qty = freeze_qty
                        self.dhan.when_called = when_called
                        self.dhan.to_dict = to_dict
                        self.dhan.exch_seg = exch_seg
                        self.dhan.dhan_token = dhan_token
                        
                        executor.submit(self.dhan.dhan_place_sell_order())

                    elif user.get("broker_name") == Brokers.BrokerNames.FYERS:
                        
                        fyers_symbol = broker_json.get(Brokers.BrokerNames.FYERS).get("symbol")

                        live_ltp = price

                        if order_type == "LMT":
                            ord_type = 1
                        
                        if order_type == "MKT":
                            ord_type = 2
                            price = 0

                        if order_type == "SL-M":
                            ord_type = 3

                        if order_type == "SL":
                            ord_type = 4
                        
                        
                        self.fyers.live_ltp = live_ltp 
                        self.fyers.symbol = fyers_symbol
                        self.fyers.signal = signal
                        self.fyers.quantity = quantity
                        self.fyers.order_type = ord_type
                        self.fyers.price = price
                        self.fyers.stop_price = stop_price
                        self.fyers.freeze_qty = freeze_qty
                        self.fyers.when_called = when_called
                        self.fyers.to_dict= to_dict
                        self.fyers.user = user
                        executor.submit(self.fyers.fyers_place_sell_orders())

                    else:
                        pass
                else:
                        pass    

