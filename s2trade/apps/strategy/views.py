# Built-in Libraries
import os
import pickle
from datetime import datetime, timedelta

# Django Imports
from django.utils import timezone
from django.utils.timezone import now
from django.db.models import Sum, Case, When, Value, FloatField, Q

# Third-party Libraries
import pandas as pd
from fyers_apiv3 import fyersModel

# REST Framework Imports
from rest_framework import generics
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication

# Local App Imports
from .serializers import (
    StrategySerializer, OrdersSerializer, MultiOrdersLogsSerializer, BrokerOrdersLogsSerializer,
    ClientOrdersLogsSerializer, PickleDataSerializer, OptionMatchSerializer,MainIndexSerializer,CopyTradingOrdersSerializer
)

from .models import Strategy, Orders, MultiOrdersLogs, BrokerOrderLogs, ClientOrders, MainIndex, OptionMatch,CopyTradingrOrderLogs
from s2trade.apps.broker.models import IndicesMaster, Brokers, UserDematAccount

# Utility Imports
from s2trade.apps.utils import ok_response, error_response

# View Strategy
class ViewStrategy(generics.ListAPIView):
    
    serializer_class = StrategySerializer
    
    def get_queryset(self):
        queryset = Strategy.objects.filter()
        
        symbol = self.request.query_params.get('symbol', None)
        
        if any([symbol]):
            filter_kwargs = {}
            
            if symbol is not None:
                filter_kwargs['symbol__istartswith'] = symbol
                
            return queryset.filter(**filter_kwargs)
        
        return queryset


# Get Strategy
class GetStrategy(generics.RetrieveAPIView):

    serializer_class = StrategySerializer    
    
    def get_queryset(self):
        return Strategy.objects.filter()
    
    def get(self, request, *args, **kwargs):
        
        try:
            instance = self.get_object()
        except Exception as e:
           return error_response(status_code=404, message="Strategy not found.", error_details=str(e))

        serializer = self.get_serializer(instance)
        response_data = serializer.data
        return ok_response(data=response_data, message="Successfully get strategy.")

def read_csv_file(file_path, column_name, value):
    """
    Utility function to read CSV file and filter by column value.
    """
    try:
        df = pd.read_csv(file_path, low_memory=False)
        result = df[df[column_name] == value]
        return result
    except FileNotFoundError:
        return None


def extract_token_from_result(result, token_column):
    """
    Extract token from filtered result and handle missing values.
    """
    if result.empty or pd.isna(result[token_column].iloc[0]):
        return None
    return result[token_column].iloc[0]


