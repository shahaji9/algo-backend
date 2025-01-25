from fyers_apiv3.FyersWebsocket import data_ws
from s2trade.apps.broker.models import UserDematAccount

def subscribed_unsubscribed_symbol(symbol, status):


    token = UserDematAccount.objects.filter(is_active=True).first()
    if not token:
        print("No active broker account found.")
    
    access_token = token.access_token

    fyers = data_ws.FyersDataSocket(access_token=access_token, log_path="", litemode=True, write_to_file=False, reconnect=True)

    fyers.connect()

    data_type = "SymbolUpdate"

    if symbol and status:   
        symbols = [symbol]
        fyers.subscribe(symbols=symbols, data_type=data_type)
        print("Subscribed symbol")
    else:
        symbols = [symbol]
        fyers.unsubscribe(symbols=symbols, data_type=data_type) 
        print("Un-Subscribed symbol")

    # Keep the socket running to receive real-time data
    fyers.keep_running()



