from rest_framework import serializers
from .models import Brokers, UserDematAccount, IndicesMaster, Follow, UserDematAccountLog
import requests
from fyers_apiv3 import fyersModel

# BrokersSerializer
class BrokersSerializer(serializers.ModelSerializer):
    
    class Meta:
        fields = ('id', 'broker_name','is_active')
        model = Brokers

# UserDematAccountSerializer
class UserDematAccountSerializer(serializers.ModelSerializer):
    broker_name = serializers.CharField(source='broker.broker_name', read_only=True)
    token_valid = serializers.SerializerMethodField()

    class Meta:
        model = UserDematAccount
        fields = ['id', 'broker', 'full_name', 'broker_name', 'client_id', 'fund', 'used_percentage', 'access_token', 'refresh_token', 'broker_credentials','token_valid', 'is_logged_in','is_master', 'trading_disabled', 'is_url_activated', 'token_added_date', 'token_expiry_date']
        read_only_fields = ['id', 'broker_name']

    def __init__(self, *args, **kwargs):
        # Remove token_expiry_date from POST requests
        super().__init__(*args, **kwargs)
        
        # Check if the request method is POST (create), and if so, remove token_expiry_date
        if self.context.get('request') and self.context['request'].method in ['POST', 'PUT']:
            self.fields.pop('token_expiry_date')

    def get_token_valid(self, obj):
        
        APP_TYPE = obj.broker_credentials.get("app_type")
        APP_ID = obj.client_id
        client_id = f'{APP_ID}-{APP_TYPE}'
        
        # Initialize the FyersModel instance with your client_id, access_token, and enable async mode
        fyers = fyersModel.FyersModel(client_id=client_id, is_async=False, token=obj.access_token, log_path="")
        try:
            # Make a request to get the user profile information
            response = fyers.get_profile()

            if(response.get("code") == 200):
                return True
            elif response.get("code") == 401:
                    return False  # Token is expired or invalid
            else:
                    return False  # Handle unexpected statuses as invalid
        except requests.RequestException:
            return False  # Handle network issues gracefully   

# IndicesMasterSerializer
class IndicesMasterSerializer(serializers.ModelSerializer):
    
    class Meta:
        fields = ('id','exchange', 'symbol', 'lot', 'lot_size', 'freeze_qty','buffer_value','created_on','updated_on','is_active')
        model = IndicesMaster


# FollowUserDematAccountSerializer to serialize UserDematAccount model
class FollowUserDematAccountSerializer(serializers.ModelSerializer):

    broker_name = serializers.CharField(source='broker.broker_name', read_only=True)

    class Meta:
        model = UserDematAccount
        fields = ['id', 'full_name', 'broker_name']


class FollowSerializer(serializers.ModelSerializer):
    
    follower = FollowUserDematAccountSerializer(read_only=True)

    followed = FollowUserDematAccountSerializer(many=True, read_only=True)

    class Meta:
        model = Follow
        fields = ['id', 'follower', 'followed']

# BrokerOrdersLogsSerializer
class UserDematAccountLogSerializer(serializers.ModelSerializer):
    broker_name = serializers.CharField(source='broker.broker_name', read_only=True)
    created_by = serializers.CharField(source='user.first_name', read_only=True)
    
    class Meta:
        fields = ( "id","status","full_name", "broker_name", "client_id", "fund", "used_percentage","broker_credentials",  
        "token_valid", "is_logged_in", "trading_disabled", "is_master", 
        "token_expiry_date","created_by", "created_at")
        model = UserDematAccountLog  