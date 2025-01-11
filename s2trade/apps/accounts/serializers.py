from rest_framework import serializers
from .models import BrokerAccount

from django.contrib.auth import get_user_model
User = get_user_model()

# import group
from django.contrib.auth.models import Group
from django.contrib.auth.models import Permission
from guardian.models import UserObjectPermission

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


# create and update cloud provider login serializer
class UserManagementSerializer(serializers.ModelSerializer):
    
    get_user = serializers.HyperlinkedIdentityField(view_name='get-user')
    update_user = serializers.HyperlinkedIdentityField(view_name='update-user')
    delete_user = serializers.HyperlinkedIdentityField(view_name='delete-user')
    
    user_roles = serializers.SerializerMethodField()
    added_groups = serializers.SerializerMethodField(source='get_added_groups')  # Specify source argument
    
    user_permissions = serializers.SerializerMethodField()
    object_permissions = serializers.SerializerMethodField()
    
    
    password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)  # Adding confirm password field
    
    
    app_label = serializers.SerializerMethodField()
    model_name = serializers.SerializerMethodField()

    class Meta:
        fields = ('id', 'first_name', 'last_name', 'email', 'mobile_no',  'is_superuser',  'groups',  'added_groups',
                  'user_permissions', 'object_permissions', 'get_user', 'update_user', 'delete_user', 'password', 'confirm_password', 'app_label', 'model_name',)
        model = User
        
    # return app label
    def get_app_label(self, obj):
        return obj._meta.app_label

    # return model name
    def get_model_name(self, obj):
        return obj._meta.model_name  
       
    # # return user role    
    # def get_user_roles(self, obj):
    #     return [{'id':role.id, 'role':role.name} for role in obj.roles.all()]
        
    # return user added groups    
    def get_added_groups(self, obj):  # Changed method name
        groups = obj.groups.all()
        return [{'id': group.id, 'name': group.name} for group in groups]  # Access group directly instead of organization

    # return user permissions
    def get_user_permissions(self, obj):
        return [{'id': perm.id, 'name': perm.name, 'codename': perm.codename} for perm in obj.user_permissions.all()]
      
    # return object level permissions    
    def get_object_permissions(self, obj):
        # Fetch object-level permissions associated with the user
        user_object_permissions = UserObjectPermission.objects.filter(user=obj)
       
        return [{
            'content_type': f"{perm.content_type.app_label}.{perm.content_type.model}",
            'user_id': perm.user_id,
            'permission': {
                'id': perm.permission.id,
                'codename': perm.permission.codename,
                'name': perm.permission.name
            },
            'app_label': perm.content_type.app_label,
            'model_name': perm.content_type.model,
            'object_id': int(perm.object_pk)
        } for perm in user_object_permissions]
    
    def validate(self, attrs):
        password = attrs.get('password')
        confirm_password = attrs.pop('confirm_password', None)
        if password and confirm_password and password != confirm_password:
            raise serializers.ValidationError("Passwords do not match. Please make sure the passwords match.")
        return attrs
    
    def create(self, validated_data):
        password = validated_data.pop('password', None)
        # roles_data = validated_data.pop('roles', None)
        groups_data = validated_data.pop('groups', None)
    
        
        instance = self.Meta.model(**validated_data)
        if password:
            instance.set_password(password)  # Use Django's set_password method to properly hash the password
        instance.save()
        # if roles_data:
        #     instance.roles.set(roles_data)  # Assign roles using set method
            
        if groups_data:
            instance.groups.set(groups_data)  # Assign groups using set method
            
        return instance
    
    
# User login serliazer
class UserLoginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True,  required=True, style={'input_type': 'password'})
    
   
# reset password serializers  
class ResetPasswordSerializer(serializers.Serializer):
    
    """
    Serializer for reset password endpoint.
    """
    email = serializers.EmailField(required=True)


