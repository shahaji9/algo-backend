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
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User

from s2trade.apps.permission_management.permissions import ObjectLevelAdminPermissions



class AccountAdmin(ObjectLevelAdminPermissions, BaseUserAdmin):
    
    model = User
    list_display = ['email', 'first_name', 'last_name', 'is_staff']
    search_fields = ['email', 'first_name', 'last_name']
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal Info', {'fields': ('first_name', 'last_name', 'mobile_no')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password1', 'password2', 'is_staff', 'is_active'),
        }),
    )
    ordering = ('email',)

admin.site.register(User, AccountAdmin)