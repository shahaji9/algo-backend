from rest_framework import serializers
from .models import Brokers, UserDematAccount, IndicesMaster

# BrokersSerializer
class BrokersSerializer(serializers.ModelSerializer):
    
    class Meta:
        fields = ('id', 'broker_name')
        model = Brokers

# UserDematAccountSerializer
class UserDematAccountSerializer(serializers.ModelSerializer):
    broker_name = serializers.CharField(source='broker.broker_name', read_only=True)

    class Meta:
        model = UserDematAccount
        fields = ['id', 'broker', 'broker_name', 'client_id', 'access_token', 'broker_credentials']
        read_only_fields = ['id', 'broker_name']


# IndicesMasterSerializer
class IndicesMasterSerializer(serializers.ModelSerializer):
    
    class Meta:
        fields = ('id', 'symbol', 'lot', 'lot_size', 'freeze_qty')
        model = IndicesMaster