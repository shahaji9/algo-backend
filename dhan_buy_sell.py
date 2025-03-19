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
from s2trade.apps.strategy.tasks import broker_orders_logs

# Custom function to log success in bold green
def success(message):
    logging.info('\033[1;32m%s\033[0m', message)

# Custom function to log error in bold red
def error(message):
    logging.error('\033[1;31m%s\033[0m', message)


class DhanOrderManager:
    
    def __init__(self, user=None, dhan_symbol=None, quantity=None, order_type=None, live_ltp=None, stop_price=None, freeze_qty=None, when_called=None, to_dict=None, exch_seg=None, dhan_token=None):
        self.user = user
        self.dhan_symbol = dhan_symbol
        self.quantity = quantity
        self.order_type = order_type
        self.live_ltp = live_ltp
        self.stop_price = stop_price
        self.freeze_qty = freeze_qty
        self.when_called = when_called
        self.to_dict = to_dict
        self.exch_seg = exch_seg
        self.dhan_token = dhan_token

    def dhan_place_buy_order(self):
        
        try:
            # Use self.<variable_name> instead of direct references
            client_id = self.user.get("client_id")
            access_token = self.user.get("access_token")
            
            dhan = dhanhq(client_id, access_token)

            if self.quantity >= 1:
                if self.quantity > self.freeze_qty:
                    quantity_list = number_split(self.quantity, self.freeze_qty)
                
                    for order_qty in quantity_list:
                        response = dhan.place_order(
                            security_id=self.dhan_token,          
                            exchange_segment=self.exch_seg,
                            transaction_type=dhan.BUY,
                            quantity=int(order_qty),
                            order_type=self.order_type,
                            product_type=dhan.INTRA,
                            price=self.live_ltp
                        )

                        print(f"{response}")
                
                        order_id = response.get('data', {}).get('orderId')
                        message = response.get('data', {})

                        print(message)

                        if response.get('status') == "success":
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "BUY", self.dhan_symbol, order_qty, self.live_ltp, self.when_called, self.to_dict)
                        else:
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "BUY", self.dhan_symbol, order_qty, self.live_ltp, self.when_called, self.to_dict)
                                    
                else:
                    response = dhan.place_order(
                        security_id=self.dhan_token,          
                        exchange_segment=self.exch_seg,
                        transaction_type=dhan.BUY,
                        quantity=int(self.quantity),
                        order_type=self.order_type,
                        product_type=dhan.INTRA,
                        price=self.live_ltp
                    )

                    print(f"{response}")
                    order_id = response.get('data', {}).get('orderId')
                    message = response.get('data', {})

                    if response.get('status') == "success":
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "BUY", self.dhan_symbol, self.quantity, self.live_ltp, self.when_called, self.to_dict)
                    else:
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "BUY", self.dhan_symbol, self.quantity, self.live_ltp, self.when_called, self.to_dict)
                                    
            else:
                # quantity 0 then pass
                error(f"Quantity is {self.quantity}.")
                pass

        except Exception as e:
            error(f"Buy order placement failed: {e}")
            pass


    def dhan_place_sell_order(self):
        
        try:
            # Use self.<variable_name> instead of direct references
            client_id = self.user.get("client_id")
            access_token = self.user.get("access_token")
            
            dhan = dhanhq(client_id, access_token)

            if self.quantity >= 1:
                if self.quantity > self.freeze_qty:
                    quantity_list = number_split(self.quantity, self.freeze_qty)
                    
                    for order_qty in quantity_list:

                        response = dhan.place_order(
                            security_id=self.dhan_token,          
                            exchange_segment=self.exch_seg,
                            transaction_type=dhan.SELL,
                            quantity=int(order_qty),
                            order_type=self.order_type,
                            product_type=dhan.INTRA,
                            price=self.live_ltp
                        )

                        success(f"{response}")
                
                        order_id = response.get('data', {}).get('orderId')
                        message = response.get('data', {})

                        if response.get('status') == "success":
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "SELL", self.dhan_symbol, order_qty, self.live_ltp, self.when_called, self.to_dict)
                        else:
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "SELL", self.dhan_symbol, order_qty, self.live_ltp, self.when_called, self.to_dict)
                                    
                else:
                    response = dhan.place_order(
                        security_id=self.dhan_token,          
                        exchange_segment=self.exch_seg,
                        transaction_type=dhan.SELL,
                        quantity=int(self.quantity),
                        order_type=self.order_type,
                        product_type=dhan.INTRA,
                        price=self.live_ltp
                    )

                    success(f"{response}")
                
                    order_id = response.get('data', {}).get('orderId')
                    message = response.get('data', {})

                    if response.get('status') == "success":
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "SELL", self.dhan_symbol, self.quantity, self.live_ltp, self.when_called, self.to_dict)
                    else:
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "SELL", self.dhan_symbol, self.quantity, self.live_ltp, self.when_called, self.to_dict)
                                    
            else:
                # quantity 0 then pass
                error(f"Quantity is {self.quantity}.")
                pass

        except Exception as e:
            error(f"Sell order placement failed: {e}")


if __name__ == "__main__":

    order_type="LIMIT"
    dhan_token="839888"
    live_ltp="100"
    dhan_symbol ="SENSEX-Feb2025-75000-CE"
    quantity = 1000
    exch_seg ="BSE_FNO"
    dhan = DhanOrderManager()

    dhan.dhan_place_buy_order(dhan_symbol, quantity, order_type, live_ltp, 0, 1000, "buy", {"":""}, exch_seg, dhan_token)