class CreateStrategy(generics.CreateAPIView):
    serializer_class = StrategySerializer

    def get_queryset(self):
        return Strategy.objects.all()

    def create(self, request, *args, **kwargs):
        data = request.data
        brokers_dict = {}

        # Extract strategy data
        strategies_data = data.get('strategies', [{}])[0]
        _symbol = strategies_data.get('symbol', '')
        indice = strategies_data.get('indice', '')
        trade_symbol = _symbol.split(":")[1] if _symbol else ''

        # Process Fyers CSV
        fyer_result = read_csv_file("symbolmaster/fyers_for_sym_master.csv", 'exSymName', trade_symbol)
        if fyer_result is None:
            return error_response(status_code=404, message="File not found.", error_details="fyers_for_sym_master.csv")
        
        exToken_value = extract_token_from_result(fyer_result, 'exToken')
        if exToken_value is None:
            return error_response(status_code=404, message="exToken not found.", error_details="Invalid exToken for the given trade_symbol.")
        
        # Process AngelOne CSV
        angel_result = read_csv_file("symbolmaster/angelone_for_sym_master.csv", 'token', str(exToken_value))
        if angel_result is None:
            return error_response(status_code=404, message="File not found.", error_details="angelone_for_sym_master.csv")

        symbol = extract_token_from_result(angel_result, 'symbol')
        token = extract_token_from_result(angel_result, 'token')
        exch_seg = extract_token_from_result(angel_result, 'exch_seg')

        if symbol is None or token is None:
            return error_response(status_code=404, message="Symbol or Token not found.", error_details="Invalid data in AngelOne.")

        brokers_dict[Brokers.BrokerNames.ANGELONE] = {'symbol': symbol, 'token': token, 'exch_seg': exch_seg}

        # Process Dhan CSV
        dhan_result = read_csv_file("symbolmaster/dhan_for_sym_master.csv", 'SEM_SMST_SECURITY_ID', exToken_value)
        if dhan_result is None:
            return error_response(status_code=404, message="File not found.", error_details="dhan_for_sym_master.csv")

        d_symbol = extract_token_from_result(dhan_result, 'SEM_TRADING_SYMBOL')
        d_token = extract_token_from_result(dhan_result, 'SEM_SMST_SECURITY_ID')
        SEM_EXM_EXCH_ID = extract_token_from_result(dhan_result, 'SEM_EXM_EXCH_ID')
        SEM_INSTRUMENT_NAME = extract_token_from_result(dhan_result, 'SEM_INSTRUMENT_NAME')
        
        if SEM_EXM_EXCH_ID == "BSE" and SEM_INSTRUMENT_NAME == "OPTIDX":
            exch_seg = "BSE_FNO"

        if SEM_EXM_EXCH_ID == "NSE" and SEM_INSTRUMENT_NAME == "OPTIDX":
            exch_seg = "NSE_FNO"  

        if SEM_EXM_EXCH_ID == "NSE" and SEM_INSTRUMENT_NAME == "EQUITY":
            exch_seg = "NSE_EQ" 

        if SEM_EXM_EXCH_ID == "BSE" and SEM_INSTRUMENT_NAME == "EQUITY":
            exch_seg = "BSE_EQ"  

        if SEM_EXM_EXCH_ID == "MCX" and SEM_INSTRUMENT_NAME == "OPTFUT":
            exch_seg = "MCX_COMM"             



        if d_symbol is None or d_token is None:
            return error_response(status_code=404, message="Symbol or Token not found.", error_details="Invalid data in Dhan.")

        brokers_dict[Brokers.BrokerNames.DHAN] = {'symbol': d_symbol, 'token': int(d_token), 'exch_seg': exch_seg}

        # Validate symbol and indice
        if not indice:
            return error_response(status_code=404, message="Indice not found.", error_details=symbol)

        if not symbol:
            return error_response(status_code=404, message="Symbol not found.", error_details=symbol)

        # Retrieve the indice and strategy objects
        indice_obj = IndicesMaster.objects.filter(id=indice).first()
        strategy_obj = Strategy.objects.filter(symbol=_symbol).first()

        if strategy_obj:
            action = "updated"
            strategy_obj.indice = indice_obj
            strategy_obj.exch_token = d_token
            strategy_obj.broker_json = brokers_dict
            strategy_obj.save()
        else:
            action = "created"
            strategy_obj = Strategy(indice=indice_obj, symbol=_symbol, exch_token=d_token, broker_json=brokers_dict)
            strategy_obj.save()


        # Save strategy data as pickle file
        folder_path = 'picklefile'
        os.makedirs(folder_path, exist_ok=True)
        pickle_file_path = os.path.join(folder_path, f'{_symbol}.pkl')

        strategies = data.get("strategies")
        df = pd.DataFrame(strategies)

        if os.path.exists(pickle_file_path):
            os.remove(pickle_file_path)

        df.to_pickle(pickle_file_path)

        # Return success response
        return ok_response(data=_symbol, message=f"Strategy {action} and saved as new DataFrame pickle successfully.")



