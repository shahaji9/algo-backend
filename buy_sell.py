
import os 
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')
django.setup()


from fyers_apiv3 import fyersModel
from s2trade.apps.broker.models import UserDematAccount
from s2trade.apps.strategy.tasks import multi_orders_logs

def number_split(qty, freeze_quantity):

    if freeze_quantity <= 0:
        raise ValueError("freeze_quantity must be greater than 0")
    
    # Calculate full chunks and remainder
    full_chunks = qty // freeze_quantity
    print("full_chunks:",full_chunks)

    remainder = qty % freeze_quantity
    print("remainder:",remainder)

    # Create the result list
    result = [freeze_quantity] * full_chunks
    print("result:",result)

    if remainder > 0:
        result.append(remainder)

    print("final result:",result)
    return result 


def place_buy_orders(symbol, quantity, order_type, live_ltp, stop_price, freeze_qty, when_called, to_dict):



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

    if quantity >= 1:
        if quantity > freeze_qty:
            quantity_list = number_split(quantity, freeze_qty)
        
            for order_qty in quantity_list:
                # Prepare the order data
                data = {
                    "symbol": symbol,
                    "qty": int(order_qty),
                    "type": od,
                    "side": 1,  # 1 indicates a buy order
                    "productType": "INTRADAY",
                    "limitPrice": live_ltp,
                    "stopPrice": 0,
                    "validity": "DAY",
                    "disclosedQty": 0,
                    "offlineOrder": False,
                    "orderTag": "tag1",
                }

                print("Execute multiple BUY order")
                # Place the order
                response = fyers.place_order(data=data)
                print(response)
                multi_orders_logs.delay("BUY", symbol, order_qty, live_ltp, when_called, to_dict)
               
                                
        else:
            data = {
                "symbol": symbol,
                "qty": int(quantity),
                "type": od,
                "side": 1,  # 1 indicates a buy order
                "productType": "INTRADAY",
                "limitPrice": live_ltp,
                "stopPrice": 0,
                "validity": "DAY",
                "disclosedQty": 0,
                "offlineOrder": False,
                "orderTag": "tag1",
            }

            print("Order placed succefully")
            # Place the order
            response = fyers.place_order(data=data)
            print(response)
           
    else:
        pass


def place_sell_orders(symbol, quantity, order_type, live_ltp, stop_price, freeze_qty, when_called,to_dict):
   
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
        live_ltp = 0   

    if order_type == "SL-M)":
        od=3 
    if order_type == "SL-L":
        od=4    

  
    if quantity >= 1:
        if quantity > freeze_qty:
            quantity_list = number_split(quantity, freeze_qty)
            print("quantity_list", quantity_list)
            for order_qty in quantity_list:
                # Prepare the order data
                data = {
                    "symbol": symbol,
                    "qty": int(order_qty),
                    "type": od,
                    "side": -1,  # 1 indicates a sell order
                    "productType": "INTRADAY",
                    "limitPrice": live_ltp,
                    "stopPrice": stop_price,
                    "validity": "DAY",
                    "disclosedQty": 0,
                    "offlineOrder": False,
                    "orderTag": "tag1",
                }
              
                print("Execute multiple order")
                # Place the order
                response = fyers.place_order(data=data)
                print(response)
                multi_orders_logs.delay("SELL", symbol, order_qty, live_ltp, when_called, to_dict)
                
               
        else:
            data = {
                "symbol": symbol,
                "qty": quantity,
                "type": od,
                "side": -1,  # 1 indicates a sell order
                "productType": "INTRADAY",
                "limitPrice": live_ltp,
                "stopPrice": stop_price,
                "validity": "DAY",
                "disclosedQty": 0,
                "offlineOrder": False,
                "orderTag": "tag1",
            }

            print("Order Sale succefully")
            # Place the order
            response = fyers.place_order(data=data)
            print(response)

    else:
        print("pass")
        pass


if __name__ == '__main__':

   

# {'symbol': 'NSE:NIFTY2512323200CE', 'qty': 225, 'type': 2, 'side': 1, 'productType': 'INTRADAY', 'limitPrice': 196.3, 'stopPrice': 0.0, 'validity': 'DAY', 'disclosedQty': 0, 'offlineOrder': False, 'orderTag': 'tag1'}

    # symbol= "NSE:NIFTY2511623200CE" 
    # symbol= "NSE:BANKNIFTY25JAN49000CE" 
    symbol= "NSE:NIFTY2512323200CE" 
    quantity=225
    order_type="LIMIT"
    price=196
    stop_price=0
    freeze_qty=1800
    lot_size=75
    capital=100000

    place_buy_orders(symbol, quantity, order_type, price, stop_price, freeze_qty)
   