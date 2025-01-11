
from django.db import models
from s2trade.apps.accounts.models import User

# class OTP logs
class OTPlogs(models.Model):
    otp = models.CharField(max_length=10, null=False, blank=False)    
    uuid = models.CharField(max_length=50, null=False, blank=False)   
    email = models.EmailField(null=False, blank=False)
    created_on = models.DateTimeField(auto_now_add=True, null=True)
    updated_on = models.DateTimeField(auto_now=True, null=True)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return self.email
    
# class reset password OTP logs
class ResetPasswordOTPLogs(models.Model):
    otp = models.CharField(max_length=10, null=False, blank=False)    
    uuid = models.CharField(max_length=50, null=False, blank=False)   
    email = models.EmailField(null=False, blank=False)
    created_on = models.DateTimeField(auto_now_add=True, null=True)
    updated_on = models.DateTimeField(auto_now=True, null=True)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return self.email
    

# UserPermission logs model
class UserPermissionsLogs(models.Model):
    user_json = models.JSONField()
    permission_json = models.JSONField()
    action = models.CharField(max_length=10, null=False, blank=False)
    permission_level = models.CharField(max_length=20, null=False, blank=False)
    created_by = models.ForeignKey(User, related_name="user_permission_created_by",on_delete=models.PROTECT)
    updated_by = models.ForeignKey(User, related_name="user_permission_updated_by",on_delete=models.PROTECT)
    created_on = models.DateTimeField(auto_now_add=True, null=True)
    updated_on = models.DateTimeField(auto_now=True, null=True)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return self.permission_level
    

# GroupPermission logs model
class GroupPermissionsLogs(models.Model):
    group_json = models.JSONField()
    permission_json = models.JSONField()
    action = models.CharField(max_length=10, null=False, blank=False)
    permission_level = models.CharField(max_length=20, null=False, blank=False)
    created_by = models.ForeignKey(User, related_name="group_permission_created_by",on_delete=models.PROTECT)
    updated_by = models.ForeignKey(User, related_name="group_permission_updated_by",on_delete=models.PROTECT)
    created_on = models.DateTimeField(auto_now_add=True, null=True)
    updated_on = models.DateTimeField(auto_now=True, null=True)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return self.permission_level    
    

    