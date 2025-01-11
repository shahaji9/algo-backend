from rest_framework import serializers
from .models import OTPlogs, ResetPasswordOTPLogs, UserPermissionsLogs, GroupPermissionsLogs

# OTPlogs serializer
class OTPlogsSerializer(serializers.ModelSerializer):
    
    get_otp_logs = serializers.HyperlinkedIdentityField(view_name='get-otp-logs')

    class Meta:
        fields = ('id', 'otp', 'uuid', 'email', 'created_on', 'updated_on', 'get_otp_logs')
        model = OTPlogs
        
# ResetPasswordOTPLogs serializer
class ResetPasswordOTPLogsSerializer(serializers.ModelSerializer):
    
    get_reset_password_logs = serializers.HyperlinkedIdentityField(view_name='get-reset-password-logs')
    
    class Meta:
        fields = ('id', 'otp', 'uuid', 'email', 'created_on', 'updated_on', 'get_reset_password_logs')
        model = ResetPasswordOTPLogs        
        
# UserPermissionsLogs serializer
class UserPermissionsLogsSerializer(serializers.ModelSerializer):
    
    get_user_permission_log = serializers.HyperlinkedIdentityField(view_name='get-user-permission-log')

    class Meta:
        fields = ('id', 'user_json', 'permission_json', 'action', 'permission_level', 'created_on', 'updated_on', 'get_user_permission_log')
        model = UserPermissionsLogs      
        
# GroupPermissionsLogs serializer
class GroupPermissionsLogsSerializer(serializers.ModelSerializer):
    
    get_group_log = serializers.HyperlinkedIdentityField(view_name='get-group-log')

    class Meta:
        fields = ('id', 'group_json', 'permission_json', 'action', 'permission_level', 'created_on', 'updated_on', 'get_group_log')
        model = GroupPermissionsLogs             