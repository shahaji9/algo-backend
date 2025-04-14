from rest_framework import serializers

from .models import Strategy, Orders, MultiOrdersLogs, BrokerOrderLogs, ClientOrders, OptionMatch,MainIndex,CopyTradingrOrderLogs

# StrategySerializer
class StrategySerializer(serializers.ModelSerializer):

    buy_status_color_status = serializers.SerializerMethodField()
    book_50_status_color_status = serializers.SerializerMethodField()
    current_sl_status_color_status = serializers.SerializerMethodField()
    full_exit_status_color_status = serializers.SerializerMethodField()
    row_color = serializers.SerializerMethodField()
    
    class Meta:
        fields = ('id', 'indice', 'symbol', 'signal', 'order_type', 'derivative_type', 'entry', 'sl_first', 'target', 'sl_second', 'full_exit', 'book_50', 
                'buy_status', 'book_50_status', 'current_sl_status', 'full_exit_status', 
                'current_quantity', 'is_active_50', 'quantity', 'freeze_qty', 'lot_size', 'capital', 'loop', 'is_active', 
                'buy_status_color_status', 'book_50_status_color_status', 'current_sl_status_color_status', 'full_exit_status_color_status','row_color'
        )

        model = Strategy

    def get_buy_status_color_status(self, obj):
        # Determines the color based on the buy_status field
        if obj.buy_status:
            return "#008055"  # Active buy signal
        else:
            return "#FF5555"  # No buy signal or buy failed

    def get_book_50_status_color_status(self, obj):
        # Determines the color based on the book_50_status field
        if obj.book_50_status:
            return "#008055"  # Book 50% completed or in good status
        elif obj.book_50_status is None:  # If it's undefined or unknown status
            return "#959595"  # Pending or in-progress status
        else:
            return "#FF5555"  # Book is not 50% or failed to meet 50% condition

    def get_current_sl_status_color_status(self, obj):
        # Determines the color based on the current_sl_status field
        if obj.current_sl_status:
            return "#008055"  # Stop loss (SL) is effectively active
        elif obj.current_sl_status is None:  # If stop loss status is uncertain
            return "#959595"  # Pending or unclear SL status
        else:
            return "#FF5555"  # Stop loss has failed or triggered in a loss situation

    def get_full_exit_status_color_status(self, obj):
        # Determines the color based on the full_exit_status field
        if obj.full_exit_status:
            return "#008055"  # Full exit reached successfully
        elif obj.full_exit_status is None:  # If exit status is unknown or not yet triggered
            return "#959595"  # Waiting for exit or unclear status
        else:
            return "#FF5555"  # Full exit has not been reached or strategy is still active in a losing state

    def get_row_color(self,obj):
        
        
        if obj.current_sl_status:
            return "#fca5a5"   
        if obj.book_50_status and obj.full_exit_status:
            return "#e9d5ff"
        if obj.full_exit_status:
            return "#bfdbfe"
        if obj.book_50_status:
            return "#fef9c3"   
        if obj.buy_status:
            return "#bbf7d0"
        if obj.signal == "BUY":
            return "#a7f3d0"
        
        return "#e4e4e7"    
        
        

# OrdersSerializer
class OrdersSerializer(serializers.ModelSerializer):
    row_color = serializers.SerializerMethodField()
    class Meta:
        fields = ('id', 'signal', 'symbol', 'quantity', 'live_ltp', 'when_called', 'row_color','order_data', 'created_on')
        model = Orders
    
    def get_row_color(self,obj):
        
        if obj.when_called == "SL_SECOND":
            return "#fca5a5"
        # if obj.when_called == "book_50" and obj.when_called == "full_exit":
        #     return "#e9d5ff"
        if obj.when_called == "full_exit":
            return "#bfdbfe"
        if obj.when_called == "book_50":
            return "#fef9c3"
        if obj.when_called == "buy":
            return "#bbf7d0"
        if obj.when_called == "SL_FIRST":
            return "#fecaca"
         
            

# MultiOrdersLogsSerializer
class MultiOrdersLogsSerializer(serializers.ModelSerializer):

    class Meta:
        fields = ('id', 'signal', 'symbol', 'quantity', 'live_ltp', 'when_called', 'order_data', 'created_on')
        model = MultiOrdersLogs 
               
# BrokerOrdersLogsSerializer
class BrokerOrdersLogsSerializer(serializers.ModelSerializer):

    class Meta:
        fields = ('id', 'order_id','client_id', 'message','order_type','symbol', 'order_qty', 'live_ltp', 'when_called', 'order_data','order_time')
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


# OptionMatchSerializer
class OptionMatchSerializer(serializers.ModelSerializer):

    created_on = serializers.DateTimeField(format='%d-%m-%Y %H:%M:%S')

    class Meta:
        fields = ('id', 'index', 'option_range', 'average_low', 'symbol', 'ask', 'bid', 'fytoken', 'ltp', 'ltpch', 'oi',
                  'oich', 'oichp', 'option_type', 'prev_oi', 'strike_price', 'volume', 'created_on', 'updated_on')
        
        model = OptionMatch


# OptionMatchSerializer
class MainIndexSerializer(serializers.ModelSerializer):

    class Meta:
        fields = ('id', 'symbol','is_active','created_on', 'updated_on')
        model = MainIndex

       

# OrdersSerializer
class CopyTradingOrdersSerializer(serializers.ModelSerializer):

    class Meta:
        fields = ('id', 'broker', 'client_id', 'order_id', 'message', 'order_type', 'symbol','order_qty','live_ltp','when_called' ,'order_time','order_data')
        model = CopyTradingrOrderLogs        