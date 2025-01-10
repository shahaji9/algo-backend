# admin.py
from django.contrib import admin
from .models import BrokerAccount

# Create a custom admin class for the BrokerAccount model
class BrokerAccountAdmin(admin.ModelAdmin):
    # List of fields to display in the admin list view
    list_display = ('broker_name', 'app_id', 'access_token', 'fy_id', 'app_type', 'app_id_type', 'totp_key', 'pin', 'is_active')
    
    # Fields to filter by in the sidebar
    list_filter = ('broker_name', 'app_type', 'is_active')
    
    # Enable search functionality by app_id, fy_id, and broker_name
    search_fields = ('app_id', 'fy_id', 'broker_name')
    
   
# Register the BrokerAccount model and apply the custom admin configuration
admin.site.register(BrokerAccount, BrokerAccountAdmin)
