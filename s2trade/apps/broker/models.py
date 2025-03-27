import json
from django.db import models
from s2trade.apps.accounts.models import Comman, User
from s2trade.settings import redis_client
from django.db.models.signals import m2m_changed, post_save
from django.dispatch import receiver
# class Brokers
class Brokers(Comman):

    class BrokerNames(models.TextChoices):
        FYERS = 'FYERS', 'FYERS'
        ANGELONE = 'ANGELONE', 'ANGELONE'
        DHAN = 'DHAN', 'DHAN'

    broker_name = models.CharField(max_length=50, null=False, blank=False, unique=True,  choices=BrokerNames.choices)

    def __str__(self):
        return self.broker_name
    

# class UserDematAccount
class UserDematAccount(Comman):

    PERCENTAGE_CHOICES = [
        (10, '10%'),
        (20, '20%'),
        (30, '30%'),
        (40, '40%'),
        (50, '50%'),
        (60, '60%'),
        (70, '70%'),
        (80, '80%'),
        (90, '90%'),
        (100, '100%'),
    ]

    broker = models.ForeignKey(Brokers, related_name='brokers', on_delete=models.PROTECT)
    full_name = models.CharField(max_length=150, null=False, blank=False)
    client_id = models.CharField(max_length=250, null=False, blank=False, unique=True)
    fund = models.FloatField(null=False, blank=False, default=0.0)
    used_percentage = models.IntegerField(null=True, blank=True, choices=PERCENTAGE_CHOICES)
    access_token = models.TextField(null=True, blank=True)
    refresh_token = models.TextField(null=True, blank=True)
    broker_credentials = models.JSONField(default=dict, null=False, blank=False)
    strategies = models.JSONField(default=dict, null=True, blank=True)
    copy_trading_strategies = models.JSONField(default=dict, null=True, blank=True)

    token_valid = models.BooleanField(default=False)  
    is_logged_in = models.BooleanField(default=False)  
    is_master = models.BooleanField(default=False)  

    trading_disabled = models.BooleanField(default=False) 
    is_url_activated = models.BooleanField(default=False)
    token_added_date = models.DateTimeField(null=True, blank=True)  
    token_expiry_date = models.DateTimeField(null=True, blank=True)  


    def save(self, *args, **kwargs):
        # Save to the database (as before)
        super().save(*args, **kwargs)

        # Separate Redis logic
        self.save_to_redis()

    def save_to_redis(self):
        """
        Save the necessary data to Redis.
        This can be called explicitly when you want to save to Redis.
        """
        data = {
            'client_id': self.client_id,
            'fund': self.fund,
            'used_percentage': self.used_percentage,
            'access_token': self.access_token,
            'broker_credentials': self.broker_credentials,
            'strategies': self.strategies,
            'token_valid': int(self.token_valid),
            'is_logged_in': int(self.is_logged_in),
            'trading_disabled': int(self.trading_disabled),
            'is_url_activated': int(self.is_url_activated),
            'broker': str(self.broker.id),
            'broker_name': self.broker.broker_name
        }

        # Serialize and save to Redis
        redis_key = f"demat_users_{self.client_id}"
        redis_client.set(redis_key, json.dumps(data))


    def delete(self, *args, **kwargs):
        redis_key = f"demat_users_{self.client_id}"
        redis_client.delete(redis_key)

        super().delete(*args, **kwargs)

    def __str__(self):
        return f"{self.broker.broker_name} - {self.client_id}"
    
    
class Follow(Comman):  # Ensure it extends models.Model
    follower = models.ForeignKey(UserDematAccount, related_name='following', on_delete=models.PROTECT)
    followed = models.ManyToManyField(UserDematAccount, blank=True, related_name='followers')

    def save_follow_data_to_redis(self):
       
        """
        Function to save the follower's data to Redis when the followed list changes.
        """
        redis_key = f"copy_trading_{self.follower.client_id}_token_{self.follower.access_token}"
       
        all_followed_user_data = [
            {
                'client_id': ff.client_id,
                'broker_name': ff.broker.broker_name,
                'access_token': ff.access_token,
                'broker_credentials': ff.broker_credentials,
                'token_valid':ff.token_valid,
                'is_logged_in':ff.is_logged_in,
                'trading_disabled':ff.trading_disabled
            }
            for ff in self.followed.all()
        ]

        redis_client.set(redis_key, json.dumps(all_followed_user_data))

    def delete(self, *args, **kwargs):
        redis_key =  f"copy_trading_{self.follower.client_id}_token_{self.follower.access_token}"
        redis_client.delete(redis_key)
        super().delete(*args, **kwargs)

    def __str__(self):
        return f"{self.follower.full_name}"

