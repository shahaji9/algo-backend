from rest_framework import serializers
from .models import BrokerAccount


class BrokerAccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = BrokerAccount
        fields = [
            'id',                # Primary key
            'broker_name',       # Name of the broker
            'app_id',            # App ID
            'secret_id',         # Secret ID
            'redirect_uri',      # Redirect URI
            'access_token',      # Access token (nullable)
            'app_type',          # App Type
            'fy_id',             # Fyers ID
            'app_id_type',       # App ID Type
            'totp_key',          # TOTP key
            'pin',               # User PIN (nullable)
            'is_active',         # Is active flag
        ]
    
    def validate_access_token(self, value):
        """
        Custom validation to ensure the access token is provided (if required).
        You can add any custom validation you need here.
        """
        if value and len(value) < 10:  # Example condition, adjust as needed
            raise serializers.ValidationError("Access token is too short.")
        return value

    def update(self, instance, validated_data):
        """
        Override update method to handle access_token storage or any specific logic.
        """
        instance.broker_name = validated_data.get('broker_name', instance.broker_name)
        instance.app_id = validated_data.get('app_id', instance.app_id)
        instance.secret_id = validated_data.get('secret_id', instance.secret_id)
        instance.redirect_uri = validated_data.get('redirect_uri', instance.redirect_uri)
        instance.access_token = validated_data.get('access_token', instance.access_token)
        instance.app_type = validated_data.get('app_type', instance.app_type)
        instance.fy_id = validated_data.get('fy_id', instance.fy_id)
        instance.app_id_type = validated_data.get('app_id_type', instance.app_id_type)
        instance.totp_key = validated_data.get('totp_key', instance.totp_key)
        instance.pin = validated_data.get('pin', instance.pin)
        instance.is_active = validated_data.get('is_active', instance.is_active)

        instance.save()
        return instance
