from django.db import models
from s2trade.apps.accounts.models import Comman

# class Brokers
class Brokers(Comman):
    broker_name = models.CharField(max_length=50, null=False, blank=False, unique=True)

    def __str__(self):
        return self.broker_name
    

# class UserDematAccount
class UserDematAccount(Comman):

    broker = models.ForeignKey(Brokers, related_name='brokers', on_delete=models.PROTECT)
    client_id = models.CharField(max_length=250, null=False, blank=False, unique=True)
    access_token = models.TextField(null=True, blank=True)
    broker_credentials = models.JSONField(default=dict, null=False, blank=False)
    token_valid = models.BooleanField(default=False)  
    is_logged_in = models.BooleanField(default=False)  
    trading_disabled = models.BooleanField(default=False) 
    is_url_activated = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.broker.broker_name} - {self.client_id}"
    

# class IndicesMaster
class IndicesMaster(Comman):
    exchange = models.CharField(max_length=10, null=False, blank=False)
    symbol = models.CharField(max_length=20, null=False, blank=False, unique=True)
    lot = models.IntegerField(null=False, blank=False, default=0)
    lot_size = models.IntegerField(null=False, blank=False, default=0)
    freeze_qty = models.IntegerField(null=False, blank=False, default=0)
    buffer_value = models.FloatField(blank=True, null=True, default=0.00)


    def __str__(self):
        return self.symbol
