from fyers_apiv3 import fyersModel
from s2trade.apps.broker.models import UserDematAccount

def number_split(qty, freeze_quantity):
    """
    Splits a given quantity into parts, where each part is less than or equal to freeze_quantity.

    Args:
        qty (int): Total quantity to be split.
        freeze_quantity (int): Maximum value for each part.

    Returns:
        list: A list of integers representing the split quantities.
    """
    if freeze_quantity <= 0:
        raise ValueError("freeze_quantity must be greater than 0")
    
    # Calculate the full chunks and remainder
    full_chunks = qty // freeze_quantity
    remainder = qty % freeze_quantity

    # Create the result list with full chunks
    result = [freeze_quantity] * full_chunks
    
    # Append the remainder if there is one
    if remainder > 0:
        result.append(remainder)
    
    return result


def place_buy_orders(symbol, quantity, order_type, price, stop_price=0):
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

    if order_type == "LIMIT":
        od=1
    if order_type == "MARKET":
        od=2    
    if order_type == "SL-M)":
        od=3 
    if order_type == "SL-L":
        od=4    

    # Initialize the FyersModel instance
    fyers = fyersModel.FyersModel(client_id=client_id, token=access_token, is_async=False, log_path="")

    # Prepare the order data
    data = {
        "symbol": symbol,
        "qty": quantity,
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

    # Place the order
    response = fyers.place_order(data=data)
    print(response)
    return response    

def place_sell_orders(symbol, quantity, order_type, price, stop_price=0):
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


    data = {
        "symbol": symbol,  # e.g., "NSE:IDEA-EQ"
        "qty": quantity,  # Order quantity
        "type": od,  # Order type (e.g., 2 for limit order)
        "side": -1,  # Side 1 for buy, 2 for sell
        "productType": "INTRADAY",  # Type of trade (INTRADAY or DELIVERY)
        "limitPrice": price,  # Limit price for the order
        "stopPrice": stop_price,  # Stop price (for stop-loss orders)
        "validity": "DAY",  # Validity of the order (e.g., "DAY")
        "disclosedQty": 0,  # Quantity to disclose
        "offlineOrder": False,  # Offline order status
        "orderTag": "tag1",  # Custom order tag (you can replace it)
    }

    # Place the order and return the response
    response = fyers.place_order(data=data)
    
    # Return the response
    return response