# chnage password serializers
class ForgotPasswordSerializer(serializers.Serializer):
    """
    Serializer for password change endpoint.
    """
    otp = serializers.CharField(required=True)    
    uuid = serializers.CharField(required=True)    
    new_password = serializers.CharField(required=True)    
    new_confirm_password = serializers.CharField(required=True)    
   

    def validate(self, attrs):    
        
        # special character for password.
        special_char =['$', '@', '#', '%']
        
        if len(attrs['new_password']) < 6:
            raise serializers.ValidationError("password must be at least 6 characters long.")
    
        if len(attrs['new_password']) > 20:
            raise serializers.ValidationError("password length should be not be greater than 20.")  
        
        if not any(char.isdigit() for char in attrs['new_password']):
            raise serializers.ValidationError("password should have at least one numerical digit.")
        
        if not any(char.isupper() for char in attrs['new_password']):
            raise serializers.ValidationError("password should have at least one uppercase letter.")
       
        if not any(char.islower() for char in attrs['new_password']):
            raise serializers.ValidationError("password should have at least one lowercase letter.")
            
        if not any(char in special_char for char in attrs['new_password']):
            raise serializers.ValidationError("password should have at least one special character $, @, #, %.")
        
        if attrs["new_password"] != attrs["new_confirm_password"]:
            raise serializers.ValidationError("password fields didn't match.")
        
        return attrs


# change password view
class ChangePasswordSerializer(serializers.Serializer):
    """
    Serializer for password change endpoint.
    """
    new_password = serializers.CharField(required=True)    
    new_confirm_password = serializers.CharField(required=True)    
   

    def validate(self, attrs):    
        
        # special character for password.
        special_char =['$', '@', '#', '%']
        
        if len(attrs['new_password']) < 6:
            raise serializers.ValidationError("password must be at least 6 characters long.")
    
        if len(attrs['new_password']) > 20:
            raise serializers.ValidationError("password length should be not be greater than 20.")  
        
        if not any(char.isdigit() for char in attrs['new_password']):
            raise serializers.ValidationError("password should have at least one numerical digit.")
        
        if not any(char.isupper() for char in attrs['new_password']):
            raise serializers.ValidationError("password should have at least one uppercase letter.")
       
        if not any(char.islower() for char in attrs['new_password']):
            raise serializers.ValidationError("password should have at least one lowercase letter.")
            
        if not any(char in special_char for char in attrs['new_password']):
            raise serializers.ValidationError("password should have at least one special character $, @, #, %.")
        
        if attrs["new_password"] != attrs["new_confirm_password"]:
            raise serializers.ValidationError("password fields didn't match.")
        
        return attrs

            
# Registration serializers
class RegisterSerializer(serializers.ModelSerializer):
    # profile_image = serializers.ImageField(required=False)
    confirm_password = serializers.CharField(write_only=True)
    otp = serializers.CharField(write_only=True, required=True)
    uuid = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email','mobile_no', 'otp', 'uuid', 'password', 'confirm_password']
   
    
    def validate(self, attrs):
        password = attrs.get('password')
        confirm_password = attrs.pop('confirm_password', None)
        
        # special character for password.
        special_char =['$', '@', '#', '%']
        
        if len(attrs['password']) < 6:
            raise serializers.ValidationError("password must be at least 6 characters long.")
    
        if len(attrs['password']) > 20:
            raise serializers.ValidationError("password length should be not be greater than 20.")  
        
        if not any(char.isdigit() for char in attrs['password']):
            raise serializers.ValidationError("password should have at least one numerical digit.")
        
        if not any(char.isupper() for char in attrs['password']):
            raise serializers.ValidationError("password should have at least one uppercase letter.")
       
        if not any(char.islower() for char in attrs['password']):
            raise serializers.ValidationError("password should have at least one lowercase letter.")
            
        if not any(char in special_char for char in attrs['password']):
            raise serializers.ValidationError("password should have at least one special character $, @, #, %.")

        if password != confirm_password:
            raise serializers.ValidationError("password fields didn't match.")

        return attrs
    

class UserProfileSerializer(serializers.ModelSerializer):
    
    # profile_image = serializers.ImageField(required=False)  # Allow profile image to be optional

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'mobile_no']


# user update serialzers
class UserUpdatePermissionSerialzers(serializers.ModelSerializer):
   
    class Meta:
        model = User
        fields = ['custom_permissions']
           
# custom token serializer           
class CustomTokenRefreshSerializer(serializers.Serializer):
    refresh = serializers.CharField(required=True)

    
# verfiy email serializer 
class GenerateOTPSerializer(serializers.Serializer):
    
    """
    Serializer for generate otp verify email.
    """
    email = serializers.EmailField(required=True)        
    
