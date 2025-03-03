import os
import pickle
import pandas as pd
from rest_framework import generics
from rest_framework.views import APIView

from fyers_apiv3 import fyersModel

# Import serializers
from .serializers import (
    StrategySerializer, OrdersSerializer, MultiOrdersLogsSerializer, BrokerOrdersLogsSerializer,
    ClientOrdersLogsSerializer, PickleDataSerializer
)

# Import models
from .models import Strategy, Orders, MultiOrdersLogs, BrokerOrderLogs, ClientOrders, MainIndex
from s2trade.apps.broker.models import IndicesMaster, Brokers, UserDematAccount

# Import utilities and responses
from s2trade.apps.utils import ok_response, error_response

# Import Auth and permissions
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication


from django.utils.timezone import now
from django.db.models import Sum, Case, When, Value, FloatField, Q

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



# OptionsMatchView
class OptionsMatchView(APIView):

    def get(self, request, *args, **kwargs):

        symbols = list(MainIndex.objects.filter(is_active=True).values_list('symbol', flat=True))

        buffer_range = 5
        csv_file = "data.csv"

        if not symbols:
            return error_response(status_code=400, message="Symbols list is required..", error_details=str("Symbols list is required."))

        user_d = UserDematAccount.objects.filter(is_active=True).first()
        client_id = user_d.client_id  
        access_token = user_d.access_token 

        fyers = fyersModel.FyersModel(client_id=client_id, token=access_token, is_async=False, log_path="")

        all_matches = []

        # Loop through each symbol in the symbols list
        for symbol in symbols:
            data = {
                "symbol": symbol,
                "strikecount": 1,
                "timestamp": ""  # Timestamp is optional, can be added if necessary
            }

            try:
                # Fetch options chain data for the current symbol
                response = fyers.optionchain(data=data)

                print(response)

                # Check if response contains optionsChain data
                if 'data' in response and 'optionsChain' in response['data']:
                    options_chain = response['data']['optionsChain']
                    # Match the options with the CSV data
                    matched_options = self.match_options_with_entry_from_csv(csv_file, options_chain, buffer_range)
                    all_matches.extend(matched_options)

                else:
                    all_matches.append({"symbol": symbol, "error": "No options chain data found"})

            except Exception as e:
                all_matches.append({"symbol": symbol, "error": str(e)})

        return ok_response(data=all_matches, message="Successfully get all matches.")
        

    def match_options_with_entry_from_csv(self, csv_file, options_chain, buffer_range):
        df = pd.read_csv(csv_file)  # Read the CSV file
        matches = []

        # Loop through the DataFrame (which contains the entry values)
        for index, row in df.iterrows():
            entry_value = row['entry']

            # Check options in the options chain
            for option in options_chain:
                ltp = option['ltp']

                # Check if LTP is greater than 5 and is within ±5 of the entry value
                if ltp > 5 and (entry_value - buffer_range <= ltp <= entry_value + buffer_range):
                    # Option matches, append it to the matches list
                    matches.append({
                        'entry_value': entry_value,
                        'ltp': ltp,
                        'option': option
                    })

        return matches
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
