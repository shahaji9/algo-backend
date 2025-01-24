import os
import django
from fyers_apiv3.FyersWebsocket import data_ws
from fyers_apiv3 import fyersModel
import time
import datetime

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')
django.setup()

class WebSocketClient:
    """
    Simplified class to manage WebSocket connection and get LTP for NSE:NIFTY50-INDEX.
    """

    def __init__(self):
        self.fyers = None
        self.token = None

    def connect(self):
        """
        Initializes the WebSocket connection and subscribes to the NSE:NIFTY50-INDEX symbol.
        """
        # Fetch the active token (assuming only one active user exists)
        self.token = "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJhcGkuZnllcnMuaW4iLCJpYXQiOjE3Mzc2OTE5ODksImV4cCI6MTczNzc2NTAwOSwibmJmIjoxNzM3NjkxOTg5LCJhdWQiOlsieDowIiwieDoxIiwieDoyIiwiZDoxIiwiZDoyIiwieDoxIiwieDowIl0sInN1YiI6ImFjY2Vzc190b2tlbiIsImF0X2hhc2giOiJnQUFBQUFCbmt4TlZEOXU1ZERqN2l6d0xnWDNNV2RxSEdfUy1VX29nQk1xZ3RES29OV0Z5bWN0RUdvc0djNThBMmhGRkpYa3JYOUIycGxNU0hhbG1LV2RDS0dNWHZBUngyZ0lFUFNSRGlqYnNnUHAyYXJIa2x1Zz0iLCJkaXNwbGF5X25hbWUiOiJTSEFIQUpJIFNVUkVTSCBERVNITVVLSCIsIm9tcyI6IksxIiwiaHNtX2tleSI6IjA3YmNkYWUzZjg0YjUwMzQ3YzgzNjAwZjkxMDc5Y2EyNTg0Yzg0ZWQ0NDRkZTliMTNjYzE3YTRkIiwiaXNEZHBpRW5hYmxlZCI6bnVsbCwiaXNNdGZFbmFibGVkIjpudWxsLCJmeV9pZCI6IlhTNzg3OTkiLCJhcHBUeXBlIjoxMDAsInBvYV9mbGFnIjoiTiJ9.3YYGdg12H8wJYtkp6IG1w_XScVC_oyNNb0fKvGel4WM"  # Replace with actual access token logic

        if not self.token:
            print("No access token found.")
            return

        self.fyers = data_ws.FyersDataSocket(
            access_token=self.token,
            log_path="",
            litemode=True,
            write_to_file=False,
            reconnect=True,
            on_connect=self.onopen,
            on_close=self.onclose,
            on_error=self.onerror,
            on_message=self.onmessage
        )
        self.fyers.connect()

    def onopen(self):
        """
        Called when WebSocket connection is established.
        """
        print("Connection established.")
        # Subscribe to NSE:NIFTY50-INDEX symbol
        self.fyers.subscribe(symbols=["NSE:NIFTY50-INDEX"], data_type="SymbolUpdate")
        self.fyers.keep_running()

    def onclose(self, message):
        """
        Called when WebSocket connection is closed.
        """
        print("Connection closed:", message)

    def onerror(self, message):
        """
        Called when an error occurs in WebSocket.
        """
        print("Error:", message)

    def get_instrument(self, instrument_codes):
        """Get LTP for given instrument codes."""
    
        data = {"symbols": instrument_codes}

        print("data", data)

        client_id = "PRTTYUAD1I"
        access_token = "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJhcGkuZnllcnMuaW4iLCJpYXQiOjE3Mzc2OTE5ODksImV4cCI6MTczNzc2NTAwOSwibmJmIjoxNzM3NjkxOTg5LCJhdWQiOlsieDowIiwieDoxIiwieDoyIiwiZDoxIiwiZDoyIiwieDoxIiwieDowIl0sInN1YiI6ImFjY2Vzc190b2tlbiIsImF0X2hhc2giOiJnQUFBQUFCbmt4TlZEOXU1ZERqN2l6d0xnWDNNV2RxSEdfUy1VX29nQk1xZ3RES29OV0Z5bWN0RUdvc0djNThBMmhGRkpYa3JYOUIycGxNU0hhbG1LV2RDS0dNWHZBUngyZ0lFUFNSRGlqYnNnUHAyYXJIa2x1Zz0iLCJkaXNwbGF5X25hbWUiOiJTSEFIQUpJIFNVUkVTSCBERVNITVVLSCIsIm9tcyI6IksxIiwiaHNtX2tleSI6IjA3YmNkYWUzZjg0YjUwMzQ3YzgzNjAwZjkxMDc5Y2EyNTg0Yzg0ZWQ0NDRkZTliMTNjYzE3YTRkIiwiaXNEZHBpRW5hYmxlZCI6bnVsbCwiaXNNdGZFbmFibGVkIjpudWxsLCJmeV9pZCI6IlhTNzg3OTkiLCJhcHBUeXBlIjoxMDAsInBvYV9mbGFnIjoiTiJ9.3YYGdg12H8wJYtkp6IG1w_XScVC_oyNNb0fKvGel4WM"

        fyers = fyersModel.FyersModel(client_id=client_id, token=access_token,is_async=False, log_path="")

        # Fetch the quotes for the given symbols
        response = fyers.quotes(data=data)
        
        if response.get('s') == 'ok':
            total_open_ltp = 0
            total_open_price = 0
            
            # First, loop to print each instrument's LTP and Open Price
            for instrument in response.get('d', []):
                symbol = instrument.get('n')
                quote = instrument.get('v', {})
                
                ltp = quote.get('lp')
                open_price = quote.get('open_price')
                
                print(f"{symbol} LTP--->: {ltp}, {symbol} Open price--->: {open_price}")
                    
                # Add to the totals for LTP and Open price
                total_open_ltp += ltp
                total_open_price += open_price

            difference = total_open_ltp - total_open_price
            print(f"Difference = {difference}")
            print("*"*100)
        else:
            print(f"Error fetching quotes: {response}")
            return None    

    def onmessage(self, message):
        """
        Callback to handle incoming messages and print LTP.
        """
        symbol = message.get('symbol')
        ltp = message.get('ltp')

        if symbol and ltp is not None:
            # Store the LTP for future use or print it immediately
            self.latest_ltp = ltp
            # Print the received LTP
            time.sleep(3)
            print("*"*100)
            print(f"Symbol: {symbol}, LTP: {ltp}")

            data = {
                "symbol": symbol,    
                "strikecount": 1,  
                "timestamp": "" 
            }

            client_id = "PRTTYUAD1I"
            access_token = "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJhcGkuZnllcnMuaW4iLCJpYXQiOjE3Mzc2OTE5ODksImV4cCI6MTczNzc2NTAwOSwibmJmIjoxNzM3NjkxOTg5LCJhdWQiOlsieDowIiwieDoxIiwieDoyIiwiZDoxIiwiZDoyIiwieDoxIiwieDowIl0sInN1YiI6ImFjY2Vzc190b2tlbiIsImF0X2hhc2giOiJnQUFBQUFCbmt4TlZEOXU1ZERqN2l6d0xnWDNNV2RxSEdfUy1VX29nQk1xZ3RES29OV0Z5bWN0RUdvc0djNThBMmhGRkpYa3JYOUIycGxNU0hhbG1LV2RDS0dNWHZBUngyZ0lFUFNSRGlqYnNnUHAyYXJIa2x1Zz0iLCJkaXNwbGF5X25hbWUiOiJTSEFIQUpJIFNVUkVTSCBERVNITVVLSCIsIm9tcyI6IksxIiwiaHNtX2tleSI6IjA3YmNkYWUzZjg0YjUwMzQ3YzgzNjAwZjkxMDc5Y2EyNTg0Yzg0ZWQ0NDRkZTliMTNjYzE3YTRkIiwiaXNEZHBpRW5hYmxlZCI6bnVsbCwiaXNNdGZFbmFibGVkIjpudWxsLCJmeV9pZCI6IlhTNzg3OTkiLCJhcHBUeXBlIjoxMDAsInBvYV9mbGFnIjoiTiJ9.3YYGdg12H8wJYtkp6IG1w_XScVC_oyNNb0fKvGel4WM"

            fyers = fyersModel.FyersModel(client_id=client_id, token=access_token, is_async=False, log_path="")

            response =fyers.optionchain(data=data)

            if response.get('code') == 200 and 'data' in response:
                option_chain = response['data']['optionsChain']  # Option chain data
                expiry_data = response['data']['expiryData'] # Expiry dates
                ltp = option_chain[0]['ltp']  
                ex_symbol = option_chain[0]['ex_symbol']  

                # Function to find the closest strike price (either 25 or 50 points away from LTP)
                def get_closest_strike(ltp, options_chain, delta=50):
                    closest_strike = None
                    min_diff = float('inf')

                    # Loop through options to find the closest strike
                    for option in options_chain:
                        strike_price = option["strike_price"]
                        diff = abs(strike_price - ltp)

                        if diff <= delta and diff < min_diff:
                            min_diff = diff
                            closest_strike = strike_price

                    return closest_strike

                # Function to convert to option symbol format (only single expiry symbol)
                def convert_to_option_format(symbol, strike_price, option_type, expiry_date):

                    
                    expiry_date_obj = datetime.datetime.strptime(expiry_date, "%d-%m-%Y")
                    expiry_str = expiry_date_obj.strftime("%d%b").upper()  # E.g., '25JAN'
                    option_symbol =  f"{symbol}{expiry_str}{strike_price}{option_type}"

                    return option_symbol

                # Get the closest strike price (e.g., 50 points from the LTP)
                closest_strike = get_closest_strike(ltp, option_chain, delta=50)
            

                # If a closest strike is found, generate the option symbol
                if closest_strike:
                    # Select the nearest expiry (for example, the first one)
                    selected_expiry = expiry_data[0]["date"]

                    instrument_codes = []
                    # Find the option symbol for the closest strike
                    for option in option_chain:
                    
                        if option["strike_price"] == closest_strike:
                            
                            option_symbol = convert_to_option_format(ex_symbol, closest_strike, option["option_type"], selected_expiry)
                            print("Generated Option Symbol:", option_symbol)
                            instrument_codes.append(option_symbol)

                    instrument_codes_str = ",".join(instrument_codes)  
                    print("@"*100)
                    print(instrument_codes_str)
                    self.get_instrument(instrument_codes_str)      
                else:
                    print("No suitable strike found within the specified delta.")
            else:
                print("Failed to fetch option chain data.")
                        
            # strike_range=50
            # call_strike_price = int(ltp / strike_range) * strike_range
            # put_strike_price = call_strike_price

            # call_strike_price = 23200
            # put_strike_price = 23200

            # call_instrument_code = f"NSE:NIFTY25123{call_strike_price}CE"
            # put_instrument_code = f"NSE:NIFTY25123{put_strike_price}PE"
    
            # # get_ltp([call_instrument_code,put_instrument_code])
            # instrument_codes = [call_instrument_code, put_instrument_code]
            # instrument_codes_str = ",".join(instrument_codes)  # Comma-separated string
            
            # self.get_instrument(instrument_codes_str)



def main():
    """
    Main function to initialize and run the WebSocket connection.
    """
    client = WebSocketClient()
    client.connect()

if __name__ == "__main__":
    # Call the main function when the script is executed.
    main()

