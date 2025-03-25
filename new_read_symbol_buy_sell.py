# new_read_symbol_buy_sell.py
import os
import math
import json

import pickle

os.environ.setdefault('DJANGO_SETTINGS_MODULE',"s2trade.settings")
import django
django.setup()

from s2trade.settings import redis_client
from s2trade.apps.strategy.models import Strategy

from handler import BrokerOrderProcessor
from s2trade.apps.strategy.tasks import orders_logs

class StrategyHandler:

    def __init__(self, signal=None, symbol=None, quantity=None, strategy=None, live_ltp=None, _lot_size=None, derivative_type=None, freeze_qty=None, when_called=None, broker_json=None):

        self.signal = signal
        self.symbol = symbol
        self.quantity = quantity
        self.strategy = strategy
        self.live_ltp = live_ltp
        self._lot_size = _lot_size
        self.derivative_type = derivative_type
        self.freeze_qty = freeze_qty
        self.when_called = when_called
        self.broker_json = broker_json

        self.order_manager = BrokerOrderProcessor()


    # Buy Orders
    def buy(self):

        self.strategy.buy_status = True
        self.strategy.book_50_status  = False
        self.strategy.current_sl_status  = False
        self.strategy.full_exit_status  = False

        self.strategy.current_quantity = self.quantity
        list_symbol = self.symbol.split(":")  
        exchange = list_symbol[0]

        # ----------------------------
        # buy or long section  start
        # ----------------------------
        if self.signal == "BUY":
            
            if self.derivative_type in ["OPTION","FUTURE"]:
            
                lot_size = math.floor(int(self.quantity))
                if "MCX" in exchange:
                    _quantity = lot_size
                    _ORDER_TYPE = "LIMIT" 
                else:
                    # _quantity = lot_size * _lot_size 
                    _quantity = self.quantity

                    # _ORDER_TYPE = "MARKET" 
                    _ORDER_TYPE = "LIMIT" 
                self.strategy.current_quantity = _quantity

                self.order_manager.symbol = self.symbol
                self.order_manager.quantity = int(_quantity)
                self.order_manager.order_type = _ORDER_TYPE
                self.order_manager.live_ltp = float(self.live_ltp)
                self.order_manager.stop_price = float(0)
                self.order_manager.freeze_qty = self.freeze_qty
                self.order_manager.when_called = self.when_called
                self.order_manager.to_dict = self. strategy.to_dict()
                self.order_manager.signal = self.signal
                self.order_manager.broker_json = self.broker_json

                self.order_manager.place_buy_orders()
                
                # self.order_manager.place_buy_orders(symbol, int(_quantity), _ORDER_TYPE, float(price), float(0), freeze_qty, when_called, strategy.to_dict(), signal, broker_json)
                
                orders_logs.delay(self.signal, self.symbol, _quantity, self.live_ltp, "buy", self.strategy.to_dict())
            else:
                self.order_manager.symbol = self.symbol
                self.order_manager.quantity = int(_quantity)
                self.order_manager.order_type = "MARKET"
                self.order_manager.live_ltp = float(0)
                self.order_manager.stop_price = float(0)
                self.order_manager.freeze_qty = self.freeze_qty
                self.order_manager.when_called = self.when_called
                self.order_manager.to_dict = self. strategy.to_dict()
                self.order_manager.signal = self.signal
                self.order_manager.broker_json = self.broker_json

                # self.order_manager.place_buy_orders(symbol,int(current_quantity),"MARKET",float(0),float(0),freeze_qty, when_called, strategy.to_dict(),signal, broker_json)

                orders_logs.delay(self.signal, self.symbol, self.quantity, self.live_ltp, "buy", self.strategy.to_dict())
                
        # ----------------------------
        # buy or long section  end %%%%%%%%%%%
        # ----------------------------


        # ----------------------------
        # sell or short section  start
        # ----------------------------

        if self.signal == "SELL":
           
            if self.strategy.derivative in ["OPTION","FUTURE"]:
               
                lot_size = math.floor(int(self.quantity))
                if "MCX" in exchange:
                    _quantity = lot_size
                    _ORDER_TYPE = "LIMIT" 
                else:
                    _quantity = self.quantity 
                    _ORDER_TYPE = "LIMIT"  

                self.strategy.current_quantity_status = _quantity
                
                self.order_manager.symbol = self.symbol
                self.order_manager.quantity = int(_quantity)
                self.order_manager.order_type = _ORDER_TYPE
                self.order_manager.live_ltp = float(self.live_ltp)
                self.order_manager.stop_price = float(0)
                self.order_manager.freeze_qty = self.freeze_qty
                self.order_manager.when_called = self.when_called
                self.order_manager.to_dict = self. strategy.to_dict()
                self.order_manager.signal = self.signal
                self.order_manager.broker_json = self.broker_json

                self.order_manager.place_sell_orders()
                # self.order_manager.place_sell_orders(symbol,int(_quantity),_ORDER_TYPE,float(price),float(0), freeze_qty, when_called, strategy.to_dict(),signal, broker_json)

                orders_logs.delay(self.signal, self.symbol, _quantity, self.live_ltp, "sell", self.strategy.to_dict())
            else:
                self.order_manager.symbol = self.symbol
                self.order_manager.quantity = int(_quantity)
                self.order_manager.order_type = "MARKET"
                self.order_manager.live_ltp = float(0)
                self.order_manager.stop_price = float(0)
                self.order_manager.freeze_qty = self.freeze_qty
                self.order_manager.when_called = self.when_called
                self.order_manager.to_dict = self. strategy.to_dict()
                self.order_manager.signal = self.signal
                self.order_manager.broker_json = self.broker_json

                self.order_manager.place_sell_orders()
                # self.order_manager.place_sell_orders(symbol,int(current_quantity),"MARKET",float(0),float(0), freeze_qty, when_called, strategy.to_dict(),signal, broker_json)

                orders_logs.delay(self.signal, self.symbol, self.quantity, self.live_ltp, "sell", self.strategy.to_dict())
                
        # ----------------------------
        #  sell or short section  end %%%%%%%%%%%
        # ----------------------------

        # strategy.save()


    def book_50(self):

        
        self.strategy.book_50_status = True
        book50_quantity = (math.ceil(int(self.quantity * 0.5) / self._lot_size)) * self._lot_size
        
        list_symbol = self.symbol.split(":")  
        exchange = list_symbol[0]
        if "MCX" in exchange:
            book50_quantity = book50_quantity / self._lot_size
        self.strategy.current_quantity = self.quantity - book50_quantity

        # ----------------------------
        # buy or long section  start
        # ----------------------------
        # place_buy_orders(inst,qty,order,price,trigger)

        if self.signal == "BUY":
            if self.derivative_type in ["OPTION","FUTURE"]:
              
                if "MCX" in exchange:
                    book50_quantity = book50_quantity
                    _ORDER_TYPE = "LIMIT" 
                else:
                    book50_quantity = book50_quantity
                    _ORDER_TYPE = "MARKET" 

                self.order_manager.symbol = self.symbol
                self.order_manager.quantity = int(book50_quantity)
                self.order_manager.order_type = _ORDER_TYPE
                self.order_manager.live_ltp = float(self.live_ltp)
                self.order_manager.stop_price = float(0)
                self.order_manager.freeze_qty = self.freeze_qty
                self.order_manager.when_called = self.when_called
                self.order_manager.to_dict = self. strategy.to_dict()
                self.order_manager.signal = self.signal
                self.order_manager.broker_json = self.broker_json  
                self.order_manager._lot_size = self._lot_size  

                self.order_manager.place_sell_orders()   
                # self.order_manager.place_sell_orders(symbol,int(book50_quantity),_ORDER_TYPE,float(price),float(0),freeze_qty, when_called, strategy.to_dict(),signal, broker_json)

                orders_logs.delay(self.signal, self.symbol, book50_quantity, self.live_ltp, "book_50", self.strategy.to_dict())
            else:
                self.order_manager.symbol = self.symbol
                self.order_manager.quantity = int(book50_quantity)
                self.order_manager.order_type = "MARKET"
                self.order_manager.live_ltp = float(0)
                self.order_manager.stop_price = float(0)
                self.order_manager.freeze_qty = self.freeze_qty
                self.order_manager.when_called = self.when_called
                self.order_manager.to_dict = self. strategy.to_dict()
                self.order_manager.signal = self.signal
                self.order_manager.broker_json = self.broker_json

                self.order_manager.place_sell_orders()
                # self.order_manager.place_sell_orders(symbol,int(book50_quantity),"MARKET",float(0),float(0), freeze_qty, when_called, strategy.to_dict(),signal, broker_json)
                orders_logs.delay(self.signal, self.symbol, book50_quantity, self.live_ltp,"book_50", self.strategy.to_dict())
                
        # ----------------------------
        # buy or long section  end %%%%%%%%%%%
        # ----------------------------


        # ----------------------------
        # sell or short section  start
        # ----------------------------

        if self.signal == "SELL":
            
            if self.derivative_type in ["OPTION","FUTURE"]:
               
                if "MCX" in exchange:
                    book50_quantity = book50_quantity
                    _ORDER_TYPE = "LIMIT" 
                else:
                    book50_quantity = book50_quantity
                    _ORDER_TYPE = "MARKET" 
                self.strategy.current_quantity = self.quantity - book50_quantity

                self.order_manager.symbol = self.symbol
                self.order_manager.quantity = int(book50_quantity)
                self.order_manager.order_type = _ORDER_TYPE
                self.order_manager.live_ltp = float(self.live_ltp)
                self.order_manager.stop_price = float(0)
                self.order_manager.freeze_qty = self.freeze_qty
                self.order_manager.when_called = self.when_called
                self.order_manager.to_dict = self. strategy.to_dict()
                self.order_manager.signal = self.signal
                self.order_manager.broker_json = self.broker_json

                self.order_manager.place_buy_orders()
                # self.order_manager.place_buy_orders(symbol,int(book50_quantity),_ORDER_TYPE,float(price),float(0),freeze_qty, when_called, strategy.to_dict(),signal, broker_json)
                orders_logs.delay(self.signal, self.symbol, book50_quantity, self.live_ltp, "book_50", self.strategy.to_dict())
            else:
                self.order_manager.symbol = self.symbol
                self.order_manager.quantity = int(book50_quantity)
                self.order_manager.order_type = "MARKET"
                self.order_manager.live_ltp = float(0)
                self.order_manager.stop_price = float(0)
                self.order_manager.freeze_qty = self.freeze_qty
                self.order_manager.when_called = self.when_called
                self.order_manager.to_dict = self. strategy.to_dict()
                self.order_manager.signal = self.signal
                self.order_manager.broker_json = self.broker_json

                self.order_manager.place_buy_orders()
                # self.order_manager.place_buy_orders(symbol,int(book50_quantity),"MARKET",float(0),float(0),freeze_qty, when_called, strategy.to_dict(),signal, broker_json)

                orders_logs.delay(self.signal, self.symbol, book50_quantity, self.live_ltp, "book_50", self.strategy.to_dict())
                
        # ----------------------------
        #  sell or short section  end %%%%%%%%%%%
        # ----------------------------
        # strategy.save()
        

    def full_exit(self):

        if self.strategy.loop:
            self.strategy.strategy_active=False
            self.strategy.entry=0
            self.strategy.sl_first=0
            self.strategy.target=0
            self.strategy.sl_second=0
            self.strategy.full_exit=0
            self.strategy.book_50=0            

                    
        self.strategy.full_exit_status = True
        self.strategy.buy_status = False
        self.strategy.signal = None
        self.strategy.book_50_status = False
        self.strategy.calculate_status = True
        self.strategy.current_quantity = self.quantity - self.quantity
        list_symbol = self.symbol.split(":")  
        exchange = list_symbol[0]

        # ----------------------------
        # buy or long section  start
        # ----------------------------
        if self.signal == "BUY":
            if self.derivative_type in ["OPTION","FUTURE"]:
                
                lot_size_full = int(self.quantity)
                if "MCX" in exchange:
                    book_full_quantity = lot_size_full
                    _ORDER_TYPE = "LIMIT"
                else:
                    
                    book_full_quantity = self.quantity
                    _ORDER_TYPE = "MARKET" 

                self.strategy.current_quantity = self.quantity - self.quantity

                self.order_manager.symbol = self.symbol
                self.order_manager.quantity = int(book_full_quantity)
                self.order_manager.order_type = _ORDER_TYPE
                self.order_manager.live_ltp = float(self.live_ltp)
                self.order_manager.stop_price = float(0)
                self.order_manager.freeze_qty = self.freeze_qty
                self.order_manager.when_called = self.when_called
                self.order_manager.to_dict = self. strategy.to_dict()
                self.order_manager.signal = self.signal
                self.order_manager.broker_json = self.broker_json  

                self.order_manager.place_sell_orders()

                # self.order_manager.place_sell_orders(symbol,int(book_full_quantity),_ORDER_TYPE,float(price),float(0),freeze_qty, when_called, strategy.to_dict(),signal, broker_json)
                orders_logs.delay(self.signal, self.symbol,book_full_quantity, self.live_ltp, "full_exit", self.strategy.to_dict())
            else:
                self.order_manager.symbol = self.symbol
                self.order_manager.quantity = int(self.quantity)
                self.order_manager.order_type = "MARKET"
                self.order_manager.live_ltp = float(0)
                self.order_manager.stop_price = float(0)
                self.order_manager.freeze_qty = self.freeze_qty
                self.order_manager.when_called = self.when_called
                self.order_manager.to_dict = self. strategy.to_dict()
                self.order_manager.signal = self.signal
                self.order_manager.broker_json = self.broker_json

                self.order_manager.place_sell_orders()
                # self.order_manager.place_sell_orders(symbol,int(current_quantity),"MARKET",float(0),float(0),freeze_qty, when_called, strategy.to_dict(),signal, broker_json)

                orders_logs.delay(self.signal, self.symbol, self.quantity, self.live_ltp, "full_exit", self.strategy.to_dict())
                
        # ----------------------------
        # buy or long section  end %%%%%%%%%%%
        # ----------------------------


        # ----------------------------
        # sell or short section  start
        # ----------------------------

        if self.signal == "SELL":
            
            if self.derivative_type in ["OPTION","FUTURE"]:
               
                lot_size_full = int(self.quantity)
                if "MCX" in exchange:
                    book_full_quantity = lot_size_full
                    _ORDER_TYPE = "LIMIT"
                else:
                    # book_full_quantity = lot_size_full * strategy.lot_size
                    book_full_quantity = lot_size_full
                    _ORDER_TYPE = "MARKET" 
                self.strategy.current_quantity = self.quantity - lot_size_full

                self.order_manager.symbol = self.symbol
                self.order_manager.quantity = int(book_full_quantity)
                self.order_manager.order_type = _ORDER_TYPE
                self.order_manager.live_ltp = float(self.live_ltp)
                self.order_manager.stop_price = float(0)
                self.order_manager.freeze_qty = self.freeze_qty
                self.order_manager.when_called = self.when_called
                self.order_manager.to_dict = self. strategy.to_dict()
                self.order_manager.signal = self.signal
                self.order_manager.broker_json = self.broker_json

                self.order_manager.place_buy_orders()
                
                # self.order_manager.place_buy_orders(symbol,int(book_full_quantity),_ORDER_TYPE,float(price),float(0),freeze_qty,when_called, strategy.to_dict(),signal, broker_json)
                orders_logs.delay(self.signal, self.symbol, book_full_quantity, self.live_ltp, "full_exit", self.strategy.to_dict())
            
            else:
                self.order_manager.symbol = self.symbol
                self.order_manager.quantity = int(self.quantity)
                self.order_manager.order_type = "MARKET"
                self.order_manager.live_ltp = float(0)
                self.order_manager.stop_price = float(0)
                self.order_manager.freeze_qty = self.freeze_qty
                self.order_manager.when_called = self.when_called
                self.order_manager.to_dict = self. strategy.to_dict()
                self.order_manager.signal = self.signal
                self.order_manager.broker_json = self.broker_json

                self.order_manager.place_buy_orders()
                # self.order_manager.place_buy_orders(symbol,int(current_quantity),"MARKET",float(0),float(0),freeze_qty,when_called, strategy.to_dict(),signal, broker_json)

                orders_logs.delay(self.signal, self.symbol, self.quantity, self.live_ltp, "full_exit", self.strategy.to_dict())
                
        # ----------------------------
        #  sell or short section  end %%%%%%%%%%%
        # ----------------------------
        # strategy.save()


    def stop_loss(self):

        if self.strategy.loop:
            self.strategy.strategy_active=False
            self.strategy.entry=0
            self.strategy.sl_first=0
            self.strategy.target=0
            self.strategy.sl_second=0
            self.strategy.full_exit=0
            self.strategy.book_50=0

        self.strategy.current_sl_status = True
        self.strategy.signal = None 
        self.strategy.buy_status = False
        self.strategy.book_50_status = False
        self.strategy.calculate_status = True
        # current_quantity  = strategy.current_quantity
        self.strategy.current_quantity = self.quantity - self.quantity 
        list_symbol = self.symbol.split(":")  
        exchange = list_symbol[0]

        # ----------------------------
        # buy or long section  start
        # ----------------------------
        if self.signal == "BUY":
            if self.derivative_type in ["OPTION","FUTURE"]:
             
                lot_size_full = int(self.quantity)
                if "MCX" in exchange:
                    book_full_quantity = lot_size_full
                    _ORDER_TYPE = "LIMIT" 
                else:
                    # book_full_quantity = lot_size_full * strategy.lot_size
                    book_full_quantity = lot_size_full
                    _ORDER_TYPE = "MARKET" 

                self.strategy.current_quantity = self.quantity - lot_size_full

                self.order_manager.symbol = self.symbol
                self.order_manager.quantity = int(book_full_quantity)
                self.order_manager.order_type = _ORDER_TYPE
                self.order_manager.live_ltp = float(self.live_ltp)
                self.order_manager.stop_price = float(0)
                self.order_manager.freeze_qty = self.freeze_qty
                self.order_manager.when_called = self.when_called
                self.order_manager.to_dict = self. strategy.to_dict()
                self.order_manager.signal = self.signal
                self.order_manager.broker_json = self.broker_json

                self.order_manager.place_sell_orders()
                
                # self.order_manager.place_sell_orders(symbol,int(book_full_quantity),_ORDER_TYPE,float(price),float(0),freeze_qty,  when_called, strategy.to_dict(),signal, broker_json)
                # place_sell_orders(symbol,int(book_full_quantity),"SL-L",float(price),float(0),strategy.freeze_quantity)
            else:
                self.order_manager.symbol = self.symbol
                self.order_manager.quantity = int(self.quantity)
                self.order_manager.order_type = "MARKET"
                self.order_manager.live_ltp = float(0)
                self.order_manager.stop_price = float(0)
                self.order_manager.freeze_qty = self.freeze_qty
                self.order_manager.when_called = self.when_called
                self.order_manager.to_dict = self. strategy.to_dict()
                self.order_manager.signal = self.signal
                self.order_manager.broker_json = self.broker_json

                self.order_manager.place_sell_orders()

                # self.order_manager.place_sell_orders(symbol,int(current_quantity),"MARKET",float(0),float(0), freeze_qty,  when_called, strategy.to_dict(),signal, broker_json)
                

        # ----------------------------
        # buy or long section  end %%%%%%%%%%%
        # ----------------------------


        # ----------------------------
        # sell or short section  start
        # ----------------------------

        if self.signal == "SELL":
            
            if self.derivative_type in ["OPTION","FUTURE"]:
               
                lot_size_full = int(self.quantity)
                if "MCX" in exchange:
                    book_full_quantity = lot_size_full
                    _ORDER_TYPE = "LIMIT" 
                else:
                    # book_full_quantity = lot_size_full * strategy.lot_size
                    book_full_quantity = lot_size_full
                    _ORDER_TYPE = "MARKET" 
                    
                self.strategy.current_quantity = self.quantity - lot_size_full

                self.order_manager.symbol = self.symbol
                self.order_manager.quantity = int(book_full_quantity)
                self.order_manager.order_type = _ORDER_TYPE
                self.order_manager.live_ltp = float(self.live_ltp)
                self.order_manager.stop_price = float(0)
                self.order_manager.freeze_qty = self.freeze_qty
                self.order_manager.when_called = self.when_called
                self.order_manager.to_dict = self. strategy.to_dict()
                self.order_manager.signal = self.signal
                self.order_manager.broker_json = self.broker_json

                self.order_manager.place_buy_orders()
                
                # self.order_manager.place_buy_orders(symbol,int(book_full_quantity),_ORDER_TYPE,float(price),float(0),freeze_qty,  when_called, strategy.to_dict(),signal, broker_json)
            else:
                self.order_manager.symbol = self.symbol
                self.order_manager.quantity = int(self.quantity)
                self.order_manager.order_type = "MARKET"
                self.order_manager.live_ltp = float(0)
                self.order_manager.stop_price = float(0)
                self.order_manager.freeze_qty = self.freeze_qty
                self.order_manager.when_called = self.when_called
                self.order_manager.to_dict = self. strategy.to_dict()
                self.order_manager.signal = self.signal
                self.order_manager.broker_json = self.broker_json

                self.order_manager.place_buy_orders()

                # self.order_manager.place_buy_orders(symbol,int(current_quantity),"MARKET",float(0),float(0),freeze_qty,  when_called, strategy.to_dict(),signal, broker_json)
                
        # ----------------------------
        #  sell or short section  end %%%%%%%%%%%
        # ----------------------------
        # strategy.save()


