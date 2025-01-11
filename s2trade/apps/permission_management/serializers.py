# serializers.py
from rest_framework import serializers

from django.contrib.auth import get_user_model
User = get_user_model()

from rest_framework import serializers
from django.contrib.auth.models import Group

from .models import Role

# group serializer
class GroupSerializers(serializers.ModelSerializer):
    
    get_group = serializers.HyperlinkedIdentityField(view_name='get-group')
    update_group = serializers.HyperlinkedIdentityField(view_name='update-group')
    # delete_group = serializers.HyperlinkedIdentityField(view_name='delete-group')
    permissions = serializers.SerializerMethodField()
    
    app_label = serializers.SerializerMethodField()
    model_name = serializers.SerializerMethodField()
        
    class Meta:
        model = Group
        fields = ('id', 'name', 'app_label', 'model_name', 'permissions', 'get_group', 'update_group')
    
    # return app label
    def get_app_label(self, obj):
        return obj._meta.app_label

    # return model name
    def get_model_name(self, obj):
        return obj._meta.model_name  
        
    def get_permissions(self, group):
        return [{"id": permission.id, "codename": permission.codename} for permission in group.permissions.all()]


# Group level Object permissions serliazers
class GroupObjectLevelPermissionSerializer(serializers.Serializer):
    group_id = serializers.IntegerField()
    permission_codenames = serializers.ListField(child=serializers.CharField(max_length=200))
    app_label = serializers.CharField(max_length=100)
    model_name = serializers.CharField(max_length=100)
    object_id = serializers.IntegerField()


# group permission serliazers
class PermissionsGroupSerializers(serializers.ModelSerializer):
    
    permissions = serializers.SerializerMethodField()
        
    class Meta:
        model = Group
        fields = ('id', 'name', 'permissions')
        
    def get_permissions(self, group):
        return [{"id": permission.id, "codename": permission.codename} for permission in group.permissions.all()]

# role serliazer
class RoleSerializers(serializers.ModelSerializer):
    
    get_role = serializers.HyperlinkedIdentityField(view_name='get-role')
    update_role = serializers.HyperlinkedIdentityField(view_name='update-role')
    delete_role = serializers.HyperlinkedIdentityField(view_name='delete-role')
    
    app_label = serializers.SerializerMethodField()
    model_name = serializers.SerializerMethodField()
        
    class Meta:
        model = Role
        fields = ('id', 'name', 'app_label', 'model_name', 'get_role', 'update_role', 'delete_role')

    # return app label
    def get_app_label(self, obj):
        return obj._meta.app_label

    # return model name
    def get_model_name(self, obj):
        return obj._meta.model_name  
           
    
class UserPermissionSerializer(serializers.Serializer):
    user_id = serializers.IntegerField(required=True)
    permission_codenames = serializers.ListField(child=serializers.CharField(required=True))
    
    # UserPermissionSerializer payload
    '''
        {
            "username": "example_user",
            "permission_codenames": ["permission1", "permission2"]
        }
    '''
    

class GroupPermissionSerializer(serializers.Serializer):
    group_id = serializers.IntegerField(required=True)
    permission_codenames = serializers.ListField(child=serializers.CharField(required=True))
    
    # UserPermissionSerializer payload
    '''
        {
            "group": "example_user",
            "permission_codenames": ["permission1", "permission2"]
        }
    '''    
    
# object level permission serializer
class ObjectLevelPermissionSerializer(serializers.Serializer):
    user_id = serializers.IntegerField(required=True)
    permission_codenames = serializers.ListField(child=serializers.CharField(required=True))
    app_label = serializers.CharField(required=True)
    model_name = serializers.CharField(required=True)
    object_id = serializers.IntegerField(required=True)
    
    # ObjectLevelPermissionSerializer payload
    '''
        {
            "user_id": 1,
            "permission_codenames": ["view_client", "change_client", "delete_client"],
            "app_label": "server",
            "model_name": "client",
            "object_id": 1
        }
    '''    