from rest_framework import serializers

from .models import Strategy

class StrategySerializer(serializers.ModelSerializer):
    
    class Meta:
        fields = ('id', 'indice', 'symbol', 'signal', 'order_type', 'derivative_type', 'entry',
                  'sl_first', 'target', 'sl_second', 'full_exit', 'book_50', 'buy_status', 'book_50_status',
                  'current_sl_status', 'full_exit_status', 'current_quantity', 'is_active_50', 'quantity',
                  'freeze_qty', 'lot_size', 'capital', 'loop','is_active',
                  )
        model = Strategy

