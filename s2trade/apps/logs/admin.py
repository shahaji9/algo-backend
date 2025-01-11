from django.contrib import admin
from .models import OTPlogs, ResetPasswordOTPLogs, UserPermissionsLogs, GroupPermissionsLogs

# Register your models here.

# register otp logs model
class OTPlogsAdmin(admin.ModelAdmin):
    list_display = ('otp', 'uuid', 'email', 'created_on', 'updated_on', 'is_active')
    
admin.site.register(OTPlogs, OTPlogsAdmin)  

# reset password logs model
class ResetPasswordOTPLogsAdmin(admin.ModelAdmin):
    list_display = ('otp', 'uuid', 'email', 'created_on', 'updated_on', 'is_active')
    
admin.site.register(ResetPasswordOTPLogs, ResetPasswordOTPLogsAdmin) 


# user permission logs model
class UserPermissionsLogsAdmin(admin.ModelAdmin):
    list_display = ('id', 'user_json', 'permission_json', 'action', 'permission_level', 'created_by', 'updated_by', 'created_on', 'updated_on', 'is_active')
    
admin.site.register(UserPermissionsLogs, UserPermissionsLogsAdmin) 

# user permission logs model
class GroupPermissionsLogsAdmin(admin.ModelAdmin):
    list_display = ('id', 'group_json', 'permission_json', 'action', 'permission_level', 'created_by', 'updated_by', 'created_on', 'updated_on', 'is_active')
    
admin.site.register(GroupPermissionsLogs, GroupPermissionsLogsAdmin) 