# admin.py
from django.contrib import admin
from .models import BrokerAccount

# Create a custom admin class for the BrokerAccount model
class BrokerAccountAdmin(admin.ModelAdmin):
    # List of fields to display in the admin list view
    list_display = ('broker_name', 'appId', 'access_token', 'fy_id', 'app_type', 'app_id_type', 'totp_key', 'pin', 'is_active')
    
    # Fields to filter by in the sidebar
    list_filter = ('broker_name', 'app_type', 'is_active')
    
    # Enable search functionality by appId, fy_id, and broker_name
    search_fields = ('appId', 'fy_id', 'broker_name')
    
    # Make certain fields editable directly from the list view
    list_editable = ('access_token', 'app_type', 'totp_key', 'pin', 'is_active')

    # Optional: Add read-only fields if needed, such as calculated properties
    readonly_fields = ('access_token',)  # Example: access_token could be a readonly field if you want to prevent accidental editing

    # Optional: Define how the model instances are displayed in the admin interface
    ordering = ('-broker_name',)

# Register the BrokerAccount model and apply the custom admin configuration
admin.site.register(BrokerAccount, BrokerAccountAdmin)
