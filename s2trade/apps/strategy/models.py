import os
import json
import math
from django.db import models
from s2trade.apps.broker.models import IndicesMaster
from s2trade.settings import redis_client, redis_client_2
from s2trade.apps.broker.models import UserDematAccount

# Strategy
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

    # Foreign Key for IndicesMaster
    indice = models.ForeignKey(IndicesMaster, related_name="indices", on_delete=models.PROTECT)
    
    # Trading Parameters
    symbol = models.CharField(max_length=100, blank=True, null=True, unique=True)
    exch_token = models.CharField(max_length=100, blank=True, null=True)
    signal = models.CharField(max_length=20, choices=SignalChoices.choices, blank=True, null=True)
    order_type = models.CharField(max_length=20, choices=OrderType.choices, blank=True, null=True)
    derivative_type = models.CharField(max_length=20, choices=DerivativeType.choices, default=DerivativeType.OPTION, blank=True, null=True)
    capital = models.FloatField(blank=True, null=True, default=0.00)
    is_active_50 = models.BooleanField(default=True, null=True)

    sl_first = models.FloatField(blank=True, null=True, default=0.00)
    entry = models.FloatField(blank=True, null=True, default=0.00)
    sl_second = models.FloatField(blank=True, null=True, default=0.00)
    book_50 = models.FloatField(blank=True, null=True, default=0.00)
    target = models.FloatField(blank=True, null=True, default=0.00)    
    full_exit = models.FloatField(blank=True, null=True, default=0.00)
    
    # Status & Control Flags
    buy_status = models.BooleanField(blank=True, null=True)
    book_50_status = models.BooleanField(blank=True, null=True)
    current_sl_status = models.BooleanField(blank=True, null=True)
    full_exit_status = models.BooleanField(blank=True, null=True)

    quantity = models.IntegerField(blank=True, null=True)
    current_quantity = models.IntegerField(blank=True, null=True)
    
    # Position Management
    lot_size = models.IntegerField(blank=True, null=True)
    freeze_qty = models.IntegerField(blank=True, null=True)
    buffer_value = models.FloatField(blank=True, null=True, default=0.00)

    calculate_status = models.BooleanField(default=False)

    loss = models.FloatField(blank=True, null=True)
    profit_on_50 = models.FloatField(blank=True, null=True)
    second_sl_loss = models.FloatField(blank=True, null=True)
    profit_on_exist = models.FloatField(blank=True, null=True)
    profit_on_full_exist_without_50_book = models.FloatField(blank=True, null=True)
    
    loop = models.BooleanField(blank=True, null=True)

    broker_json = models.JSONField(default=dict, null=True, blank=True)

    # Timestamps
    created_on = models.DateTimeField(auto_now_add=True, null=True)
    updated_on = models.DateTimeField(auto_now=True, null=True)

    # Manage entry
    strategy_active = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    subscribe_status = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        if self.strategy_active:    
            if not self.calculate_status:
                # Fetch related indice data before save
                if self.indice:
                    self.freeze_qty = self.indice.freeze_qty
                    self.lot_size = self.indice.lot_size
                    self.buffer_value = self.indice.buffer_value

                # Calculate quantity before saving the model
                self.quantity = (self.capital // (self.entry * self.indice.lot_size)) * self.indice.lot_size
                
                self.current_quantity = self.quantity
            
                self.profit_on_exist = (self.target - self.entry)* ( self.current_quantity // 2 )
            
                self.second_sl_loss = (self.sl_second - self.entry) * ( self.current_quantity // 2 )
            
                self.profit_on_50 = (self.book_50 - self.entry)*( self.current_quantity // 2  )
                
                self.loss = (self.entry - self.sl_first) * ( self.current_quantity)   
            
                self.profit_on_full_exist_without_50_book = (self.target - self.entry) * (self.current_quantity)
                
                if self.indice.exchange == "MCX":
                    self.quantity = self.quantity // self.indice.lot_size
                    self.current_quantity = self.quantity   
                        
                self.calculate_status = True
        
        # Save the model instance to the database
        super().save(*args, **kwargs)

        if self.strategy_active:
            if self.book_50_status == None:
                print("*"*100)
                for user_account in UserDematAccount.objects.filter(is_active=True).all():
                    # Check if strategy is active for the user
                    if self.is_active:
                        # Calculate the capital to use based on user's fund and used percentage
                        capital_to_use = (user_account.fund * (user_account.used_percentage or 100)) / 100

                        # Calculate the quantity for the user
                        quantity = (capital_to_use // (self.entry * self.indice.lot_size)) * self.indice.lot_size

                        # If the exchange is "MCX", adjust the quantity
                        if self.indice.exchange == "MCX":
                            user_quantity = quantity // self.indice.lot_size
                            user_current_quantity = user_quantity

                        else:
                            # If it's not MCX, directly assign the calculated quantity
                            user_quantity = quantity
                            user_current_quantity = quantity
                        

                        # Prepare the strategy data for the user
                        new_strategy = {
                            'symbol': self.symbol,
                            'entry': self.entry,
                            'quantity': int(user_quantity),
                            'current_quantity': int(user_current_quantity),
                            'capital_used': capital_to_use,
                        }

                        # Check if the strategies is a list and initialize it if it's None
                        if not isinstance(user_account.strategies, list):
                            user_account.strategies = []

                        # Check if the strategy already exists for this user by symbol
                        strategy_exists = False
                        for strategy in user_account.strategies:
                            if strategy['symbol'] == self.symbol and strategy['entry'] == self.entry:

                                # If the strategy exists, update it
                                strategy['entry'] = self.entry
                                strategy['quantity'] = int(user_quantity)
                                strategy['current_quantity'] = int(user_current_quantity)
                                strategy['capital_used'] = capital_to_use
                                strategy_exists = True
                                break

                        # If the strategy doesn't exist, add it
                        if not strategy_exists:
                            user_account.strategies.append(new_strategy)

                        # Save the updated user account after adding or updating the strategy
                        user_account.save()
                

        # If the strategy is active, store the strategy data in Redis
        if self.is_active:
            # Create a dictionary for relevant fields
            strategy_data = self.to_dict()

            # Convert the dictionary to a JSON string
            strategy_data_json = json.dumps(strategy_data)

            # Store the serialized string in Redis with the symbol as the key
            redis_client.set(f"SYMBOL_{self.symbol}", strategy_data_json)

            redis_client.sadd('active_symbols', self.symbol)  # Add to active set
            redis_client.srem('inactive_symbols', self.symbol) 
        else:
            redis_client.sadd('inactive_symbols', self.symbol)  # Add to inactive set
            redis_client.srem('active_symbols', self.symbol)  # Remove from active set

    def to_dict(self):
        """
        Converts the model instance to a dictionary for serialization.
        """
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
            'quantity': self.quantity,  
            'current_quantity': self.current_quantity,  # Updated quantity
            'is_active_50': self.is_active_50,
            'quantity': self.quantity,
            'freeze_qty': self.freeze_qty,
            'lot_size': self.lot_size,
            'capital': self.capital,
            'buffer_value':self.buffer_value,
            'loop': self.loop,
            'broker_json': self.broker_json,
            'strategy_active': self.strategy_active,
            'is_active': self.is_active,
        }

    def delete(self, *args, **kwargs):

        for user_account in UserDematAccount.objects.filter(is_active=True).all():
            # Check if the strategies field is a list
            if isinstance(user_account.strategies, list):
                # Filter out the strategy with the matching symbol using list comprehension
                updated_strategies = [
                    strategy for strategy in user_account.strategies if strategy.get('symbol') != self.symbol
                ]

                # If the strategies have changed, update and save the user account
                if updated_strategies != user_account.strategies:
                    user_account.strategies = updated_strategies
                    user_account.save()

        # Construct the path for the pickle file
        pickle_file_path = os.path.join('picklefile', f'{self.symbol}.pkl')

        # Delete the pickle file if it exists
        if os.path.exists(pickle_file_path):
            os.remove(pickle_file_path)
            print(f"Deleted pickle file: {pickle_file_path}")
        
        # Delete related Redis entry when deleting the strategy
        redis_client.delete(f"SYMBOL_{self.symbol}")

        # Update Redis active/inactive sets
        if self.is_active:
            redis_client.srem('active_symbols', self.symbol)
        else:
            redis_client.srem('inactive_symbols', self.symbol)

        # Call the superclass delete method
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


class MultiOrdersLogs(models.Model):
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
    
    
# BrokerOrderLogs
class BrokerOrderLogs(models.Model):
    
    order_id = models.CharField(max_length=100,null=True,blank=True) 
    broker = models.CharField(max_length=100,null=True,blank=True) 
    client_id = models.CharField(max_length=100) 
    message = models.TextField()  
    order_type = models.CharField(max_length=30, null=True, blank=True)
    symbol = models.CharField(max_length=20)
    order_qty = models.DecimalField(max_digits=10, decimal_places=2)
    live_ltp = models.DecimalField(max_digits=10, decimal_places=2) 
    when_called = models.CharField(max_length=30, null=True, blank=True) 
    order_time = models.DateTimeField(auto_now_add=True) 
    order_data = models.JSONField() 

    def __str__(self):
        return f"Order Log {self.order_id} - {self.symbol} ({self.order_type})"

    class Meta:
        verbose_name = 'Broker Order Log'
        verbose_name_plural = 'Broker Order Logs'
        ordering = ['-id']



# class SymbolData
class SymbolData(models.Model):
    ex_symbol = models.CharField(max_length=100)
    ex_sym_name = models.CharField(max_length=100)
    strike_price = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.ex_symbol} - {self.ex_sym_name}"
    

# class MainIndex
class MainIndex(models.Model):
    symbol = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
    created_on = models.DateTimeField(auto_now_add=True, null=True)
    updated_on = models.DateTimeField(auto_now=True, null=True)

    def save(self, *args, **kwargs):
        redis_key = f"INDEX_SYMBOL_{self.id}_{self.symbol}"
        redis_client_2.set(redis_key, self.symbol)
        
        # Update Redis active/inactive sets
        if self.is_active:
            redis_client_2.sadd('active_symbols', self.symbol)
            redis_client_2.srem('inactive_symbols', self.symbol)
        else:
            redis_client_2.sadd('inactive_symbols', self.symbol)
            redis_client_2.srem('active_symbols', self.symbol)

        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        # Delete related Redis entry and update active/inactive sets
        redis_key = f"INDEX_SYMBOL_{self.id}_{self.symbol}"
        redis_client_2.delete(redis_key)
        
        # Update Redis active/inactive sets
        if self.is_active:
            redis_client_2.srem('active_symbols', self.symbol)
        else:
            redis_client_2.srem('inactive_symbols', self.symbol)

        super().delete(*args, **kwargs)

    def __str__(self):
        return self.symbol



# class Orders    
class ClientOrders(models.Model):
    client_id = models.CharField(max_length=100) 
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

# SymbolSubscription
class SymbolSubscription(models.Model):
    symbol = models.CharField(max_length=100, unique=True)
    status = models.CharField(max_length=20, choices=[('subscribed', 'Subscribed'), ('unsubscribed', 'Unsubscribed')])
    created_on = models.DateTimeField(auto_now_add=True, null=True)
    updated_on = models.DateTimeField(auto_now=True, null=True)

    def __str__(self):
        return f"{self.symbol} - {self.status}"
    


# OptionMatch
class OptionMatch(models.Model):

    index = models.CharField(max_length=30, null=False, blank=False)
    option_range = models.CharField(max_length=100, blank=True, null=True)
    average_low = models.FloatField(blank=True, null=True)
     
    symbol = models.CharField(max_length=100, blank=True, null=True)
    ask = models.FloatField(blank=True, null=True)
    bid = models.FloatField(blank=True, null=True)
    fytoken = models.CharField(max_length=255, null=True, blank=True)
    ltp = models.FloatField(blank=True, null=True)
    ltpch = models.FloatField(blank=True, null=True)
    ltpchp = models.FloatField(blank=True, null=True)
    oi = models.CharField(max_length=255, null=True, blank=True)
    oich = models.CharField(max_length=255, null=True, blank=True)
    oichp = models.CharField(max_length=255, null=True, blank=True)
    option_type = models.CharField(max_length=5, null=True, blank=True)
    prev_oi = models.CharField(max_length=255, null=True, blank=True)
    strike_price = models.CharField(max_length=30, null=True, blank=True)
    volume = models.CharField(max_length=255, null=True, blank=True)
    created_on = models.DateTimeField(auto_now_add=True, null=True)
    updated_on = models.DateTimeField(auto_now=True, null=True)


    def __str__(self):
        return self.symbol



# CopyTradingrOrderLogs
class CopyTradingrOrderLogs(models.Model):
    
    order_id = models.CharField(max_length=100,null=True,blank=True) 
    broker = models.CharField(max_length=100,null=True,blank=True) 
    client_id = models.CharField(max_length=100) 
    message = models.TextField()  
    order_type = models.CharField(max_length=30, null=True, blank=True)
    symbol = models.CharField(max_length=20)
    order_qty = models.DecimalField(max_digits=10, decimal_places=2)
    live_ltp = models.DecimalField(max_digits=10, decimal_places=2) 
    when_called = models.CharField(max_length=30, null=True, blank=True) 
    order_time = models.DateTimeField(auto_now_add=True) 
    order_data = models.JSONField() 

    def __str__(self):
        return f"Order Log {self.order_id} - {self.symbol} ({self.order_type})"

# Copy Trading Cancel Order
class CopyTradingrCancelOrderLogs(models.Model):
    
    order_id = models.CharField(max_length=100,null=True,blank=True) 
    broker = models.CharField(max_length=100,null=True,blank=True) 
    client_id = models.CharField(max_length=100) 
    message = models.TextField()  
    created_on = models.DateTimeField(auto_now_add=True, null=True)
    updated_on = models.DateTimeField(auto_now=True, null=True)

    def __str__(self):
        return f"Order Log {self.order_id} - {self.symbol} ({self.order_type})"
