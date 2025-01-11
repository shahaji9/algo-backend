from django.db import models

# Create your models here.
from s2trade.apps.accounts.models import User


# email smtp configartions
class SMTPEmailConfigrations(models.Model):
    smtp_server = models.CharField(max_length=255, null=False, blank=False)
    smtp_port = models.IntegerField(null=False, blank=False)
    smtp_username = models.EmailField(null=False, blank=False, unique=True)
    sender_email =  models.EmailField(null=False, blank=False, unique=True)
    smtp_password = models.CharField(max_length=255, blank=False, null=False)
    created_by = models.ForeignKey(User, related_name="mail_conf_created_by",on_delete=models.PROTECT)
    updated_by = models.ForeignKey(User, related_name="mail_conf_updated_by",on_delete=models.PROTECT)
    created_on = models.DateTimeField(auto_now_add=True, null=True)
    updated_on = models.DateTimeField(auto_now=True, null=True)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return self.smtp_username  
    
    # add more permissions
    # class Meta:
    #     permissions = [
    #         ("add_smtp_email_configurations", "Can add SMTP email configurations"),
    #         ("change_smtp_email_configurations", "Can change SMTP email configurations"),
    #         ("view_smtp_email_configurations", "Can view SMTP email configurations"),
    #         ("delete_smtp_email_configurations", "Can Delete SMTP email configurations"),
    #         # Define more permissions if needed
    #     ]