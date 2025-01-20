from rest_framework import generics

from .serializers import StrategySerializer
from .models import Strategy
from s2trade.apps.utils import ok_response, error_response

# View Strategy
class ViewStrategy(generics.ListAPIView):
    
    serializer_class = StrategySerializer
    
    def get_queryset(self):
        queryset = Strategy.objects.filter(is_active=True)
        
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
        return Strategy.objects.filter(is_active=True)
    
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
        return Strategy.objects.filter(is_active=True)
    
    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        return ok_response(data=response.data, message="Strategy create successfully .")
    
# Update Strategy    
class UpdateStrategy(generics.RetrieveUpdateAPIView):
    serializer_class = StrategySerializer

    def get_queryset(self):
        return Strategy.objects.filter(is_active=True)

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
        return Strategy.objects.filter(is_active=True)
   
    def delete(self, request, *args, **kwargs):
        
        try:
            instance = self.get_object()
        except Exception as e:
           return error_response(status_code=404, message="Strategy not found.", error_details=str(e))


        instance.is_active=False
        instance.save()
        serializer = self.get_serializer(instance)
        
        return ok_response(data=serializer.data, message="Successfully delete strategy.")   