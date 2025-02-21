import os
import json
from dhanhq import dhanhq

import logging

import django
# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')

# Initialize Django
django.setup()

from s2trade.settings import redis_client
from s2trade.apps.broker.models import Brokers
from fyers_buy_sell import number_split

# Custom function to log success in bold green
def success(message):
    logging.info('\033[1;32m%s\033[0m', message)

# Custom function to log error in bold red
def error(message):
    logging.error('\033[1;31m%s\033[0m', message)


class DhanOrderManager:

    
    def __init__(self):

        self.users = []
        
        # Loop through all Redis keys to fetch user data
        for redis_key in redis_client.keys("demat_users_*"):
            user_data = redis_client.get(redis_key)
            
            if user_data:
                # Parse the JSON data for each user
                user_data = json.loads(user_data)
                
                # Check the conditions for each user
                if (user_data.get("is_logged_in") and not user_data.get("trading_disabled") and  user_data.get("broker_name") == Brokers.BrokerNames.DHAN):
                    
                    self.users.append(user_data)
        
        if not self.users:
            print("Users not found")

    def dhan_place_buy_order(self, quantity, order_type, price, stop_price, freeze_qty, when_called, to_dict, exch_seg, dhan_token):
        
        try:

            for user in self.users:
               
                client_id = user.get("client_id")
                access_token = user.get("access_token")
                
                dhan = dhanhq(client_id, access_token)

                if quantity >= 1:
                    if quantity > freeze_qty:
                        quantity_list = number_split(quantity, freeze_qty)
                    
                        for order_qty in quantity_list:

                            response = dhan.place_order(
                                security_id=dhan_token,          
                                exchange_segment=exch_seg,
                                transaction_type=dhan.BUY,
                                quantity=int(order_qty),
                                order_type=order_type,
                                product_type=dhan.INTRA,
                                price=price
                            )

                            print(response)
                    else:
                        response = dhan.place_order(
                            security_id=dhan_token,          
                            exchange_segment=exch_seg,
                            transaction_type=dhan.BUY,
                            quantity=int(quantity),
                            order_type=order_type,
                            product_type=dhan.INTRA,
                            price=price
                        )

                        print(response)
                else:
                    # quntity 0 then pass
                    error(f"Quantity is {quantity}.")
                    pass

        except Exception as e:
            error(f"Buy order placement failed: {e}")
            pass


    def dhan_place_sell_order(self, quantity, order_type, live_ltp, stop_price, freeze_qty, when_called, to_dict, signal, exch_seg, dhan_token):
        
        try:

            for user in self.users:
                
                client_id = user.get("client_id")
                access_token = user.get("access_token")
                
                dhan = dhanhq(client_id, access_token)

                if quantity >= 1:
                    if quantity > freeze_qty:
                        quantity_list = number_split(quantity, freeze_qty)
                        
                        for order_qty in quantity_list:

                            response = dhan.place_order(
                                security_id=dhan_token,          
                                exchange_segment=exch_seg,
                                transaction_type=dhan.SELL,
                                quantity=int(order_qty),
                                order_type=order_type,
                                product_type=dhan.INTRA,
                                price=live_ltp
                            )

                            print(response)
                    else:
                        response = dhan.place_order(
                            security_id=dhan_token,          
                            exchange_segment=exch_seg,
                            transaction_type=dhan.SELL,
                            quantity=quantity,
                            order_type=order_type,
                            product_type=dhan.INTRA,
                            price=live_ltp
                        )

                        print(response)
                else:
                    # quntity 0 then pass
                    error(f"Quantity is {quantity}.")
                    pass

        except Exception as e:
            error(f"Sell order placement failed: {e}")


if __name__ == "__main__":

    order_type="LIMIT"
    dhan_token="63522"
    price="100"

    dhan = DhanOrderManager()

    # angle.angelone_place_buy_order(tradingsymbol, ordertype, price, quantity)
    dhan.dhan_place_buy_order(order_type, dhan_token, price)