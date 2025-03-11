from django.contrib import admin
from .models import Brokers, UserDematAccount, IndicesMaster, Follow

class BrokersAdmin(admin.ModelAdmin):
    list_display = ('id', 'broker_name', 'created_on', 'updated_on', 'is_active') 
    search_fields = ('broker_name',)  
    list_filter = ('broker_name',) 

# Register the model with the admin site
admin.site.register(Brokers, BrokersAdmin)


# UserDematAccountAdmin
class UserDematAccountAdmin(admin.ModelAdmin):

    list_display = ('broker', 'full_name', 'client_id', 'fund', 'used_percentage', 'token_added_date', 'token_expiry_date', 'access_token', 'is_logged_in', 'trading_disabled','is_url_activated', 'created_on', 'updated_on', 'is_active')
    search_fields = ('client_id',)

admin.site.register(UserDematAccount, UserDematAccountAdmin)


# IndicesMasterAdmin
class IndicesMasterAdmin(admin.ModelAdmin):

    list_display = ('symbol', 'exchange', 'lot', 'lot_size', 'freeze_qty','buffer_value', 'created_on', 'updated_on', 'is_active')
    search_fields = ('symbol',)

admin.site.register(IndicesMaster, IndicesMasterAdmin)


# FollowAdmin
class FollowAdmin(admin.ModelAdmin):
    list_display = ('follower', 'get_followed', 'created_by', 'updated_by', 'created_on', 'updated_on')
    filter_horizontal = ('followed',)

    # Customize how the followed users are displayed
    def get_followed(self, obj):
        return ", ".join([f.full_name for f in obj.followed.all()])

    get_followed.short_description = 'Followed Users'  # Optional: Add a custom column header

admin.site.register(Follow, FollowAdmin)