# Main class 
class MainExecution:

    def __init__(self):

        self.strategy_handler = StrategyHandler()

    def check_ltp_nearest(self, df, live_ltp):
        # Iterate through the DataFrame rows
        for index, row in df.iterrows():
            # Extract necessary values
            sl_first = row['sl_first']
            entry = row['entry']
            # signal = row['signal']

            # Check the condition
            if float(sl_first) < float(live_ltp) < float(entry):
                # df.at[index, 'signal'] = "BUY"
                result = df.loc[[index]] 
                if len(result) == 1:  
                    return result 

        return None
   
    def main(self):
        print("॥ श्री गणेशाय नमः ॥")
        
        while True:
            print("ॐ महालक्ष्मयै नमो नमः")
            import time
            time.sleep(2)
            try:
                keys = redis_client.keys('SYMBOL_*')
            
                if keys:
                    for key in keys:

                        # Fetch the strategy data from Redis
                        strategy_data_str = redis_client.get(key)

                        if strategy_data_str:
                            # Decode the JSON string into a Python dictionary
                            strategy_data = json.loads(strategy_data_str.decode('utf-8'))
                        
                            if strategy_data == 0:
                                print(f"Skipping key {key} as strategy_data is 0.")
                                continue
                                
                            entry = strategy_data.get("entry", "")
                            buy_status = strategy_data.get("buy_status", "")
                            symbol = strategy_data.get("symbol", "")
                            signal = strategy_data.get("signal", "")
                        
                            # Fetch live LTP from Redis
                            live_ltp_str = redis_client.get(symbol)
                            
                            if live_ltp_str is not None:
                                live_ltp = float(live_ltp_str.decode('utf-8'))
                            else:
                                print(f"Error: LTP for {symbol} not found in Redis.")
                                live_ltp = None
                            
                            sl_second = strategy_data.get("sl_second", "")
                            sl_first = strategy_data.get("sl_first", "")
                
                            quantity = strategy_data.get("current_quantity")
                            full_exit_status = strategy_data.get("full_exit_status")
                            _full_exit = strategy_data.get("full_exit")
                            is_active_50 = strategy_data.get("is_active_50")
                            _book_50 = strategy_data.get("book_50")
                            lot_size = strategy_data.get("lot_size")
                            freeze_qty = strategy_data.get("freeze_qty")
                            derivative_type = strategy_data.get("derivative_type")
                            capital = strategy_data.get("capital")
                            book_50_status = strategy_data.get("book_50_status")
                            strategy_active = strategy_data.get("strategy_active")
                            target = strategy_data.get("target")
                            broker_json = strategy_data.get("broker_json")

                            buffer_value = strategy_data.get("buffer_value",0)                      
                            buffer_value = buffer_value + entry

                            if quantity:
                                quantity = int(quantity)
                            else:
                                quantity = 0

                            print(f"SD Symbol = {symbol}, SD LTP = {live_ltp}")


                            if not strategy_active:
                                
                                try:
                                    # Load the pickle file once
                                    with open(f"picklefile/{symbol}.pkl", "rb") as file:
                                        df = pickle.load(file)

                                    # Check for nearest LTP row
                                    row = self.check_ltp_nearest(df, live_ltp)
                                    
                                    if row is not None and not row.empty:
                                        # Extract the first row once
                                        row_data = row.iloc[0]
                                        
                                        symbol_value = row_data['symbol']
                                        pkl_strategy = Strategy.objects.filter(symbol=symbol_value, is_active=True).first()

                                        if pkl_strategy:
                                            # Use direct assignments with float conversions
                                            pkl_strategy.order_type = row_data['order_type']
                                            pkl_strategy.derivative_type = row_data['derivative_type']
                                            pkl_strategy.entry = float(row_data['entry']) if row_data['entry'] not in ('', None) else None
                                            pkl_strategy.sl_first = float(row_data['sl_first']) if row_data['sl_first'] not in ('', None) else None
                                            pkl_strategy.target = float(row_data['target']) if row_data['target'] not in ('', None) else None
                                            pkl_strategy.sl_second = float(row_data['sl_second']) if row_data['sl_second'] not in ('', None) else None
                                            pkl_strategy.full_exit = float(row_data['full_exit']) if row_data['full_exit'] not in ('', None) else None
                                            pkl_strategy.book_50 = float(row_data['book_50']) if row_data['book_50'] not in ('', None) else None
                                            pkl_strategy.capital = float(row_data['capital']) if row_data['capital'] not in ('', None) else None
                                            pkl_strategy.buffer_value = float(row_data['buffer_value']) if row_data['buffer_value'] not in ('', 0) else 0
                                            pkl_strategy.loop = True if row_data['loop'] == 'True' else False if row_data['loop'] == 'False' else None
                                            
                                            # Update strategy_active and save
                                            pkl_strategy.strategy_active = True
                                            pkl_strategy.save()

                                except FileNotFoundError:
                                    print(f"File {symbol}.pkl not found, skipping the strategy.")  
                                    pass      
                            else:
                                pass
                             
                            if quantity > 0:

                                strategy = Strategy.objects.filter(symbol=symbol, is_active=True).first()
                               
                                # If live LTP is less than or equal to buy price, set signal to BUY
                                if sl_first < float(live_ltp) < entry and signal != "BUY":
                                    strategy.signal = "BUY"
                                    strategy.save()

                                # Check for Buy signal and active long strategy
                                if signal == 'BUY':
                                    if buy_status:
                                        
                                        # If buy_status is True
                                        if full_exit_status:
                                            # Waiting for new position for buy/sell zone
                                            print("step 2")
                                        else:
                                            if live_ltp >= _full_exit and full_exit_status:

                                                when_called ="FULL_EXIT"

                                                self.strategy_handler.signal = signal
                                                self.strategy_handler.symbol = symbol
                                                self.strategy_handler.quantity = quantity
                                                self.strategy_handler.strategy = strategy
                                                self.strategy_handler.live_ltp = live_ltp
                                                self.strategy_handler.derivative_type = derivative_type
                                                self.strategy_handler._lot_size = lot_size
                                                self.strategy_handler.freeze_qty = freeze_qty
                                                self.strategy_handler.when_called = when_called
                                                self.strategy_handler.broker_json = broker_json

                                                self.strategy_handler.full_exit()

                                                # self.strategy_handler.full_exit(signal, symbol, current_quantity, strategy, live_ltp, derivative_type, lot_size, freeze_qty, broker_json)
                                                strategy.save()

                                            else:
                                                if live_ltp >= target:

                                                    when_called = "FULL_EXIT"

                                                    self.strategy_handler.signal = signal
                                                    self.strategy_handler.symbol = symbol
                                                    self.strategy_handler.quantity = quantity
                                                    self.strategy_handler.strategy = strategy
                                                    self.strategy_handler.live_ltp = live_ltp
                                                    self.strategy_handler.derivative_type = derivative_type
                                                    self.strategy_handler._lot_size = lot_size
                                                    self.strategy_handler.freeze_qty = freeze_qty
                                                    self.strategy_handler.when_called = when_called
                                                    self.strategy_handler.broker_json = broker_json

                                                    self.strategy_handler.full_exit()

                                                    # self.strategy_handler.full_exit(signal, symbol, current_quantity, strategy, live_ltp, derivative_type, lot_size, freeze_qty, broker_json)
                                                    
                                                    strategy.save() 

                                                elif book_50_status:
                                                    if live_ltp <= sl_second:

                                                        print("Executing the second stop loss order.")
                                                        when_called = "SL_SECOND"

                                                        self.strategy_handler.signal = signal
                                                        self.strategy_handler.symbol = symbol
                                                        self.strategy_handler.quantity = quantity
                                                        self.strategy_handler.strategy = strategy
                                                        self.strategy_handler.live_ltp = live_ltp
                                                        self.strategy_handler.derivative_type = derivative_type
                                                        self.strategy_handler._lot_size = lot_size
                                                        self.strategy_handler.freeze_qty = freeze_qty
                                                        self.strategy_handler.when_called = when_called
                                                        self.strategy_handler.broker_json = broker_json

                                                        self.strategy_handler.stop_loss()

                                                        # self.strategy_handler.stop_loss(signal,symbol, current_quantity, strategy,live_ltp, derivative_type, lot_size, freeze_qty, when_called, broker_json)
                                                        
                                                        orders_logs.delay(signal, symbol, quantity, live_ltp, when_called, strategy.to_dict())

                                                        strategy.save()

                                                elif live_ltp <= sl_first:
                                                        
                                                        print("Executing the first stop loss order.")

                                                        when_called = "SL_FIRST"

                                                        self.strategy_handler.signal = signal
                                                        self.strategy_handler.symbol = symbol
                                                        self.strategy_handler.quantity = quantity
                                                        self.strategy_handler.strategy = strategy
                                                        self.strategy_handler.live_ltp = live_ltp
                                                        self.strategy_handler.derivative_type = derivative_type
                                                        self.strategy_handler._lot_size = lot_size
                                                        self.strategy_handler.freeze_qty = freeze_qty
                                                        self.strategy_handler.when_called = when_called
                                                        self.strategy_handler.broker_json = broker_json

                                                        self.strategy_handler.stop_loss()

                                                        # self.strategy_handler.stop_loss(signal,symbol, current_quantity, strategy,live_ltp, derivative_type, lot_size, freeze_qty, when_called, broker_json)
                                                        
                                                        orders_logs.delay(signal, symbol, quantity, live_ltp, when_called, strategy.to_dict())
                                                        strategy.save()

                                                elif is_active_50 and live_ltp >= _book_50 and not book_50_status:

                                                    when_called = "BOOK_50"

                                                    self.strategy_handler.signal = signal
                                                    self.strategy_handler.symbol = symbol
                                                    self.strategy_handler.quantity = quantity
                                                    self.strategy_handler.strategy = strategy
                                                    self.strategy_handler.live_ltp = live_ltp
                                                    self.strategy_handler.derivative_type = derivative_type
                                                    self.strategy_handler._lot_size = lot_size
                                                    self.strategy_handler.freeze_qty = freeze_qty
                                                    self.strategy_handler.when_called = when_called
                                                    self.strategy_handler.broker_json = broker_json

                                                    self.strategy_handler.book_50()

                                                    # self.strategy_handler.book_50(signal, symbol, current_quantity, strategy, live_ltp, derivative_type, lot_size, freeze_qty, broker_json)
                                                    
                                                    strategy.save()

                                    else:
                                        if live_ltp >= entry and live_ltp <= buffer_value and buy_status == None:

                                            print("W"*100)

                                            if buy_status:

                                                print(f"{symbol} - already bought")

                                                if full_exit_status:

                                                    when_called = "BUY"

                                                    self.strategy_handler.signal = signal
                                                    self.strategy_handler.symbol = symbol
                                                    self.strategy_handler.quantity = quantity
                                                    self.strategy_handler.strategy = strategy
                                                    self.strategy_handler.live_ltp = buffer_value
                                                    self.strategy_handler.derivative_type = derivative_type
                                                    self.strategy_handler._lot_size = lot_size
                                                    self.strategy_handler.freeze_qty = freeze_qty
                                                    self.strategy_handler.broker_json = broker_json
                                                    self.strategy_handler.when_called = when_called
                                                   
                                                    self.strategy_handler.buy()

                                                    # self.strategy_handler.buy(signal, symbol, current_quantity, strategy, buffer_value, lot_size, derivative_type, freeze_qty, broker_json)
                                                    
                                                    strategy.save()
                                            else:

                                                when_called = "BUY"

                                                self.strategy_handler.signal = signal
                                                self.strategy_handler.symbol = symbol
                                                self.strategy_handler.quantity = quantity
                                                self.strategy_handler.strategy = strategy
                                                self.strategy_handler.live_ltp = buffer_value
                                                self.strategy_handler.derivative_type = derivative_type
                                                self.strategy_handler._lot_size = lot_size
                                                self.strategy_handler.freeze_qty = freeze_qty
                                                self.strategy_handler.broker_json = broker_json
                                                self.strategy_handler.when_called = when_called
                                               
                                                self.strategy_handler.buy()

                                                # self.strategy_handler.buy(signal, symbol, current_quantity, strategy, buffer_value, lot_size, derivative_type, freeze_qty, broker_json)
                                                
                                                strategy.save()
                                        else:
                                            print("A"*100)        
                                            
                                                
                                        
                                # Check for Sell signal and active short strategy
                                elif signal == 'SELL':
                                    if buy_status:
                                        # If buy_status is True
                                        if full_exit_status:
                                            print("sell step 2")
                                        else:
                                            if live_ltp <= _full_exit:

                                                self.strategy_handler.signal = signal
                                                self.strategy_handler.symbol = symbol
                                                self.strategy_handler.quantity = quantity
                                                self.strategy_handler.strategy = strategy
                                                self.strategy_handler.live_ltp = live_ltp
                                                self.strategy_handler.derivative_type = derivative_type
                                                self.strategy_handler._lot_size = lot_size
                                                self.strategy_handler.freeze_qty = freeze_qty
                                                self.strategy_handler.broker_json = broker_json

                                                self.strategy_handler.full_exit()
                                                # self.strategy_handler.full_exit(signal, symbol, current_quantity, strategy, live_ltp, derivative_type, lot_size, freeze_qty, broker_json)
                                                strategy.save()

                                            else:
                                                if live_ltp >= sl_first:

                                                    self.strategy_handler.signal = signal
                                                    self.strategy_handler.symbol = symbol
                                                    self.strategy_handler.quantity = quantity
                                                    self.strategy_handler.strategy = strategy
                                                    self.strategy_handler.sl_first = sl_first
                                                    self.strategy_handler.live_ltp = live_ltp
                                                    self.strategy_handler.derivative_type = derivative_type
                                                    self.strategy_handler._lot_size = lot_size
                                                    self.strategy_handler.freeze_qty = freeze_qty
                                                    self.strategy_handler.broker_json = broker_json

                                                    self.strategy_handler.stop_loss()

                                                    # self.strategy_handler.stop_loss(signal, symbol, current_quantity, strategy, sl_first, live_ltp, derivative_type, lot_size, freeze_qty, broker_json)
                                                    orders_logs.delay(signal, symbol, quantity, live_ltp, "sl_first", strategy.to_dict())
                                                    strategy.save()

                                                if is_active_50.strip().upper() == "YES" and live_ltp >= _book_50:
                                                    
                                                    self.strategy_handler.signal = signal
                                                    self.strategy_handler.symbol = symbol
                                                    self.strategy_handler.quantity = quantity
                                                    self.strategy_handler.strategy = strategy
                                                    self.strategy_handler.live_ltp = live_ltp
                                                    self.strategy_handler.derivative_type = derivative_type
                                                    self.strategy_handler._lot_size = lot_size
                                                    self.strategy_handler.freeze_qty = freeze_qty
                                                    self.strategy_handler.broker_json =  broker_json

                                                    self.strategy_handler.book_50()
                                                    # self.strategy_handler.book_50(signal, symbol, current_quantity, strategy, live_ltp, derivative_type, lot_size, freeze_qty, broker_json)
                                                    strategy.save()
                                    else:
                                        if buy_status:
                                            print(f"{symbol} - already sold")
                                            if strategy.full_exit_status:
                                                self.strategy_handler.signal = signal
                                                self.strategy_handler.symbol = symbol
                                                self.strategy_handler.quantity = quantity
                                                self.strategy_handler.strategy = strategy
                                                self.strategy_handler.live_ltp = live_ltp
                                                self.strategy_handler.derivative_type = derivative_type
                                                self.strategy_handler._lot_size = lot_size
                                                self.strategy_handler.freeze_qty = freeze_qty
                                                self.strategy_handler.broker_json =  broker_json

                                                self.strategy_handler.buy()
                                                # self.strategy_handler.buy(signal, symbol, current_quantity, strategy, live_ltp, lot_size, derivative_type, freeze_qty, broker_json)
                                                strategy.save()
                                        else:
                                            self.strategy_handler.signal = signal
                                            self.strategy_handler.symbol = symbol
                                            self.strategy_handler.quantity = quantity
                                            self.strategy_handler.strategy = strategy
                                            self.strategy_handler.live_ltp = live_ltp
                                            self.strategy_handler.derivative_type = derivative_type
                                            self.strategy_handler._lot_size = lot_size
                                            self.strategy_handler.freeze_qty = freeze_qty
                                            self.strategy_handler.broker_json =  broker_json

                                            self.strategy_handler.buy()

                                            # self.strategy_handler.buy(signal, symbol, current_quantity, strategy, live_ltp, lot_size, derivative_type, freeze_qty, broker_json)
                                            strategy.save()

                                else:
                                    print("Strategy is inactive or symbol not found.")
                                    print(strategy)

                        else:
                            print("Symbol list not found......")
                            print("Contact admin.")
                            pass
                            
            except Exception as e:
                print(f"Error : {e}")
                pass


# main function
if __name__ == "__main__":
    main_execution = MainExecution()
    main_execution.main()