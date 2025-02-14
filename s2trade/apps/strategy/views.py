import os
import pickle
import pandas as pd
from rest_framework import generics
from rest_framework.views import APIView


from .serializers import (StrategySerializer, OrdersSerializer, MultiOrdersLogsSerializer,BrokerOrdersLogsSerializer, 
                          ClientOrdersLogsSerializer, PickleDataSerializer,)
from .models import Strategy, Orders, MultiOrdersLogs,BrokerOrderLogs,ClientOrders
from s2trade.apps.broker.models import IndicesMaster
from s2trade.apps.utils import ok_response, error_response

# import Auth
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication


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


# Create Strategy
class CreateStrategy(generics.CreateAPIView):
    serializer_class = StrategySerializer

    def get_queryset(self):
        return Strategy.objects.all()

    def create(self, request, *args, **kwargs):
        # Get the input data from the request
        data = request.data

        symbol = data.get('strategies', [{}])[0].get('symbol', '')
        indice = data.get('strategies', [{}])[0].get('indice', '')

        if not indice:
            return error_response(status_code=404, message="Indice not found.", error_details=symbol)

        if not symbol:
            return error_response(status_code=404, message="Symbol not found.", error_details=symbol)
        
        # Retrieve the indice object
        indice_obj = IndicesMaster.objects.filter(id=indice).first()

        # Check if a strategy with this symbol already exists
        strategy_obj = Strategy.objects.filter(symbol=symbol).first()

        if strategy_obj:
            # If strategy exists, update it
            strategy_obj.indice = indice_obj
            strategy_obj.save()
            action = "updated"
        else:
            # If strategy doesn't exist, create a new one
            strategy_obj = Strategy(indice=indice_obj, symbol=symbol)
            strategy_obj.save()
            action = "created"

        # Folder path for pickle file
        folder_path = 'picklefile'
        if not os.path.exists(folder_path):
            os.makedirs(folder_path)

        # Path for the pickle file based on the symbol
        pickle_file_path = os.path.join(folder_path, f'{symbol}.pkl')

        # Get strategies from the request
        strategies = data.get("strategies")

        # Create a pandas DataFrame from the list of strategies
        df = pd.DataFrame(strategies)

        # If pickle file exists, remove it before saving new data
        if os.path.exists(pickle_file_path):
            os.remove(pickle_file_path)

        # Save the new DataFrame as a pickle file, replacing the old one
        df.to_pickle(pickle_file_path)

        # Return a success response with the action performed (created/updated)
        return ok_response(data=symbol, message=f"Strategy {action} and saved as new DataFrame pickle successfully.")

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
