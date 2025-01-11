from rest_framework import serializers
from .models import UserDematAccount

class UserDematAccountSerializer(serializers.ModelSerializer):
    broker_name = serializers.CharField(source='broker.broker_name', read_only=True)

    class Meta:
        model = UserDematAccount
        fields = ['id', 'broker', 'broker_name', 'client_id', 'access_token', 'broker_credentials']
        read_only_fields = ['id', 'broker_name']

    # def validate_broker_credentials(self, value):
    #     required_keys = [
    #         "secret_id", 
    #         "redirect_uri", 
    #         "app_type", 
    #         "fy_id", 
    #         "app_id_type", 
    #         "totp_key", 
    #         "pin"
    #     ]
        
    #     missing_keys = [key for key in required_keys if key not in value]
        
    #     if missing_keys:
    #         raise serializers.ValidationError(f"Missing required keys in broker_credentials: {', '.join(missing_keys)}")
        
    #     return value