@receiver(post_save, sender=UserDematAccount)
def update_follow_redis_on_userdemat_account_update(sender, instance, created, **kwargs):
    """
    Triggered after a UserDematAccount object is created or updated.
    It checks the Follow model and updates Redis with new data.
    """
   
    try:
        # Get the related Follow object where this instance is either the follower or followed
        follow_objects = Follow.objects.filter(follower=instance.id)
        
        # Update the Redis for the followers of this UserDematAccount
        for follow in follow_objects:
            follow.save_follow_data_to_redis()

        # Also check if this instance is a followed account in any Follow model
        follow_objects = Follow.objects.filter(followed__in=[instance.id])

    
        for follow in follow_objects:
            follow.save_follow_data_to_redis()
    
    except Follow.DoesNotExist:
        pass  # If no Follow object exists for this UserDematAccount, just ignore


# **Signal to handle changes in the ManyToManyField**
@receiver(m2m_changed, sender=Follow.followed.through)
def update_redis_on_follow_change(sender, instance, action, **kwargs):
    if action in ["post_add", "post_remove", "post_clear"]:
        instance.save_follow_data_to_redis()

class UserDematAccountLog(models.Model):
    status = models.CharField(max_length=150, null=False, blank=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE)  # User who created the account
    full_name = models.CharField(max_length=150, null=False, blank=False)
    broker = models.ForeignKey("Brokers", on_delete=models.PROTECT, related_name="demat_logs")  # Broker details
    client_id = models.CharField(max_length=250)  # Unique client ID
    fund = models.FloatField(default=0.0)  # Initial fund
    used_percentage = models.IntegerField(null=True, blank=True)  # Percentage of funds used
    access_token = models.TextField(null=True, blank=True)  # Access token
    broker_credentials = models.JSONField(default=dict, null=False, blank=False)  # Broker credentials
    strategies = models.JSONField(default=list, null=True, blank=True)  # Strategies linked to the account
    token_valid = models.BooleanField(default=False)  # Whether the token is valid
    is_logged_in = models.BooleanField(default=False)  # Login status
    is_master = models.BooleanField(default=False)  # Master account status
    trading_disabled = models.BooleanField(default=False)  # If trading is disabled
    is_url_activated = models.BooleanField(default=False)  # URL activation status
    token_added_date = models.DateTimeField(null=True, blank=True)  # When token was added
    token_expiry_date = models.DateTimeField(null=True, blank=True)  # When token expires
    created_at = models.DateTimeField(auto_now_add=True)  # Log creation timestamp

    def __str__(self):
        return f"Log - {self.client_id} "        

# class IndicesMaster
class IndicesMaster(Comman):
    exchange = models.CharField(max_length=10, null=False, blank=False)
    symbol = models.CharField(max_length=20, null=False, blank=False, unique=True)
    lot = models.IntegerField(null=False, blank=False, default=0)
    lot_size = models.IntegerField(null=False, blank=False, default=0)
    freeze_qty = models.IntegerField(null=False, blank=False, default=0)
    buffer_value = models.FloatField(blank=True, null=True, default=0.00)

    def save(self, *args, **kwargs):
        # Save to the database (as before)
        super().save(*args, **kwargs)

        # Separate Redis logic
        self.save_to_redis()

    def save_to_redis(self):
        """
        Save the necessary data to Redis.
        This can be called explicitly when you want to save to Redis.
        """
        data = {
            'lot_size': self.lot_size,
        }

        # Serialize and save to Redis
        redis_key = f"dhan_indice_{self.symbol}"
        redis_client.set(redis_key, json.dumps(data))


    def delete(self, *args, **kwargs):
        redis_key = f"dhan_indice_{self.symbol}"
        redis_client.delete(redis_key)

        super().delete(*args, **kwargs)

    def __str__(self):
        return self.symbol        