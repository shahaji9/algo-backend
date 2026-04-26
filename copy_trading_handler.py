import os
import json
import django
from concurrent.futures import ThreadPoolExecutor

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')
# Initialize Django
django.setup()

from s2trade.settings import redis_client
from s2trade.apps.broker.models import Brokers
from copy_trading_buy_sell import CopyTradingDhanOrderManager, CopyTradingAngeloneOrderManager, CopyTradingFyersOrderManager


# BrokerOrderProcessor
class CopyTradingBrokerOrderProcessor:

    def __init__(self, users=None, quantity=None, order_type=None, live_ltp=None, stop_price=None, freeze_qty=None, when_called=None, to_dict=None, signal=None, broker_json=None, lot_size=None, dhan_master_order_no=None, order_status=None):
        
        print(users)
        self.max_workers = 10
        
        # create objects
        self.angelone = CopyTradingAngeloneOrderManager()   
        self.dhan = CopyTradingDhanOrderManager()   
        self.fyers = CopyTradingFyersOrderManager()    

        self.users = users
        self.quantity = quantity
        self.order_type = order_type
        self.live_ltp = live_ltp
        self.stop_price = stop_price
        self.freeze_qty = freeze_qty
        self.when_called = when_called
        self.to_dict = to_dict
        self.signal = signal
        self.broker_json = broker_json
        self.lot_size = lot_size
        self.dhan_master_order_no = dhan_master_order_no
        self.order_status = order_status


    # calculate_quantity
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
         

    # place_buy_orders handler
    def place_buy_orders(self):
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
           
            for user in self.users:
                if not user.get("trading_disabled"):

                    indice = self.broker_json.get(Brokers.BrokerNames.FYERS).get("exch_seg")
                    symbol = self.broker_json.get(Brokers.BrokerNames.FYERS).get("symbol")
                    client_id = user.get("client_id")

                    if user.get("broker_name") == Brokers.BrokerNames.ANGELONE:

                        print("*"*100)
                        print("ANGELONE Buy Execute")
                    
                        angelone_symbol = self.broker_json.get(Brokers.BrokerNames.ANGELONE).get("symbol")
                        angelone_token = self.broker_json.get(Brokers.BrokerNames.ANGELONE).get("token")
                        exch_seg = self.broker_json.get(Brokers.BrokerNames.ANGELONE).get("exch_seg")
                        lotsize = self.broker_json.get(Brokers.BrokerNames.ANGELONE).get("lotsize")
                       
                        if self.order_type == "LMT":
                            ord_type = "LIMIT"
                        
                        if self.order_type == "MKT":
                            ord_type = "MARKET"

                        if self.order_type == "SL-M":
                            ord_type = "STOPLOSS_MARKET"
                            
                        if self.order_type == "SL":
                            ord_type = "STOPLOSS_LIMIT"

                        quantity_to_buy = self.calculate_quantity(client_id, indice, self.live_ltp, symbol) 

                        data = json.loads(redis_client.get(f"{Brokers.BrokerNames.ANGELONE}_{angelone_symbol}_{client_id}")) if redis_client.get(f"{Brokers.BrokerNames.ANGELONE}_{angelone_symbol}_{client_id}") else None
                        if data:
                            qty = data.get("quantity_to_sell", 0)

                            quantity_to_buy = qty + quantity_to_buy

                            redis_client.set(f"{Brokers.BrokerNames.ANGELONE}_{angelone_symbol}_{client_id}", json.dumps({'quantity_to_sell': int(quantity_to_buy)}))
                        else:
                           redis_client.set(f"{Brokers.BrokerNames.ANGELONE}_{angelone_symbol}_{client_id}", json.dumps({'quantity_to_sell': int(quantity_to_buy)}))

                        self.angelone.user = user
                        self.angelone.angelone_symbol = angelone_symbol
                        self.angelone.quantity = int(quantity_to_buy)
                        self.angelone.order_type = ord_type
                        self.angelone.live_ltp = self.live_ltp
                        self.angelone.stop_price = self.stop_price
                        self.angelone.freeze_qty = self.freeze_qty
                        self.angelone.when_called = self.when_called
                        self.angelone.to_dict = self.to_dict
                        self.angelone.exch_seg = exch_seg
                        self.angelone.signal = self.signal
                        self.angelone.angelone_token = angelone_token
                        self.angelone.lotsize = lotsize
                        self.angelone.dhan_master_order_no = self.dhan_master_order_no

                        executor.submit(self.angelone.angelone_place_buy_order())
                    
                    if user.get("broker_name") == Brokers.BrokerNames.DHAN:

                        print("*"*100)
                        print("DHAN  Buy Execute")

                        dhan_symbol = self.broker_json.get(Brokers.BrokerNames.DHAN).get("symbol")
                        dhan_token = self.broker_json.get(Brokers.BrokerNames.DHAN).get("token")
                        exch_seg = self.broker_json.get(Brokers.BrokerNames.DHAN).get("exch_seg")
                        instrument = self.broker_json.get(Brokers.BrokerNames.DHAN).get("instrument")

                        quantity_to_buy = self.calculate_quantity(client_id, indice, self.live_ltp, symbol) 
                        print("self.order_status:::",self.order_status)
                        if not self.order_status == "Pending":

                            data = json.loads(redis_client.get(f"{Brokers.BrokerNames.DHAN}_{dhan_symbol}_{client_id}")) if redis_client.get(f"{Brokers.BrokerNames.DHAN}_{dhan_symbol}_{client_id}") else None
                            if data:
                                qty = data.get("quantity_to_sell", 0)

                                print("qty:::::::::::",qty)
                                print("quantity_to_buy:::::::::::",quantity_to_buy)

                                quantity_to_buy = qty + quantity_to_buy

                                print("quantity_to_buy:::::::::::",quantity_to_buy)

                                redis_client.set(f"{Brokers.BrokerNames.DHAN}_{dhan_symbol}_{client_id}", json.dumps({'quantity_to_sell': int(quantity_to_buy)}))
                            else:
                                print("quantity_to_buy:::::::::::",quantity_to_buy)
                                
                                redis_client.set(f"{Brokers.BrokerNames.DHAN}_{dhan_symbol}_{client_id}", json.dumps({'quantity_to_sell': int(quantity_to_buy)}))

                        self.dhan.user = user
                        self.dhan.dhan_symbol = dhan_symbol
                        self.dhan.quantity = int(quantity_to_buy)
                        self.dhan.order_type = self.order_type
                        self.dhan.live_ltp = self.live_ltp
                        self.dhan.stop_price = self.stop_price
                        self.dhan.freeze_qty = self.freeze_qty
                        self.dhan.when_called = self.when_called
                        self.dhan.to_dict = self.to_dict
                        self.dhan.exch_seg = exch_seg
                        self.dhan.dhan_token = dhan_token
                        self.dhan.dhan_master_order_no = self.dhan_master_order_no
                        self.dhan.instrument = instrument
                        
                        executor.submit(self.dhan.dhan_place_buy_order())

                    if user.get("broker_name") == Brokers.BrokerNames.FYERS:

                        print("*"*100)
                        print("FYERS Buy Execute")
                        # import ipdb;ipdb.set_trace()

                        fyers_symbol = self.broker_json.get(Brokers.BrokerNames.FYERS).get("symbol")

                        if self.order_type == "LMT":
                            ord_type = 1
                        
                        if self.order_type == "MKT":
                            ord_type = 2

                        if self.order_type == "SL-M":
                            ord_type = 3

                        if self.order_type == "SL":
                            ord_type = 4

                        

                        quantity_to_buy = self.calculate_quantity(client_id, indice, self.live_ltp, symbol) 

                        data = json.loads(redis_client.get(f"{Brokers.BrokerNames.FYERS}_{fyers_symbol}_{client_id}")) if redis_client.get(f"{Brokers.BrokerNames.FYERS}_{fyers_symbol}_{client_id}") else None
                        
                        if data:
                            qty = data.get("quantity_to_sell", 0)

                            quantity_to_buy = qty + quantity_to_buy

                            redis_client.set(f"{Brokers.BrokerNames.FYERS}_{fyers_symbol}_{client_id}", json.dumps({'quantity_to_sell': int(quantity_to_buy)}))
                        else:
                           redis_client.set(f"{Brokers.BrokerNames.FYERS}_{fyers_symbol}_{client_id}", json.dumps({'quantity_to_sell': int(quantity_to_buy)}))

                        self.fyers.live_ltp = self.live_ltp 
                        self.fyers.symbol = fyers_symbol
                        self.fyers.signal = self.signal
                        self.fyers.quantity = int(quantity_to_buy)
                        self.fyers.order_type = ord_type
                        self.fyers.stop_price = self.stop_price
                        self.fyers.freeze_qty = self.freeze_qty
                        self.fyers.when_called = self.when_called
                        self.fyers.to_dict = self.to_dict
                        self.fyers.user = user
                        self.fyers.dhan_master_order_no = self.dhan_master_order_no
                    
                        executor.submit(self.fyers.fyers_place_buy_orders())

                    else:
                        pass
                else:
                    pass    

    # place_sell_orders handler
    def place_sell_orders(self):

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            for user in self.users:
                if not user.get("trading_disabled"):

                    client_id = user.get("client_id")
                    
                    if user.get("broker_name") == Brokers.BrokerNames.ANGELONE:

                        print("*"*100)
                        print("ANGELONE Sell Execute")

                        angelone_symbol = self.broker_json.get(Brokers.BrokerNames.ANGELONE).get("symbol")
                        angelone_token = self.broker_json.get(Brokers.BrokerNames.ANGELONE).get("token")
                        exch_seg = self.broker_json.get(Brokers.BrokerNames.ANGELONE).get("exch_seg")
                        lotsize = self.broker_json.get(Brokers.BrokerNames.ANGELONE).get("lotsize")

                        if self.order_type == "LMT":
                            ord_type = "LIMIT"
                        
                        if self.order_type == "MKT":
                            ord_type = "MARKET"

                        if self.order_type == "SL-M":
                            ord_type = "STOPLOSS_MARKET"
                            
                        if self.order_type == "SL":
                            ord_type = "STOPLOSS_LIMIT"

                        data = json.loads(redis_client.get(f"{Brokers.BrokerNames.ANGELONE}_{angelone_symbol}_{client_id}")) if redis_client.get(f"{Brokers.BrokerNames.ANGELONE}_{angelone_symbol}_{client_id}") else None
                        if not data:
                            print(f"ANGELONE Sell skipped: no buy state in redis for {client_id} / {angelone_symbol}")
                            continue
                        quantity_to_sell = data.get("quantity_to_sell")

                        self.angelone.user = user
                        self.angelone.angelone_symbol = angelone_symbol
                        self.angelone.quantity = int(quantity_to_sell)
                        self.angelone.order_type = ord_type
                        self.angelone.live_ltp = self.live_ltp
                        self.angelone.stop_price = self.stop_price
                        self.angelone.freeze_qty = self.freeze_qty
                        self.angelone.when_called = self.when_called
                        self.angelone.to_dict = self.to_dict
                        self.angelone.exch_seg = exch_seg
                        self.angelone.signal = self.signal
                        self.angelone.angelone_token = angelone_token
                        self.angelone.lotsize = lotsize
                            
                        redis_client.delete(f"{Brokers.BrokerNames.ANGELONE}_{angelone_symbol}_{client_id}")
                        executor.submit(self.angelone.angelone_place_sell_order())

                    elif user.get("broker_name") == Brokers.BrokerNames.DHAN:

                        print("*"*100)
                        print("DHAN Sell Execute")

                        dhan_symbol = self.broker_json.get(Brokers.BrokerNames.DHAN).get("symbol")
                        dhan_token = self.broker_json.get(Brokers.BrokerNames.DHAN).get("token")
                        exch_seg = self.broker_json.get(Brokers.BrokerNames.DHAN).get("exch_seg")

                        data = json.loads(redis_client.get(f"{Brokers.BrokerNames.DHAN}_{dhan_symbol}_{client_id}")) if redis_client.get(f"{Brokers.BrokerNames.DHAN}_{dhan_symbol}_{client_id}") else None
                        if not data:
                            print(f"DHAN Sell skipped: no buy state in redis for {client_id} / {dhan_symbol}")
                            continue
                        quantity_to_sell = data.get("quantity_to_sell")

                        self.dhan.user = user
                        self.dhan.dhan_symbol = dhan_symbol
                        self.dhan.quantity = int(quantity_to_sell)
                        self.dhan.order_type = self.order_type
                        self.dhan.live_ltp = self.live_ltp
                        self.dhan.stop_price = self.stop_price
                        self.dhan.freeze_qty = self.freeze_qty
                        self.dhan.when_called = self.when_called
                        self.dhan.to_dict = self.to_dict
                        self.dhan.exch_seg = exch_seg
                        self.dhan.dhan_token = dhan_token
                        self.dhan.dhan_master_order_no = self.dhan_master_order_no
                        if not self.order_status == "Pending": # Not Pending 
                            redis_client.delete(f"{Brokers.BrokerNames.DHAN}_{dhan_symbol}_{client_id}")
                        print("Going For Dhan Sell")
                        executor.submit(self.dhan.dhan_place_sell_order())

                    elif user.get("broker_name") == Brokers.BrokerNames.FYERS:

                        print("*"*100)
                        print("FYERS Sell Execute")
                        
                        fyers_symbol = self.broker_json.get(Brokers.BrokerNames.FYERS).get("symbol")
                                                

                        if self.order_type == "LMT":
                            ord_type = 1
                        
                        if self.order_type == "MKT":
                            ord_type = 2
                            self.live_ltp = 0  # Fyers MARKET orders require limitPrice = 0

                        if self.order_type == "SL-M":
                            ord_type = 3

                        if self.order_type == "SL":
                            ord_type = 4

                        
                        data = json.loads(redis_client.get(f"{Brokers.BrokerNames.FYERS}_{fyers_symbol}_{client_id}")) if redis_client.get(f"{Brokers.BrokerNames.FYERS}_{fyers_symbol}_{client_id}") else None
                        if not data:
                            print(f"FYERS Sell skipped: no buy state in redis for {client_id} / {fyers_symbol}")
                            continue
                        quantity_to_sell = data.get("quantity_to_sell")

                        self.fyers.live_ltp = self.live_ltp
                        self.fyers.symbol = fyers_symbol
                        self.fyers.signal = self.signal
                        self.fyers.quantity = int(quantity_to_sell)
                        self.fyers.order_type = ord_type
                        self.fyers.stop_price = self.stop_price
                        self.fyers.freeze_qty = self.freeze_qty
                        self.fyers.when_called = self.when_called
                        self.fyers.to_dict= self.to_dict
                        self.fyers.user = user

                        redis_client.delete(f"{Brokers.BrokerNames.FYERS}_{fyers_symbol}_{client_id}")
                        executor.submit(self.fyers.fyers_place_sell_orders())

                    else:
                        pass
                else:
                    pass    

