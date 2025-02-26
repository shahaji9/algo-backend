# new_read_symbol_buy_sell.py

import os
import sys
import math
import json
import time

import pickle

os.environ.setdefault('DJANGO_SETTINGS_MODULE',"s2trade.settings")
import django
django.setup()

from s2trade.settings import redis_client
from s2trade.apps.strategy.models import Strategy

from handler import BrokerOrderProcessor
from s2trade.apps.strategy.tasks import orders_logs

class StrategyHandler:

    def __init__(self):

        self.order_manager = BrokerOrderProcessor()


    # Buy Orders
    def buy(self, signal, symbol, current_quantity, strategy, live_ltp, _lot_size, derivative_type, freeze_qty, broker_json):

        strategy.buy_status = True
        strategy.book_50_status  = False
        strategy.current_sl_status  = False
        strategy.full_exit_status  = False

        strategy.current_quantity = current_quantity
        list_symbol = symbol.split(":")  
        exchange = list_symbol[0]

        when_called = "buy"
        
        # ----------------------------
        # buy or long section  start
        # ----------------------------
        if signal == "BUY":
            print("akshay wavare")
            print(strategy.to_dict())
            if derivative_type in ["OPTION","FUTURE"]:
                # price = strategy.indicator
                price = live_ltp
            
                lot_size = math.floor(int(current_quantity))
                if "MCX" in exchange:
                    _quantity = lot_size
                    _ORDER_TYPE = "LIMIT" 
                else:
                    # _quantity = lot_size * _lot_size 
                    _quantity = current_quantity

                    # _ORDER_TYPE = "MARKET" 
                    _ORDER_TYPE = "LIMIT" 
                strategy.current_quantity = _quantity
                print("ney bysell place_buy_orders price:",price)
                
                self.order_manager.place_buy_orders(symbol,int(_quantity),_ORDER_TYPE,float(price),float(0), freeze_qty, when_called, strategy.to_dict(),signal, broker_json)
                orders_logs.delay(signal,symbol,_quantity,live_ltp,"buy",strategy.to_dict())
            else:
                self.order_manager.place_buy_orders(symbol,int(current_quantity),"MARKET",float(0),float(0),freeze_qty, when_called, strategy.to_dict(),signal, broker_json)
                orders_logs.delay(signal,symbol,current_quantity,live_ltp,"buy",strategy.to_dict())
                
        # ----------------------------
        # buy or long section  end %%%%%%%%%%%
        # ----------------------------


        # ----------------------------
        # sell or short section  start
        # ----------------------------

        if signal == "SELL":
            # place_sell_orders(symbol,int(quantity),"MARKET",float(0),float(0),strategy.freeze_quantity)
            # orders_logs.delay(signal,symbol,quantity,live_ltp,"buy",strategy.to_dict())

            if strategy.derivative in ["OPTION","FUTURE"]:
                # price = strategy.indicator
                price = live_ltp
                lot_size = math.floor(int(current_quantity))
                if "MCX" in exchange:
                    _quantity = lot_size
                    _ORDER_TYPE = "LIMIT" 
                else:
                    # _quantity = lot_size * strategy.lot_size
                    _quantity = current_quantity 
                    # _ORDER_TYPE = "MARKET" 
                    _ORDER_TYPE = "LIMIT"  
                strategy.current_quantity_status = _quantity
                
                self.order_manager.place_sell_orders(symbol,int(_quantity),_ORDER_TYPE,float(price),float(0), freeze_qty, when_called, strategy.to_dict(),signal, broker_json)
                orders_logs.delay(signal,symbol,_quantity,live_ltp,"sell",strategy.to_dict())
            else:
                self.order_manager.place_sell_orders(symbol,int(current_quantity),"MARKET",float(0),float(0), freeze_qty, when_called, strategy.to_dict(),signal, broker_json)
                orders_logs.delay(signal,symbol,current_quantity,live_ltp,"sell",strategy.to_dict())
                
        # ----------------------------
        #  sell or short section  end %%%%%%%%%%%
        # ----------------------------

        # strategy.save()


    def book_50(self,signal,symbol,current_quantity,strategy,live_ltp, derivative_type, lot_size, freeze_qty, broker_json):

        
        strategy.book_50_status = True
        book50_quantity = (math.ceil(int(current_quantity * 0.5) / lot_size)) * lot_size
        print("book50_quantity:::")
        print(book50_quantity)
        list_symbol = symbol.split(":")  
        exchange = list_symbol[0]
        if "MCX" in exchange:
            book50_quantity = book50_quantity / lot_size
        strategy.current_quantity = current_quantity - book50_quantity
    
        

        when_called = "book_50"

        # ----------------------------
        # buy or long section  start
        # ----------------------------
        # place_buy_orders(inst,qty,order,price,trigger)

        if signal == "BUY":
            if derivative_type in ["OPTION","FUTURE"]:
                # price = strategy.book_50
                price = live_ltp
                # lot_size_50 = math.floor(int(current_quantity * 0.5))
                if "MCX" in exchange:
                    book50_quantity = book50_quantity
                    _ORDER_TYPE = "LIMIT" 
                else:
                    book50_quantity = book50_quantity
                    _ORDER_TYPE = "MARKET" 

                self.order_manager.place_sell_orders(symbol,int(book50_quantity),_ORDER_TYPE,float(price),float(0),freeze_qty, when_called, strategy.to_dict(),signal, broker_json)
                orders_logs.delay(signal,symbol,book50_quantity,live_ltp,"book_50",strategy.to_dict())
            else:
                self.order_manager.place_sell_orders(symbol,int(book50_quantity),"MARKET",float(0),float(0), freeze_qty, when_called, strategy.to_dict(),signal, broker_json)
                orders_logs.delay(signal,symbol,book50_quantity,live_ltp,"book_50",strategy.to_dict())
                
        # ----------------------------
        # buy or long section  end %%%%%%%%%%%
        # ----------------------------


        # ----------------------------
        # sell or short section  start
        # ----------------------------

        if signal == "SELL":
            # place_buy_orders(symbol,int(book50_quantity),"MARKET",float(0),float(0),strategy.freeze_quantity)
            # orders_logs.delay(signal,symbol,book50_quantity,live_ltp,"book_50",strategy.to_dict())
            
            if derivative_type in ["OPTION","FUTURE"]:
                # price = strategy.book_50
                price = live_ltp
                # lot_size_50 = math.floor(int(current_quantity * 0.5))
                if "MCX" in exchange:
                    book50_quantity = book50_quantity
                    _ORDER_TYPE = "LIMIT" 
                else:
                    book50_quantity = book50_quantity
                    _ORDER_TYPE = "MARKET" 
                strategy.current_quantity = current_quantity - book50_quantity

                self.order_manager.place_buy_orders(symbol,int(book50_quantity),_ORDER_TYPE,float(price),float(0),freeze_qty, when_called, strategy.to_dict(),signal, broker_json)
                orders_logs.delay(signal,symbol,book50_quantity,live_ltp,"book_50",strategy.to_dict())
            else:
                self.order_manager.place_buy_orders(symbol,int(book50_quantity),"MARKET",float(0),float(0),freeze_qty, when_called, strategy.to_dict(),signal, broker_json)
                orders_logs.delay(signal,symbol,book50_quantity,live_ltp,"book_50",strategy.to_dict())
                
        # ----------------------------
        #  sell or short section  end %%%%%%%%%%%
        # ----------------------------
        # strategy.save()
        

    def full_exit(self,signal,symbol,current_quantity,strategy,live_ltp, derivative_type, lot_size, freeze_qty, broker_json):

        if strategy.loop:
            strategy.strategy_active=False
            strategy.entry=0
            strategy.sl_first=0
            strategy.target=0
            strategy.sl_second=0
            strategy.full_exit=0
            strategy.book_50=0            

                    
        strategy.full_exit_status = True
        strategy.buy_status = False
        strategy.signal = None
        strategy.book_50_status = False
        strategy.calculate_status = True
        strategy.current_quantity = current_quantity - current_quantity
        list_symbol = symbol.split(":")  
        exchange = list_symbol[0]

        when_called = "full_exit"

        # ----------------------------
        # buy or long section  start
        # ----------------------------
        if signal == "BUY":
            if derivative_type in ["OPTION","FUTURE"]:
                # price = strategy.full_exit
                price = live_ltp
                lot_size_full = int(current_quantity)
                if "MCX" in exchange:
                    book_full_quantity = lot_size_full
                    _ORDER_TYPE = "LIMIT"
                else:
                    # book_full_quantity = lot_size_full * strategy.lot_size
                    # book_full_quantity = (math.floor(lot_size_full / lot_size))* lot_size
                    book_full_quantity = current_quantity
                    _ORDER_TYPE = "MARKET" 
                strategy.current_quantity = current_quantity - current_quantity

                self.order_manager.place_sell_orders(symbol,int(book_full_quantity),_ORDER_TYPE,float(price),float(0),freeze_qty, when_called, strategy.to_dict(),signal, broker_json)
                orders_logs.delay(signal,symbol,book_full_quantity,live_ltp,"full_exit",strategy.to_dict())
            else:
                self.order_manager.place_sell_orders(symbol,int(current_quantity),"MARKET",float(0),float(0),freeze_qty, when_called, strategy.to_dict(),signal, broker_json)
                orders_logs.delay(signal,symbol,current_quantity,live_ltp,"full_exit",strategy.to_dict())
                
        # ----------------------------
        # buy or long section  end %%%%%%%%%%%
        # ----------------------------


        # ----------------------------
        # sell or short section  start
        # ----------------------------

        if signal == "SELL":
            # place_buy_orders(symbol,int(current_quantity_status),"MARKET",float(0),float(0),strategy.freeze_quantity)
            # orders_logs.delay(signal,symbol,current_quantity_status,live_ltp,"full_exit",strategy.to_dict())

            if derivative_type in ["OPTION","FUTURE"]:
                # price = strategy.full_exit
                price = live_ltp
                lot_size_full = int(current_quantity)
                if "MCX" in exchange:
                    book_full_quantity = lot_size_full
                    _ORDER_TYPE = "LIMIT"
                else:
                    # book_full_quantity = lot_size_full * strategy.lot_size
                    book_full_quantity = lot_size_full
                    _ORDER_TYPE = "MARKET" 
                strategy.current_quantity = current_quantity - lot_size_full
                
                self.order_manager.place_buy_orders(symbol,int(book_full_quantity),_ORDER_TYPE,float(price),float(0),freeze_qty,when_called, strategy.to_dict(),signal, broker_json)
                orders_logs.delay(signal,symbol,book_full_quantity,live_ltp,"full_exit",strategy.to_dict())
            else:
                self.order_manager.place_buy_orders(symbol,int(current_quantity),"MARKET",float(0),float(0),freeze_qty,when_called, strategy.to_dict(),signal, broker_json)
                orders_logs.delay(signal,symbol,current_quantity,live_ltp,"full_exit",strategy.to_dict())
                
        # ----------------------------
        #  sell or short section  end %%%%%%%%%%%
        # ----------------------------
        # strategy.save()


    def stop_loss(self,signal,symbol,current_quantity,strategy,live_ltp, derivative_type, lot_size, freeze_qty, when_called, broker_json):

        if strategy.loop:
            strategy.strategy_active=False
            strategy.entry=0
            strategy.sl_first=0
            strategy.target=0
            strategy.sl_second=0
            strategy.full_exit=0
            strategy.book_50=0

        strategy.current_sl_status = True
        strategy.signal = None 
        strategy.buy_status = False
        strategy.book_50_status = False
        strategy.calculate_status = True
        # current_quantity  = strategy.current_quantity
        strategy.current_quantity = current_quantity - current_quantity 
        list_symbol = symbol.split(":")  
        exchange = list_symbol[0]

        # ----------------------------
        # buy or long section  start
        # ----------------------------
        if signal == "BUY":
            if derivative_type in ["OPTION","FUTURE"]:
                # price = sl_price 
                price = live_ltp 
                lot_size_full = int(current_quantity)
                if "MCX" in exchange:
                    book_full_quantity = lot_size_full
                    _ORDER_TYPE = "LIMIT" 
                else:
                    # book_full_quantity = lot_size_full * strategy.lot_size
                    book_full_quantity = lot_size_full
                    _ORDER_TYPE = "MARKET" 
                strategy.current_quantity = current_quantity - lot_size_full
                
                self.order_manager.place_sell_orders(symbol,int(book_full_quantity),_ORDER_TYPE,float(price),float(0),freeze_qty,  when_called, strategy.to_dict(),signal, broker_json)
                # place_sell_orders(symbol,int(book_full_quantity),"SL-L",float(price),float(0),strategy.freeze_quantity)
            else:
                self.order_manager.place_sell_orders(symbol,int(current_quantity),"MARKET",float(0),float(0), freeze_qty,  when_called, strategy.to_dict(),signal, broker_json)
                

        # ----------------------------
        # buy or long section  end %%%%%%%%%%%
        # ----------------------------


        # ----------------------------
        # sell or short section  start
        # ----------------------------

        if signal == "SELL":
            # place_buy_orders(symbol,int(current_quantity),"MARKET",float(price),float(0),strategy.freeze_quantity)

            if derivative_type in ["OPTION","FUTURE"]:
                # price = sl_price 
                price = live_ltp 
                lot_size_full = int(current_quantity)
                if "MCX" in exchange:
                    book_full_quantity = lot_size_full
                    _ORDER_TYPE = "LIMIT" 
                else:
                    # book_full_quantity = lot_size_full * strategy.lot_size
                    book_full_quantity = lot_size_full
                    _ORDER_TYPE = "MARKET" 
                strategy.current_quantity = current_quantity - lot_size_full
                
                self.order_manager.place_buy_orders(symbol,int(book_full_quantity),_ORDER_TYPE,float(price),float(0),freeze_qty,  when_called, strategy.to_dict(),signal, broker_json)
            else:
                self.order_manager.place_buy_orders(symbol,int(current_quantity),"MARKET",float(0),float(0),freeze_qty,  when_called, strategy.to_dict(),signal, broker_json)
                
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
                
                            current_quantity = strategy_data.get("current_quantity")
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
                            buffer_value = strategy_data.get("buffer_value",0)
                            broker_json = strategy_data.get("broker_json")

                                                       
                            buffer_value = buffer_value + entry

                            if current_quantity:
                                current_quantity = int(current_quantity)
                            else:
                                current_quantity = 0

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
                            print("current_quantity:::")
                            print(current_quantity)    
                            if current_quantity > 0:

                                strategy = Strategy.objects.filter(symbol=symbol, is_active=True).first()
                                # print("strategy::::::::::::")
                                # print(strategy.indice)
                                # print("End")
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
                                                self.strategy_handler.full_exit(signal, symbol, current_quantity, strategy, live_ltp, derivative_type, lot_size, freeze_qty, broker_json)
                                                strategy.save()
                                            else:
                                                if live_ltp >= target:
                                                    self.strategy_handler.full_exit(signal, symbol, current_quantity, strategy, live_ltp, derivative_type, lot_size, freeze_qty, broker_json)
                                                    strategy.save() 

                                                elif book_50_status:
                                                    if live_ltp <= sl_second:
                                                        print("Second stop loss execute")
                                                        when_called = "sl_second"
                                                        self.strategy_handler.stop_loss(signal,symbol, current_quantity, strategy,live_ltp, derivative_type, lot_size, freeze_qty, when_called, broker_json)
                                                        orders_logs.delay(signal, symbol, current_quantity, live_ltp, when_called, strategy.to_dict())
                                                        strategy.save()

                                                elif live_ltp <= sl_first:
                                                        print("First stop loss execute")
                                                        when_called = "sl_first"
                                                        self.strategy_handler.stop_loss(signal,symbol, current_quantity, strategy,live_ltp, derivative_type, lot_size, freeze_qty, when_called, broker_json)
                                                        orders_logs.delay(signal, symbol, current_quantity, live_ltp, when_called, strategy.to_dict())
                                                        strategy.save()

                                                elif is_active_50 and live_ltp >= _book_50 and not book_50_status:
                                                    self.strategy_handler.book_50(signal, symbol, current_quantity, strategy, live_ltp, derivative_type, lot_size, freeze_qty, broker_json)
                                                    strategy.save()

                                                
                                    else:
                                        if live_ltp >= entry and live_ltp <= buffer_value and buy_status == None:
                                            print("W"*100)
                                            if buy_status:
                                                print(f"{symbol} - already bought")
                                                if full_exit_status:
                                                    self.strategy_handler.buy(signal, symbol, current_quantity, strategy, buffer_value, lot_size, derivative_type, freeze_qty, broker_json)
                                                    strategy.save()
                                            else:
                                                self.strategy_handler.buy(signal, symbol, current_quantity, strategy, buffer_value, lot_size, derivative_type, freeze_qty, broker_json)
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
                                                self.strategy_handler.full_exit(signal, symbol, current_quantity, strategy, live_ltp, derivative_type, lot_size, freeze_qty, broker_json)
                                                strategy.save()
                                            else:
                                                if live_ltp >= sl_first:
                                                    self.strategy_handler.stop_loss(signal, symbol, current_quantity, strategy, sl_first, live_ltp, derivative_type, lot_size, freeze_qty, broker_json)
                                                    orders_logs.delay(signal, symbol, current_quantity, live_ltp, "sl_first", strategy.to_dict())
                                                    strategy.save()

                                                if is_active_50.strip().upper() == "YES" and live_ltp >= _book_50:
                                                    self.strategy_handler.book_50(signal, symbol, current_quantity, strategy, live_ltp, derivative_type, lot_size, freeze_qty, broker_json)
                                                    strategy.save()
                                    else:
                                        if buy_status:
                                            print(f"{symbol} - already sold")
                                            if strategy.full_exit_status:
                                                self.strategy_handler.buy(signal, symbol, current_quantity, strategy, live_ltp, lot_size, derivative_type, freeze_qty, broker_json)
                                                strategy.save()
                                        else:
                                            self.strategy_handler.buy(signal, symbol, current_quantity, strategy, live_ltp, lot_size, derivative_type, freeze_qty, broker_json)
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