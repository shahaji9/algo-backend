
import os 
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')
django.setup()



import math
from fyers_apiv3 import fyersModel
from s2trade.apps.broker.models import UserDematAccount

def number_split(quantity, chunk):
    ratio = quantity / chunk 
    result_list = []

    while ratio >= 1:
        result_list.append(chunk)
        ratio -= 1 

    if ratio > 0:
        result_list.append(quantity - sum(result_list))

    return result_list

def get_quantity(capital, lot_size, entry_price):
    single_lot_price = lot_size * entry_price
    max_lot_size  = capital / single_lot_price
    final_qunantity = math.floor(math.floor(max_lot_size) / lot_size) * lot_size
    return final_qunantity


def place_buy_orders(symbol, quantity, order_type, live_ltp, stop_price, freeze_qty, lot_size, capital):

    """
    Place a buy order using Fyers API.

    Parameters:
    - symbol (str): The symbol for the stock (e.g., "NSE:IDEA-EQ").
    - quantity (int): Quantity of the stock to buy.
    - order_type (int): Order type (e.g., 2 for limit orders, etc.).
    - price (float): Limit price for the order.
    - stop_price (float): Stop price for the order (default is 0 for regular orders).
    - freeze_quantity (float): Quantity to freeze in the order.

    Returns:
    - response (dict): Response from the Fyers API.
    """
    bk = UserDematAccount.objects.filter(is_active=True).first()
    
    APP_ID = bk.client_id
    APP_TYPE = bk.broker_credentials.get("app_type")
    client_id = f'{APP_ID}-{APP_TYPE}'
    access_token = bk.access_token

    # Initialize the FyersModel instance
    fyers = fyersModel.FyersModel(client_id=client_id, token=access_token, is_async=False, log_path="")


    if order_type == "LIMIT":
        od=1
    if order_type == "MARKET":
        od=2    
    if order_type == "SL-M)":
        od=3 
    if order_type == "SL-L":
        od=4    

    # import ipdb;
    # ipdb.set_trace()
   
    quantity_can_order = get_quantity(capital, lot_size, price)
    print("*"*100)
    print(lot_size)
    print(quantity_can_order)
    
    if quantity_can_order >= 1:
        if quantity_can_order > freeze_qty:
            ll =  number_split(quantity_can_order, freeze_qty)
            print("list",ll)
            for order_qty in ll:
                print(order_qty)
                # Prepare the order data
                data = {
                    "symbol": symbol,
                    "qty": int(order_qty),
                    "type": od,
                    "side": 1,  # 1 indicates a buy order
                    "productType": "INTRADAY",
                    "limitPrice": price,
                    "stopPrice": stop_price,
                    "validity": "DAY",
                    "disclosedQty": 0,
                    "offlineOrder": False,
                    "orderTag": "tag1",
                }
              
                print("execute multiple order")
                # Place the order
                response = fyers.place_order(data=data)
                print(response)
                # return response  
        else:
            data = {
                "symbol": symbol,
                # "qty": quantity,
                "qty": int(quantity_can_order),
                "type": od,
                "side": 1,  # 1 indicates a buy order
                "productType": "INTRADAY",
                "limitPrice": price,
                "stopPrice": stop_price,
                "val900idity": "DAY",
                "disclosedQty": 0,
                "offlineOrder": False,
                "orderTag": "tag1",
            }

            print("execute single order")
            # Place the order
            response = fyers.place_order(data=data)
            print("*"*100)
            print(response)
            return response  
    else:
        pass





  
def place_sell_orders(symbol, quantity, order_type, price, stop_price, freeze_qty, lot_size, capital):
    # Initialize the FyersModel instance with your client_id, access_token, and enable async mode
    bk = UserDematAccount.objects.filter(is_active=True).first()
    
    APP_ID = bk.client_id
    APP_TYPE = bk.broker_credentials.get("app_type")
    client_id = f'{APP_ID}-{APP_TYPE}'
    access_token = bk.access_token
    fyers = fyersModel.FyersModel(client_id=client_id, token=access_token, is_async=False, log_path="")

    if order_type == "LIMIT":
        od=1
    if order_type == "MARKET":
        od=2    
    if order_type == "SL-M)":
        od=3 
    if order_type == "SL-L":
        od=4    

    one_lot_price_required = lot_size * price
    quantity_can_order = int(capital / one_lot_price_required) * lot_size

    if quantity_can_order > 1:
        if quantity_can_order > freeze_qty:
            for order_qty in number_split(quantity_can_order, freeze_qty):
                # Prepare the order data
                data = {
                    "symbol": symbol,
                    "qty": int(order_qty),
                    "type": od,
                    "side": -1,  # 1 indicates a sell order
                    "productType": "INTRADAY",
                    "limitPrice": price,
                    "stopPrice": stop_price,
                    "validity": "DAY",
                    "disclosedQty": 0,
                    "offlineOrder": False,
                    "orderTag": "tag1",
                }
              
                print("execute multiple order")
                # Place the order
                response = fyers.place_order(data=data)
                return response  
        else:
            data = {
                "symbol": symbol,
                "qty": quantity,
                "type": od,
                "side": -1,  # 1 indicates a sell order
                "productType": "INTRADAY",
                "limitPrice": price,
                "stopPrice": stop_price,
                "validity": "DAY",
                "disclosedQty": 0,
                "offlineOrder": False,
                "orderTag": "tag1",
            }

            print("execute single order")
            # Place the order
            response = fyers.place_order(data=data)
            print("*"*100)
            print(response)
            return response  
    else:
        pass

def orders_logs(signal, symbol, quantity, live_ltp, action_type, strategy_data):
    pass


if __name__ == '__main__':

   



    # symbol= "NSE:NIFTY2511623200CE" 
    symbol= "NSE:BANKNIFTY25JAN49000CE" 
    quantity=1
    order_type="LIMIT"
    price=61
    stop_price=0
    # freeze_qty=1800
    freeze_qty=900
    lot_size=30
    capital=3000000
    place_buy_orders(symbol, quantity, order_type, price, stop_price, freeze_qty, lot_size, capital)