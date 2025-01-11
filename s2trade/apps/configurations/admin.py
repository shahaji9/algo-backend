from django.contrib import admin
from .models import SMTPEmailConfigrations
from s2trade.apps.permission_management.permissions import ObjectLevelAdminPermissions

# register smtp conf model
class SMTPEmailConfigrationsAdmin(ObjectLevelAdminPermissions, admin.ModelAdmin):
    list_display = ('smtp_server', 'smtp_port', 'smtp_username', 'sender_email', 'smtp_password', 'created_by', 'updated_by', 'created_on', 'updated_on', 'is_active')
    
admin.site.register(SMTPEmailConfigrations, SMTPEmailConfigrationsAdmin)  