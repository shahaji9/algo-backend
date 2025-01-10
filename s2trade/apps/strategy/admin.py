# admin.py
from django.contrib import admin
from .models import Strategy

# Create a custom admin class to manage the Strategy model
class StrategyAdmin(admin.ModelAdmin):
    # List the fields that you want to display in the list view of the admin
    list_display = ('symbol', 'signal', 'buy', 'stop_loss', 'quantity', 'live_ltp', 'buy_status', 'is_active', 'created_on', 'updated_on')
    
    # Add filters for specific fields to make it easy to filter strategies by certain criteria
    list_filter = ('signal', 'is_active', 'buy_status', 'full_exit_status', 'current_sl_status')
    
    # Add search functionality to search by symbol or signal
    search_fields = ('symbol', 'signal')
    
    # Optionally, you can add editable fields in the list view for convenience
    list_editable = ('buy', 'stop_loss', 'quantity', 'live_ltp', 'buy_status')

    # Enable the display of `get_stop_loss_trail` property as a calculated column
    readonly_fields = ('get_stop_loss_trail',)

# Register the Strategy model and the StrategyAdmin class
admin.site.register(Strategy, StrategyAdmin)
