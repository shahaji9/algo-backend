# admin.py
from django.contrib import admin
from .models import Strategy, Orders, MultiOrdersLogs, SymbolData, BrokerOrderLogs, MainIndex,ClientOrders, SymbolSubscription

class StrategyAdmin(admin.ModelAdmin):
    list_display = (
        'symbol', 'signal', 'order_type', 'derivative_type', 'entry', 'sl_first', 'loss', 'target', 
        'profit_on_exist', 'profit_on_full_exist_without_50_book', 'second_sl_loss', 'sl_second', 
        'full_exit', 'book_50', 'profit_on_50', 'buy_status', 'book_50_status', 'current_sl_status', 
        'full_exit_status', 'current_quantity', 'is_active_50', 'quantity', 'freeze_qty', 'lot_size', 'buffer_value',
        'capital', 'loop', 'created_on', 'updated_on', 'strategy_active', 'is_active'
    )
    
    # Optionally, you can add search fields or filters (if necessary)
    search_fields = ('symbol', 'signal')
    list_filter = ('signal', 'is_active', 'created_on')
    
 # Point to the overridden template
    change_form_template = "admin/strategy/change_form.html"
# Register the Strategy model with the admin site
admin.site.register(Strategy, StrategyAdmin)

# OrdersAdmin
class OrdersAdmin(admin.ModelAdmin):
    
    # Fields to display in the list view
    list_display = ('symbol', 'quantity', 'when_called', 'live_ltp', 'is_active', 'created_on', 'updated_on')
    
    # Fields that can be filtered by
    list_filter = ('is_active', 'created_on')
    
    # Fields that can be searched
    search_fields = ('symbol', 'signal')
    
admin.site.register(Orders, OrdersAdmin)


# MultiOrdersLogsAdmin
class MultiOrdersLogsAdmin(admin.ModelAdmin):
    
    # Fields to display in the list view
    list_display = ('symbol', 'quantity', 'when_called', 'live_ltp', 'is_active', 'created_on', 'updated_on')
    
    # Fields that can be filtered by
    list_filter = ('is_active', 'created_on')
    
    # Fields that can be searched
    search_fields = ('symbol', 'signal')
    
admin.site.register(MultiOrdersLogs, MultiOrdersLogsAdmin)

# SymbolDataAdmin
class SymbolDataAdmin(admin.ModelAdmin):
    
    # Fields to display in the list view
    list_display = ('ex_symbol', 'ex_sym_name', 'strike_price', 'created_at')
    
    # Fields that can be filtered by
    list_filter = ('ex_symbol', 'ex_sym_name', 'strike_price')
    
    # Fields that can be searched
    search_fields = ('ex_symbol', 'ex_sym_name', 'strike_price')
    
admin.site.register(SymbolData, SymbolDataAdmin)


# BrokerOrderLogsAdmin
class BrokerOrderLogsAdmin(admin.ModelAdmin):
    list_display = ('order_id', 'client_id', 'order_type', 'symbol', 'order_qty', 'live_ltp', 'when_called', 'order_data')
    list_filter = ('client_id', 'order_type', 'symbol')
    search_fields = ('client_id', 'order_id', 'symbol')
    ordering = ('-id',)

admin.site.register(BrokerOrderLogs, BrokerOrderLogsAdmin)

# MainIndex
class MainIndexAdmin(admin.ModelAdmin):
    
    # Fields to display in the list view
    list_display = ('symbol', 'is_active', 'created_on', 'updated_on')
    
    # Fields that can be filtered by
    list_filter = ('symbol',)
    
    # Fields that can be searched
    search_fields = ('symbol',)
    
admin.site.register(MainIndex, MainIndexAdmin)


# OrdersAdmin
class ClientOrdersAdmin(admin.ModelAdmin):
    
    # Fields to display in the list view
    list_display = ('client_id','symbol', 'quantity', 'when_called', 'live_ltp', 'is_active', 'created_on', 'updated_on')
    
    # Fields that can be filtered by
    list_filter = ('is_active', 'created_on')
    
    # Fields that can be searched
    search_fields = ('symbol', 'signal')
    
admin.site.register(ClientOrders, ClientOrdersAdmin)


# SymbolSubscriptionAdmin
class SymbolSubscriptionAdmin(admin.ModelAdmin):
    
    # Fields to display in the list view
    list_display = ('symbol', 'status', 'created_on', 'updated_on')
    
admin.site.register(SymbolSubscription, SymbolSubscriptionAdmin)