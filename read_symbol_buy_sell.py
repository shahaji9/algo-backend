import os
import time
import django
import json

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')
django.setup()

from s2trade.apps.strategy.models import Strategy
from s2trade.apps.broker.models import UserDematAccount
from fyers_apiv3 import fyersModel
from s2trade.settings import redis_client


from buy_sell import place_buy_orders, place_sell_orders

class StrategyTrader:
    def __init__(self):
        self.strategys = None
    
    def get_credentials(self):
        """Retrieve broker credentials and initialize fyers object."""
        bk = UserDematAccount.objects.filter(is_active=True).first()
        if bk:
            APP_ID = bk.client_id
            APP_TYPE = bk.broker_credentials.get("app_type")
            client_id = f'{APP_ID}-{APP_TYPE}'
            self.fyers = fyersModel.FyersModel(client_id=client_id, token=bk.access_token, is_async=False, log_path="")
            print("Fyers object initialized successfully.")
        else:
            print("No active broker account found.")     

    def divide_order():
        pass         


    def process_strategy(self, symbol):
        """Process a single strategy for buy/sell conditions."""
        
        live_ltp = float(redis_client.get(symbol))

        strategy_data_json = redis_client.get(f"SYMBOL_{symbol}")
        strategy_data = json.loads(strategy_data_json)
        
        print("*"*100)
        print(live_ltp)

        strategy = Strategy.objects.get(symbol=symbol)
                
        # If live LTP is less than or equal to buy price, set signal to BUY
        if float(strategy_data.get('sl_first', 0.0)) <= float(live_ltp) <= float(strategy_data.get('entry', 0.0)) and strategy_data.get('signal') != Strategy.SignalChoices.BUY:
            strategy.signal = Strategy.SignalChoices.BUY
            strategy.save()
        
        # BUY Order
        if strategy_data.get('signal') == Strategy.SignalChoices.BUY and float(live_ltp) >= strategy_data.get('entry') and strategy_data.get('buy_status') == False:
            print("Placed order")
            response = place_buy_orders(strategy_data.get('symbol'), strategy_data.get('quantity'), strategy_data.get('order_type'), strategy_data.get('entry'))
            if response.get("s") == "ok":
                strategy.buy_status=True
                strategy.save()
            else:
                strategy.signal = Strategy.SignalChoices.BUY
                strategy.save()    
        else:
            pass   

        # SELL order
        # if strategy.buy_status==True:
        #     if live_ltp >=strategy.book_50:
        #         _quantity = int(strategy.quantity / 2)
        #         response = place_sell_orders(strategy.symbol, _quantity, strategy.order_type, strategy.book_50)
        #         if response.get("s") == "ok":
        #             strategy.book_50_status=True
        #             strategy.sl_second=strategy.entry
        #             strategy.save()
        #         else:
        #             pass

        #     if live_ltp >=strategy.target:
        #         if strategy.book_50_status==True:
        #             _quantity = int(strategy.quantity / 2)
        #         else:
        #             _quantity = strategy.quantity

        #         response = place_sell_orders(strategy.symbol, _quantity, strategy.order_type, strategy.target)
        #         if response.get("s") == "ok":
        #             strategy.signal=None
        #             strategy.buy_status=None
        #             strategy.book_50_status=None
        #             strategy. full_exit_status=True
        #             strategy.save()
        #         else:
        #             pass

    def run(self):
        while True:
            # Get all keys starting with 'SYMBOL_'
            keys = redis_client.keys('SYMBOL_*')
            
            # Strip the 'SYMBOL_' prefix from each key and create the list
            strategy_keys = [key.decode('utf-8').replace('SYMBOL_', '') for key in keys]
            
            # If there are strategies, process them
            if strategy_keys:
                for symbol in strategy_keys:
                    # Uncomment the next line to actually process the strategy
                    self.process_strategy(symbol)
            
            # Sleep for 2 seconds before checking for new strategies
            time.sleep(2)           

if __name__ == "__main__":
    trader = StrategyTrader()
    trader.run()
