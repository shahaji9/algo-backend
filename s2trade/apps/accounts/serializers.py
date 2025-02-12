from rest_framework import serializers

from django.contrib.auth import get_user_model
User = get_user_model()

# import group
from guardian.models import UserObjectPermission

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
        fields = ('id', 'first_name', 'last_name', 'email', 'mobile_no','user_roles',  'is_superuser',  'groups',  'added_groups',
                  'user_permissions', 'object_permissions', 'get_user', 'update_user', 'delete_user', 'password', 'confirm_password', 'app_label', 'model_name',)
        model = User
        
    def __init__(self, *args, **kwargs):
        """ Make password required only on creation, but optional during update """
        super().__init__(*args, **kwargs)
        if self.instance:  # If instance exists, it's an update
            self.fields['password'].required = False
            self.fields['confirm_password'].required = False
        else:  # It's a create operation
            self.fields['password'].required = True
            self.fields['confirm_password'].required = True    
        
    # return app label
    def get_app_label(self, obj):
        return obj._meta.app_label

    # return model name
    def get_model_name(self, obj):
        return obj._meta.model_name  
       
    # # return user role    
    def get_user_roles(self, obj):
        return [{'id':role.id, 'role':role.name} for role in obj.roles.all()]
        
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
        """
        Validate password and confirm_password only for creation.
        """
        if self.instance is None:  # This means we are creating a new user
            password = attrs.get('password')
            confirm_password = attrs.pop('confirm_password', None)

            if not password or not confirm_password:
                raise serializers.ValidationError("Both password and confirm_password are required.")
            if password != confirm_password:
                raise serializers.ValidationError("Passwords do not match.")
        
        return attrs
    
    def create(self, validated_data):
        """
        Create a new user with a hashed password.
        """
        password = validated_data.pop('password', None)
        validated_data.pop('confirm_password', None)  # Remove confirm_password since we don't store it

        # roles_data = validated_data.pop('roles', None)
        groups_data = validated_data.pop('groups', None)

        instance = self.Meta.model(**validated_data)
        if password:
            instance.set_password(password)  # Hash the password
        instance.save()

        # if roles_data and hasattr(instance, 'roles'):
        #     instance.roles.set(roles_data)  # Assign roles

        if groups_data:
            instance.groups.set(groups_data)  # Assign groups

        return instance

    def update(self, instance, validated_data):
        """
        Exclude password & confirm_password fields during update.
        """
        validated_data.pop('password', None)  # Remove password from update payload
        validated_data.pop('confirm_password', None)  # Remove confirm_password from update payload

        roles_data = validated_data.pop('roles', None)
        groups_data = validated_data.pop('groups', None)

        # Update other fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.save()

        if roles_data and hasattr(instance, 'roles'):
            instance.roles.set(roles_data)  # Update roles if provided

        if groups_data:
            instance.groups.set(groups_data)  # Update groups if provided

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
    
