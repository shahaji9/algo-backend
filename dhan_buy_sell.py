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

    
    def __init__(self):
        pass

    def dhan_place_buy_order(self,user, dhan_symbol, quantity, order_type, price, stop_price, freeze_qty, when_called, to_dict, exch_seg, dhan_token):
        
        try:
               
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

                        print(f"{response}")
                
                        order_id = response.get('data', {}).get('orderId')
                        message = response.get('data', {})

                        print(message)

                        if response.get('status') == "success":
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "BUY", dhan_symbol, order_qty, price, when_called, to_dict)
                        else:
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "BUY", dhan_symbol, order_qty, price, when_called, to_dict)
                                    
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

                    print(f"{response}")
                    order_id = response.get('data', {}).get('orderId')
                    message = response.get('data', {})

                    if response.get('status') == "success":
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "BUY", dhan_symbol, quantity, price, when_called, to_dict)
                    else:
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "BUY", dhan_symbol, quantity, price, when_called, to_dict)
                                    
            else:
                # quntity 0 then pass
                error(f"Quantity is {quantity}.")
                pass

        except Exception as e:
            error(f"Buy order placement failed: {e}")
            pass


    def dhan_place_sell_order(self,user, dhan_symbol, quantity, order_type, live_ltp, stop_price, freeze_qty, when_called, to_dict, signal, exch_seg, dhan_token):
        
        try:
                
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

                        success(f"{response}")
                
                        order_id = response.get('data', {}).get('orderId')
                        message = response.get('data', {})

                        if response.get('status') == "success":
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "SELL", dhan_symbol, order_qty, live_ltp, when_called, to_dict)
                        else:
                            broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "SELL", dhan_symbol, order_qty, live_ltp, when_called, to_dict)
                                    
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

                    success(f"{response}")
                
                    order_id = response.get('data', {}).get('orderId')
                    message = response.get('data', {})

                    if response.get('status') == "success":
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "SELL", dhan_symbol, quantity, live_ltp, when_called, to_dict)
                    else:
                        broker_orders_logs.delay(order_id, Brokers.BrokerNames.DHAN, client_id, message, "SELL", dhan_symbol, quantity, live_ltp, when_called, to_dict)
                                    
            else:
                # quntity 0 then pass
                error(f"Quantity is {quantity}.")
                pass

        except Exception as e:
            error(f"Sell order placement failed: {e}")


if __name__ == "__main__":

    order_type="LIMIT"
    dhan_token="839888"
    price="100"
    dhan_symbol ="SENSEX-Feb2025-75000-CE"
    quantity = 1000
    exch_seg ="BSE_FNO"
    dhan = DhanOrderManager()

    dhan.dhan_place_buy_order(dhan_symbol, quantity, order_type, price, 0, 1000, "buy", {"":""}, exch_seg, dhan_token)