import os
import time
import django

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')
django.setup()

from s2trade.apps.strategy.models import Strategy
from s2trade.apps.broker.models import UserDematAccount
from fyers_apiv3 import fyersModel

from s2trade.settings import redis_client


class StrategyTrader:
    def __init__(self):
        self.strategys = None
    
    def get_active_strategies(self):
        """Retrieve all active strategies."""
        self.strategys = Strategy.objects.filter(is_active=True).all()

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

    def place_order(self, strategy):
        """Simulate placing an order."""
        if not self.fyers:
            print("Fyers object is not initialized. Cannot place order.")
            return
        
        data = {
            "symbol": "NSE:IDEA-EQ",
            "qty": 1,
            "type": 2,
            "side": 1,
            "productType": "INTRADAY",
            "limitPrice": 0,
            "stopPrice": 0,
            "validity": "DAY",
            "disclosedQty": 0,
            "offlineOrder": False,
            "orderTag": "tag1"
        }

        # Assuming 'fyers.place_order' exists and works as expected.
        order_response = self.fyers.place_order(data=data)

        if order_response.get("s") == "ok":
            print("Order placed successfully!")
        else:
            print("Failed to place order:", order_response)

    def sell_order():
        pass        


    def process_strategy(self, strategy):
        """Process a single strategy for buy/sell conditions."""
        print("*" * 100)
        print(float(redis_client.get(strategy.symbol)))
        
        # If live LTP is less than or equal to buy price, set signal to BUY
        if self.sl_first <= float(redis_client.get(strategy.symbol)) <= strategy.entry:
            if strategy.signal != Strategy.SignalChoices.BUY:
                print("Done")
                strategy.signal = Strategy.SignalChoices.BUY
                strategy.buy_status=True
                strategy.save()

        # If signal is BUY and live LTP is greater than or equal to buy price, place an order and reset signal
        elif strategy.signal == Strategy.SignalChoices.BUY and float(redis_client.get(strategy.symbol)) >= strategy.buy:
            self.place_order(strategy)

    def run(self):
        while True:
            self.get_active_strategies()
            
            if self.strategys:
                for strategy in self.strategys:
                    self.process_strategy(strategy)

            time.sleep(2)

if __name__ == "__main__":
    trader = StrategyTrader()
    trader.run()
