import os
import django

import pyotp
from SmartApi import SmartConnect 

from SmartApi.smartWebSocketV2 import SmartWebSocketV2
from logzero import logger


os.environ.setdefault("DJANGO_SETTINGS_MODULE", "s2trade.settings")
django.setup()

from s2trade.apps.broker.models import UserDematAccount, Brokers
from s2trade.apps.strategy.models import Strategy
from s2trade.settings import redis_client

user = UserDematAccount.objects.filter(is_active=True, broker__broker_name=Brokers.BrokerNames.ANGELONE).first()
# Replace these values with your actual credentials
API_KEY = user.broker_credentials.get("api_key")
CLIENT_CODE = user.client_id
PWD = user.broker_credentials.get("password")
CORRELATION_ID = "abc123"
MODE = 1

try:
    token = user.broker_credentials.get("totp_key")
    totp = pyotp.TOTP(token).now()
except Exception as e:
    print("Invalid Token: The provided token is not valid.")
    raise e

smartApi = SmartConnect(API_KEY)

data = smartApi.generateSession(CLIENT_CODE, PWD, totp)

AUTH_TOKEN = data['data']['jwtToken']
FEED_TOKEN = smartApi.getfeedToken()

# NSE_CM = 1
# NSE_FO = 2
# BSE_CM = 3
# BSE_FO = 4
# MCX_FO = 5
# NCX_FO = 7
# CDE_FO = 13


AUTH_TOKEN = AUTH_TOKEN
API_KEY = API_KEY
CLIENT_CODE = CLIENT_CODE
FEED_TOKEN = FEED_TOKEN

correlation_id = "abc123"
action = 1
mode = 1

token_list = []

strategys = Strategy.objects.filter(is_active=True).all()

for strategy in strategys:
    token = strategy.broker_json.get("ANGELONE").get("token")
    exch_seg = strategy.broker_json.get("ANGELONE").get("exch_seg")
    symbol = strategy.symbol

    # NSE_FO
    if exch_seg == "NFO" or exch_seg == "NSE":
        exchange_type = 2
    # BSE_FO    
    if exch_seg == "BFO" or exch_seg == "BSE":
        exchange_type = 4  
    # BSE_FO     
    if exch_seg == "MCX":
        exchange_type = 7     

    token_list.append({
        "exchangeType": exchange_type,
        "symbol": symbol,
        "tokens": [token]
    })

# token_list = [
#     {
#         "exchangeType": 2,
#         "tokens": ["37488"]
#     },
#     {
#         "exchangeType": 4,
#         "tokens": ["837907"]
#     }
# ]


sws = SmartWebSocketV2(AUTH_TOKEN, API_KEY, CLIENT_CODE, FEED_TOKEN)

def on_data(wsapp, message):
    # Extract the last traded price (LTP) and token from the message
    ltp = message.get("last_traded_price")
    token = message.get("token")

    # Find the symbol corresponding to the token from the token_list
    symbol = None
    for item in token_list:
        if token in item["tokens"]:
            symbol = item["symbol"]
            break

    # If a symbol is found, print the LTP with the symbol
    if symbol:
        # Set the scaling factor (assuming 100 for this example, but you can adjust based on the token or asset)
        scaling_factor = 100

        # Ensure that the LTP exists in the message
        if ltp is not None:
            # Convert the raw LTP to the actual value by dividing by the scaling factor
            actual_ltp = ltp / scaling_factor

            # Store or update the symbol's actual LTP in Redis
            # We will directly set the key-value pair in Redis
            redis_client.set(symbol, actual_ltp)

            # Print the details to the console
            print(f"Symbol: {symbol} -- Token: {token} -- Raw LTP: {ltp} -- Actual LTP: {actual_ltp}")
        else:
            # Handle the case where LTP is not available in the message
            print(f"Symbol: {symbol} -- Token: {token} -- No LTP data available.")
    else:
        print(f"Token: {token} -- Symbol not found in token list.")



def on_open(wsapp):
    logger.info("on open")
    print(token_list)
    sws.subscribe(correlation_id, mode, token_list)
    # sws.unsubscribe(correlation_id, mode, token_list1)


def on_error(wsapp, error):
    logger.error(error)


def on_close(wsapp):
    logger.info("Close")



def close_connection():
    sws.close_connection()


# Assign the callbacks.
sws.on_open = on_open
sws.on_data = on_data
sws.on_error = on_error
sws.on_close = on_close

sws.connect()