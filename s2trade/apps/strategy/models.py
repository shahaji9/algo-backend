import json
from django.db import models
from s2trade.apps.broker.models import IndicesMaster
from s2trade.settings import redis_client
from datetime import datetime

class Strategy(models.Model):
    
    class SignalChoices(models.TextChoices):
        BUY = 'BUY', 'BUY'
        SELL = 'SELL', 'SELL'

    class OrderType(models.TextChoices):
        LIMIT = 'LIMIT', 'LIMIT'
        MARKET = 'MARKET', 'MARKET'    
        SLM = 'SL-M', 'SL-M'    
        SLL = 'SL-L', 'SL-L'    

    class DerivativeType(models.TextChoices):
        OPTION = 'OPTION', 'OPTION'
        FUTURE = 'FUTURE', 'FUTURE'    
       
    indice = models.ForeignKey(IndicesMaster, related_name="indices", on_delete=models.PROTECT)    

    # Trading Parameters
    symbol = models.CharField(max_length=100, blank=True, null=True, unique=True)
    signal = models.CharField(max_length=20, choices=SignalChoices.choices, blank=True, null=True)
    order_type = models.CharField(max_length=20, choices=OrderType.choices, blank=True, null=True)
    derivative_type = models.CharField(max_length=20, choices=DerivativeType.choices, default=DerivativeType.OPTION, blank=True, null=True)
    entry = models.FloatField(blank=True, null=True, default = 0.00)
    sl_first = models.FloatField(blank=True, null=True, default = 0.00)
    target = models.FloatField(blank=True, null=True, default = 0.00)
    sl_second = models.FloatField(blank=True, null=True, default = 0.00)
    full_exit = models.FloatField(blank=True, null=True, default = 0.00)
    book_50 = models.FloatField(blank=True, null=True, default = 0.00)

    # Status & Control Flags
    buy_status = models.BooleanField(blank=True, null=True)
    book_50_status = models.BooleanField(blank=True, null=True)
    current_sl_status = models.BooleanField(blank=True, null=True)
    full_exit_status = models.BooleanField(blank=True, null=True)
    current_quantity_status = models.BooleanField(blank=True, null=True)
    is_active_50 = models.BooleanField(default=True, null=True)

    # Position Management
    quantity = models.IntegerField(blank=True, null=True)
    freeze_qty = models.IntegerField(blank=True, null=True)
    lot_size = models.IntegerField(blank=True, null=True)
    capital = models.FloatField(blank=True, null=True, default = 0.00)

    loop = models.BooleanField(blank=True, null=True)

    # Real-Time Market Data
    live_ltp = models.FloatField(blank=True, null=True)

    # Timestamps
    created_on = models.DateTimeField(auto_now_add=True, null=True)
    updated_on = models.DateTimeField(auto_now=True, null=True)

    # manage entry
    is_active = models.BooleanField(default=True)

    def save(self, *args, **kwargs):

        if self.indice:
                # Assuming you want to pull quantity, freeze_qty, and lot_size from 'indice'
                self.quantity = self.indice.lot  # or set the appropriate value from IndicesMaster model
                self.freeze_qty = self.indice.freeze_qty  # or the appropriate value from IndicesMaster model
                self.lot_size = self.indice.lot_size

        # Save the model instance first to ensure the DB fields are persisted

        if not self.is_active:
            redis_client.delete(f"SYMBOL_{self.symbol}")
        
        super().save(*args, **kwargs)
        if self.is_active:
            # Create a dictionary for relevant fields
            strategy_data = {
                'symbol': self.symbol,
                'signal': self.signal,
                'order_type': self.order_type,
                'derivative_type': self.derivative_type,
                'entry': self.entry,
                'sl_first': self.sl_first,
                'target': self.target,
                'sl_second': self.sl_second,
                'full_exit': self.full_exit,
                'book_50': self.book_50,
                'buy_status': self.buy_status,
                'book_50_status': self.book_50_status,
                'current_sl_status': self.current_sl_status,
                'full_exit_status': self.full_exit_status,
                'current_quantity_status': self.current_quantity_status,
                'is_active_50': self.is_active_50,
                'quantity': self.quantity,
                'freeze_qty': self.freeze_qty,
                'lot_size': self.lot_size,
                'capital': self.capital,
                'loop': self.loop,
            }

            # Convert the dictionary to a JSON string
            strategy_data_json = json.dumps(strategy_data)

            # Store the serialized string in Redis with the symbol as the key
            redis_client.set(f"SYMBOL_{self.symbol}", strategy_data_json)
    def to_dict(self):
        """
        Converts the model instance to a dictionary.
        """

        def convert_datetime(value):
            return value.isofromat() if isinstance(value, datetime) else value
        
        return {
            'symbol': self.symbol,
            'signal': self.signal,
            'order_type': self.order_type,
            'derivative_type': self.derivative_type,
            'entry': self.entry,
            'sl_first': self.sl_first,
            'target': self.target,
            'sl_second': self.sl_second,
            'full_exit': self.full_exit,
            'book_50': self.book_50,
            'buy_status': self.buy_status,
            'book_50_status': self.book_50_status,
            'current_sl_status': self.current_sl_status,
            'full_exit_status': self.full_exit_status,
            'current_quantity_status': self.current_quantity_status,
            'is_active_50': self.is_active_50,
            'quantity': self.quantity,
            'freeze_qty': self.freeze_qty,
            'lot_size': self.lot_size,
            'capital': self.capital,
            'loop': self.loop,
            'live_ltp': self.live_ltp,
            'created_on': convert_datetime(self.created_on),
            'updated_on': convert_datetime(self.updated_on),
            'is_active': self.is_active,
        }
    
    def delete(self, *args, **kwargs):

        redis_client.delete(f"SYMBOL_{self.symbol}")
        super().delete(*args, **kwargs)

    def __str__(self):
        return self.symbol

# class Orders    
class Orders(models.Model):
    signal = models.CharField(max_length=250, blank=True, null=True)
    symbol = models.CharField(max_length=100, blank=True, null=True)
    quantity = models.IntegerField(blank=True, null=True)
    live_ltp = models.FloatField(blank=True, null=True)
    when_called = models.CharField(max_length=250, blank=True, null=True)
    order_data = models.JSONField()
    is_active = models.BooleanField(default=True)
    created_on = models.DateTimeField(auto_now_add=True, null=True)
    updated_on = models.DateTimeField(auto_now=True, null=True)

    def __str__(self):
        return self.symbol    