# Update Strategy    
class UpdateStrategy(generics.RetrieveUpdateAPIView):
    serializer_class = StrategySerializer

    def get_queryset(self):
        return Strategy.objects.filter()

    def put(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
        except Exception as e:
            return error_response(status_code=404, message="Strategy not found.", error_details=str(e))

        # Proceed with the update
        response = super().update(request, *args, **kwargs)
        return ok_response(data=response.data, message="Successfully updated strategy.")

                
# Delete Strategy
class DeleteStrategy(generics.RetrieveDestroyAPIView):

    serializer_class = StrategySerializer
    
    def get_queryset(self):
        return Strategy.objects.filter()
   
    def delete(self, request, *args, **kwargs):
        
        try:
            instance = self.get_object()
        except Exception as e:
           return error_response(status_code=404, message="Strategy not found.", error_details=str(e))



        instance.delete()
        serializer = self.get_serializer(instance)
        
        return ok_response(data=serializer.data, message="Successfully delete strategy.")   
    

# View Orders
class ViewOrders(generics.ListAPIView):
    
    serializer_class = OrdersSerializer
    
    def get_queryset(self):
        queryset = Orders.objects.all().order_by('-id')
        
        symbol = self.request.query_params.get('symbol', None)
        
        if any([symbol]):
            filter_kwargs = {}
            
            if symbol is not None:
                filter_kwargs['symbol__istartswith'] = symbol
                
            return queryset.filter(**filter_kwargs)
        
        return queryset
    
# Get GetOrderLogs
class GetOrderLogs(generics.RetrieveAPIView):
    serializer_class = OrdersSerializer    
    lookup_field = 'symbol'

    def get_queryset(self):
        # Fetch the symbol from the URL parameters
        symbol = self.kwargs.get('symbol')  
        return Orders.objects.filter(symbol=symbol).all()

    def get(self, request, *args, **kwargs):
        try:
            
            instance = self.get_object()
        except Exception as e:
            return error_response(status_code=404, message="Log not found.", error_details=str(e))

        # Serialize the data
        serializer = self.get_serializer(instance)
        response_data = serializer.data

        # Return the successful response
        return ok_response(data=response_data, message="Successfully get log.")
        
    
# View MultiOrdersLogs
class ViewMultiOrdersLogs(generics.ListAPIView):
    
    serializer_class = MultiOrdersLogsSerializer
    
    def get_queryset(self):
        queryset = MultiOrdersLogs.objects.filter().all()
        
        symbol = self.request.query_params.get('symbol', None)
        
        if any([symbol]):
            filter_kwargs = {}
            
            if symbol is not None:
                filter_kwargs['symbol__istartswith'] = symbol
                
            return queryset.filter(**filter_kwargs)
        
        return queryset    
    

# Get GetOrderLogs
class GetMultiOrderLogs(generics.ListAPIView):
    serializer_class = MultiOrdersLogsSerializer    
    lookup_field = 'symbol'

    def get_queryset(self):
        symbol = self.kwargs.get('symbol')  

        queryset = MultiOrdersLogs.objects.filter(symbol=symbol).all()
        
        # symbol = self.request.query_params.get('symbol', None)
        
        # if any([symbol]):
        #     filter_kwargs = {}
            
        #     if symbol is not None:
        #         filter_kwargs['symbol__istartswith'] = symbol
                
        #     return queryset.filter(**filter_kwargs)
        
        return queryset 
class GetBrokerOrderLogs(generics.ListAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # Extract 'client_id' and 'symbol' from the request
        client_id = request.data.get("client_id")
        symbol = request.data.get("symbol")

        if not client_id or not symbol:
            return error_response(status_code=400, message="Both client_id and symbol are required.", error_details=str("Both client_id and symbol are required."))

        # Query the database for matching data
        logs = BrokerOrderLogs.objects.filter(client_id=client_id, symbol=symbol)

        # Serialize the queried data
        serializer = BrokerOrdersLogsSerializer(logs, many=True)

        # Return the serialized data as a response
        return ok_response(data=serializer.data, message="Successfully get log.")
        
        # return Response(serializer.data, status=200)
    
class GetLocalOrderLogs(generics.ListAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # Extract 'client_id' and 'symbol' from the request
        client_id = request.data.get("client_id")
        symbol = request.data.get("symbol")

        if not client_id or not symbol:
            return error_response(status_code=400, message="Both client_id and symbol are required.", error_details=str("Both client_id and symbol are required."))

        # Query the database for matching data
        logs = ClientOrders.objects.filter(client_id=client_id, symbol=symbol)

        # Serialize the queried data
        serializer = ClientOrdersLogsSerializer(logs, many=True)

        # Return the serialized data as a response
        return ok_response(data=serializer.data, message="Successfully get log.")
        
        # return Response(serializer.data, status=200)
    

class ViewPickleStrategy(generics.RetrieveAPIView):
    """
    Fetches pickle files for all strategies and returns the data in JSON format.
    """
    def get(self, request, *args, **kwargs):

        try:
            # Get all active Strategy objects
            symbol = self.kwargs.get('symbol') 
            strategies = Strategy.objects.filter(symbol=symbol, is_active=True).all()

            # Initialize an empty list to store the serialized pickle data for each symbol
            all_pickles_data = []

            for strategy in strategies:
                symbol = strategy.symbol
                pickle_folder = 'picklefile/'  # Path where pickle files are stored
                pickle_file_path = os.path.join(pickle_folder, f'{symbol}.pkl')

                # Check if the pickle file exists
                if os.path.exists(pickle_file_path):
                    # Open and load the pickle data
                    with open(pickle_file_path, 'rb') as file:
                        data = pickle.load(file)

                    # Assuming the data is a Pandas DataFrame, convert it to a list of dictionaries
                    if isinstance(data, pd.DataFrame):
                        data_dict = data.to_dict(orient='records')  # Convert DataFrame to list of dicts
                        serializer = PickleDataSerializer(data_dict, many=True)  # Use 'many=True' for list of dicts
                        all_pickles_data.append({
                            'symbol': symbol,
                            'data': serializer.data
                        })
                    else:
                        all_pickles_data.append({
                            'symbol': symbol,
                            'error': "Pickle file does not contain DataFrame data."
                        })
                else:
                    all_pickles_data.append({
                        'symbol': symbol,
                        'error': "Pickle file not found."
                    })

            # Return the list of all symbols and their associated pickle data (or errors)
            return ok_response(data=all_pickles_data, message="Successfully fetched all pickle files.")
        
        except Exception as e:
            return error_response(status_code=500, message="An error occurred.", error_details=str(e))    

    
class GetTodaysProfitLoss(generics.RetrieveAPIView):
    serializer_class = StrategySerializer  # Define this serializer to format the response

    def get_queryset(self):
        return Strategy.objects.filter()

    def get(self, request, *args, **kwargs):
        today = now().date()

        # Filter trades created or updated today
        today_trades = Strategy.objects.filter(
            Q(created_on__date=today) | Q(updated_on__date=today)
        )
        print("today_trades::")
        print(today_trades)
        # # Calculate profit based on conditions
        profit = today_trades.aggregate(
            total_profit=Sum(
                Case(
                    When(is_active_50=True, book_50_status=True, then='profit_on_50'),
                    When(is_active_50=True, full_exit_status=True, then='profit_on_exist'),
                    When(is_active_50=False, full_exit_status=True, then='profit_on_full_exist_without_50_book'),
                    default=Value(0),
                    output_field=FloatField(),
                )
            )
        )['total_profit']
        print(profit)
        # Calculate loss if `current_sl_status` is True
        loss = today_trades.filter(current_sl_status=True).aggregate(
            total_loss=Sum('loss', default=0)
        )['total_loss']

        # Net Profit/Loss Calculation
        net_pnl = (profit or 0) - (loss or 0)

        response_data = {
            "total_profit": profit or 0,
            "total_loss": loss or 0,
            "net_pnl": net_pnl
        }

        return ok_response(data=response_data, message="Today's profit/loss calculated successfully.")


# OptionsChainView
class OptionsChainView(APIView):

    serializer_class = OptionMatchSerializer

    """ View for fetching and grouping option chain data based on historical highs and lows. """

    def get(self, request, *args, **kwargs):
        """ Handles GET request to fetch option chain data and categorize historical highs/lows into predefined ranges. """
        # Default date ranges
        to_date_default = (datetime.today() - timedelta(days=1)).strftime("%Y-%m-%d")
        from_date_default = (datetime.today() - timedelta(days=30)).strftime("%Y-%m-%d")

        # Extract parameters from request
        timeframe = request.GET.get("timeframe", "D")
        to_date = request.GET.get("todate", to_date_default)
        from_date = request.GET.get("fromdate", from_date_default)
        index = request.GET.get("index", "NSE:NIFTY50-INDEX")
        strikecount = int(request.GET.get("strikecount", 5))
        
       
        # Get active user demat account
        user_demat = UserDematAccount.objects.filter(
            is_active=True, broker__broker_name=Brokers.BrokerNames.FYERS
        ).first()
        if not user_demat:
            return error_response(status_code=400, message="No active user demat account found.")

        # Initialize Fyers API model
        fyers = fyersModel.FyersModel(
            client_id=user_demat.client_id, token=user_demat.access_token, is_async=False, log_path=""
        )

        # Predefined ranges (e.g., 0-10, 10-20, ..., 190-200)
        ranges = [(i, i + 10) for i in range(0, 200, 10)]
        all_matches = []
        
        # for index in indices:
        try:
            
            # Fetch option chain data
            response = self.fetch_option_chain(fyers, index, strikecount)
            
            # Extract call (CE) and put (PE) option symbols
            ce_symbols = [item['symbol'] for item in response if item['option_type'] == 'CE']
            pe_symbols = [item['symbol'] for item in response if item['option_type'] == 'PE']
            # print(ce_symbols)
            # Fetch grouped historical highs and lows
            ce_data = self.fetch_and_group_prices(fyers, ce_symbols, timeframe, from_date, to_date, ranges)
            pe_data = self.fetch_and_group_prices(fyers, pe_symbols, timeframe, from_date, to_date, ranges)

            all_matches.append({
                "index": index,
                "ce_data": ce_data,
                "pe_data": pe_data
            })

            
            filtered_ce_data = self.filter_data(all_matches[0]['ce_data'])
            filtered_pe_data = self.filter_data(all_matches[0]['pe_data'])

            ce_matches = self.check_symbol_matches(fyers, filtered_ce_data, all_matches[0]['index'], strikecount)
            pe_matches = self.check_symbol_matches(fyers, filtered_pe_data, all_matches[0]['index'], strikecount)

            # Combine CE and PE matches
            _all_matches = ce_matches + pe_matches

            # Now save each match into the database
            for item in _all_matches:
                # Extracting the required fields from the combined matches
                range_value = item.get("range")
                symbol = item.get("symbol")
                average_low = item.get("average_low")
                ltp = item.get("ltp")
                option_data = item.get("option_data")
                
                if option_data:
                    ask = option_data.get("ask")
                    bid = option_data.get("bid")
                    fytoken = option_data.get("fyToken")
                    ltpch = option_data.get("ltpch")
                    ltpchp = option_data.get("ltpchp")
                    oi = option_data.get("oi")
                    oich = option_data.get("oich")
                    oichp = option_data.get("oichp")
                    option_type = option_data.get("option_type")
                    prev_oi = option_data.get("prev_oi")
                    strike_price = option_data.get("strike_price")
                    volume = option_data.get("volume")
                
                    # Create the OptionMatch instance
                    option_match = OptionMatch(
                        index = index,
                        option_range=range_value,
                        average_low=average_low,
                        symbol=symbol,
                        ask=ask,
                        bid=bid,
                        fytoken=fytoken,
                        ltp=ltp,
                        ltpch=ltpch,
                        ltpchp=ltpchp,
                        oi=oi,
                        oich=oich,
                        oichp=oichp,
                        option_type=option_type,
                        prev_oi=prev_oi,
                        strike_price=strike_price,
                        volume=volume
                    )
                    
                    # Save the OptionMatch instance to the database
                    option_match.save()
                else:
                    print(f"No option data found for symbol {symbol}. Skipping.")

            queryset = self.get_queryset(request, index)
            grouped_data = self.group_by_symbol(queryset)

            return ok_response(data=grouped_data, message="Successfully retrieved all matches.")
        
        except Exception as e:
            all_matches.append({"index": index, "error": str(e)})
            return error_response(status_code=500, message="An error occurred.", error_details=str(e))    


    def get_queryset(self, request, index):
        # Get today's date
        today = timezone.now().date()

        # Fetch all OptionMatch objects created today
        queryset = OptionMatch.objects.filter(index=index, created_on__date=today)

        # Fetch symbol from query parameters
        symbol = request.GET.get('symbol', None)

        # Apply filtering if symbol is provided
        if symbol:
            queryset = queryset.filter(symbol__icontains=symbol)

        # Return the queryset after filtering
        return queryset    

    def group_by_symbol(self, queryset):
        # Step 1: Create a dictionary to hold grouped data
        symbol_groups = {}

        # Step 2: Loop through each OptionMatch object and group by symbol
        for option in queryset:
            # Initialize group if symbol is not in symbol_groups
            if option.symbol not in symbol_groups:
                symbol_groups[option.symbol] = {
                    'id': option.id,
                    'index': option.index,
                    'symbol': option.symbol,
                    'option_data': []
                }

            # Step 3: Prepare the option data dictionary
            option_data = {
                'range': option.option_range,
                'average_low': option.average_low,
                'ask': option.ask,
                'bid': option.bid,
                'fyToken': option.fytoken,
                'ltp': option.ltp,
                'ltpch': option.ltpch,
                'ltpchp': option.ltpchp,
                'oi': option.oi,
                'oich': option.oich,
                'oichp': option.oichp,
                'option_type': option.option_type,
                'prev_oi': option.prev_oi,
                'strike_price': option.strike_price,
                'symbol': option.symbol,
                'volume': option.volume,
                'index': option.symbol.split(":")[0],
                'created_on': option.created_on,
            }

            # Step 4: Add the option data to the appropriate symbol group
            symbol_groups[option.symbol]['option_data'].append(option_data)

        # Step 5: Convert symbol_groups to a list and return
        return list(symbol_groups.values())    

    def filter_data(self, data):
        
        """
        Filters the data to include only those entries where average_low > 0.
        """
        return {
            range_key: {
                'average_low': range_value['average_low'],
                'symbols': range_value['symbols']
            }
            for range_key, range_value in data.items() if range_value['average_low'] > 0
        }

    # ds
    def check_symbol_matches(self, fyers, data, index, strikecount):
       
        result_data = []

        option_data = {"symbol": index, "strikecount": strikecount, "timestamp": ""}
        response = fyers.optionchain(data=option_data)

        if response['code'] == 200:
            options_chain = response['data']['optionsChain']
           
            # # Loop through each range in the data
            for range_key, range_value in data.items():
                average_low = range_value['average_low']
                
                # Loop through the options chain data
                for option in options_chain:
                    ltp = option['ltp']
                    symbol = option['symbol']
                        
                    # Check if the average_low is within the buffer range of 5 points of the LTP
                    if (ltp - 5 <= average_low <= ltp + 5):
                        # Append the result with the full data for the matching symbol
                        result_data.append({
                            'range': range_key,
                            'symbol': symbol,
                            'average_low': average_low,
                            'ltp': ltp,
                            'option_data': option,
                            'index': index,
                        })
            else:
                print(f"Error fetching data for symbol {range_key}: {response['message']}")
    
        return result_data        

   
        
    def fetch_option_chain(self, fyers, index, strikecount):
        """ Fetches option chain data for a given index. """
        data = {
            "symbol": index,
            "strikecount": strikecount,
            "timestamp": ""
        }
        try:
            response = fyers.optionchain(data=data)
            if 'data' in response and 'optionsChain' in response['data']:
                return response['data']['optionsChain']
            return None
        except Exception as e:
            print(f"Error fetching option chain for {index}: {e}")
            return None

    def fetch_and_group_prices(self, fyers, symbols, timeframe, from_date, to_date, ranges):
        """ 
        Fetches historical high and low prices for symbols and groups them into predefined ranges. 
        Each range contains the list of symbols and their respective highs & lows.
        """
        range_groups = {f"{r[0]}-{r[1]}": {"average_low": 0, "average_high": 0, "symbols": {}} for r in ranges}

        for symbol in symbols:
            try:
                data = {
                    "symbol": symbol,
                    "resolution": timeframe,
                    "date_format": 1,
                    "range_from": from_date,
                    "range_to": to_date,
                    "cont_flag": "1"
                }

                response = fyers.history(data=data)
                # print("response")
                # print(symbol)
                # print(response)
                if "candles" in response:
                    lows = [candle[3] for candle in response["candles"]]
                    highs = [candle[2] for candle in response["candles"]]
                    # print(symbol)

                    for low, high in zip(lows, highs):
                        # print(low)
                        for low_range in ranges:
                            range_key = f"{low_range[0]}-{low_range[1]}"
                            if low_range[0] <= low <= low_range[1]:
                                if symbol not in range_groups[range_key]["symbols"]:
                                    range_groups[range_key]["symbols"][symbol] = {"lows": [], "highs": []}
                                range_groups[range_key]["symbols"][symbol]["lows"].append(low)
                            
                            if low_range[0] <= high <= low_range[1]:
                                if symbol not in range_groups[range_key]["symbols"]:
                                    range_groups[range_key]["symbols"][symbol] = {"lows": [], "highs": []}
                                range_groups[range_key]["symbols"][symbol]["highs"].append(high)

            except Exception as e:
                print(f"Error fetching history for {symbol}: {e}")

        # Calculate averages for each range
        for range_key, group in range_groups.items():
            all_lows = [low for symbol in group["symbols"] for low in group["symbols"][symbol]["lows"]]
            all_highs = [high for symbol in group["symbols"] for high in group["symbols"][symbol]["highs"]]

            group["average_low"] = round(sum(all_lows) / len(all_lows), 2) if all_lows else 0
            group["average_high"] = round(sum(all_highs) / len(all_highs), 2) if all_highs else 0

        return range_groups    
    
    

# Get Strategy
class GetMainIndicess(generics.RetrieveAPIView):

    serializer_class = MainIndexSerializer    
    
    def get_queryset(self):
        return MainIndex.objects.filter()
    
    def get(self, request, *args, **kwargs):
        
        try:
            instance = self.get_object()
        except Exception as e:
           return error_response(status_code=404, message="Index not found.", error_details=str(e))

        serializer = self.get_serializer(instance)
        response_data = serializer.data
        return ok_response(data=response_data, message="Successfully get indices.")    

class GetMainIndices(generics.ListAPIView):

    # authentication_classes = [JWTAuthentication]
    # permission_classes = (IsAuthenticated,)
    
    serializer_class = MainIndexSerializer
    
    def get_queryset(self):
        queryset = MainIndex.objects.filter(is_active=True)
        
        symbol = self.request.query_params.get('symbol', None)
        
        if any([symbol]):
            filter_kwargs = {}
            
            if symbol is not None:
                filter_kwargs['symbol__istartswith'] = symbol
                
                
            return queryset.filter(**filter_kwargs)
        
        return queryset    



# View Orders
class ViewCopyTradingOrders(generics.ListAPIView):
    
    serializer_class = CopyTradingOrdersSerializer
    
    def get_queryset(self):
        queryset = CopyTradingrOrderLogs.objects.all().order_by('-id')
        
        symbol = self.request.query_params.get('symbol', None)
        
        if any([symbol]):
            filter_kwargs = {}
            
            if symbol is not None:
                filter_kwargs['symbol__istartswith'] = symbol
                
            return queryset.filter(**filter_kwargs)
        
        return queryset
    
# Get GetOrderLogs
class GetCopyTradingOrderLogs(generics.RetrieveAPIView):
    serializer_class = CopyTradingOrdersSerializer    
    lookup_field = 'id'

    def get_queryset(self):
        # Fetch the symbol from the URL parameters
        id = self.kwargs.get('id')  
        print("id::::::::::::")
        print(id)
        return CopyTradingrOrderLogs.objects.filter(id=id).all()

    def get(self, request, *args, **kwargs):
        try:
            
            instance = self.get_object()
        except Exception as e:
            return error_response(status_code=404, message="Log not found.", error_details=str(e))

        # Serialize the data
        serializer = self.get_serializer(instance)
        response_data = serializer.data

        # Return the successful response
        return ok_response(data=response_data, message="Successfully get log.")
                        