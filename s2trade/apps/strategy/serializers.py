from rest_framework import serializers

from .models import Strategy, Orders, MultiOrdersLogs,BrokerOrderLogs,ClientOrders

# StrategySerializer
class StrategySerializer(serializers.ModelSerializer):
    
    class Meta:
        fields = ('id', 'indice', 'symbol', 'signal', 'order_type', 'derivative_type', 'entry',
                  'sl_first', 'target', 'sl_second', 'full_exit', 'book_50', 'buy_status', 'book_50_status',
                  'current_sl_status', 'full_exit_status', 'current_quantity', 'is_active_50', 'quantity',
                  'freeze_qty', 'lot_size', 'capital', 'loop','is_active',
                  )
        model = Strategy


# OrdersSerializer
class OrdersSerializer(serializers.ModelSerializer):

    class Meta:
        fields = ('id', 'signal', 'symbol', 'quantity', 'live_ltp', 'when_called', 'order_data', 'created_on')
        model = Orders

# MultiOrdersLogsSerializer
class MultiOrdersLogsSerializer(serializers.ModelSerializer):

    class Meta:
        fields = ('id', 'signal', 'symbol', 'quantity', 'live_ltp', 'when_called', 'order_data', 'created_on')
        model = MultiOrdersLogs 
               
# BrokerOrdersLogsSerializer
class BrokerOrdersLogsSerializer(serializers.ModelSerializer):

    class Meta:
        fields = ('id', 'order_id','client_id', 'message','order_type','symbol', 'order_qty', 'live_ltp', 'when_called', 'order_data')
        model = BrokerOrderLogs        
        
# OrdersSerializer
class ClientOrdersLogsSerializer(serializers.ModelSerializer):

    class Meta:
        fields = ('id','client_id', 'signal', 'symbol', 'quantity', 'live_ltp', 'when_called', 'order_data', 'created_on')
        model = ClientOrders
        
        
# PickleDataSerializer
class PickleDataSerializer(serializers.Serializer):
    data = serializers.DictField()

    def to_representation(self, instance):
        """
        Customize how data is represented. For a dictionary, simply return the dictionary.
        """
        if isinstance(instance, dict):
            return instance
        return super().to_representation(instance)
