from rest_framework import status
from rest_framework import filters
from rest_framework import generics
from rest_framework.reverse import reverse
from rest_framework.response import Response

from django.db import transaction
from django.contrib import admin

# import permission
from rest_framework import permissions

# permission model
from guardian.models import UserObjectPermission
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType

# import filter
from rest_framework_guardian import filters
from rest_framework.filters import SearchFilter
from django_filters.rest_framework import DjangoFilterBackend

# import custom permissions
from s2trade.apps.permission_management.permissions import CustomObjectPermissions, IsAdmin, IsManager, IsEmployee,RoleBasedPermission, GlobalPermissions, CustomPermissionDenied
from rest_framework.permissions import DjangoModelPermissions, DjangoObjectPermissions


# jwt authentication
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.permissions import IsAuthenticated

# import object level permission 
from django.apps import apps
from guardian.shortcuts import assign_perm, remove_perm

# import comman function
from s2trade.apps.utils import ok_response, error_response

# import serailizer
from .serializers import (GroupSerializers, UserPermissionSerializer, ObjectLevelPermissionSerializer, GroupPermissionSerializer,RoleSerializer, RoleSerializers, PermissionsGroupSerializers, GroupObjectLevelPermissionSerializer)

# import model
from .models import Role
from django.contrib.auth.models import Group
from s2trade.apps.logs.models import UserPermissionsLogs, GroupPermissionsLogs

# import user
from django.contrib.auth import get_user_model
User = get_user_model()


''' server root api view '''
class ApiPermissionRoot(generics.GenericAPIView):
    name = 'permission-api-root'
    def get(self, request, *args, **kwargs):
        return Response(
            {                
                # model level permissions
                'view-all-permissions': reverse(ViewAllPermissions.name, request=request),
                'view-model-level-logged-user-permissions': reverse(ViewModelLevelLoggedUserPermissionsList.name, request=request),
                'view-object-level-logged-user-permissions': reverse(ViewObjectLevelLoggedUserPermissionsList.name, request=request),
                'add-permissions': reverse(CreateUserPermissions.name, request=request),
                'remove-permissions': reverse(RemoveUserPermissions.name, request=request),
                'add-object-permissions': reverse(AssignObjectLevelPermission.name, request=request),
                'remove-object-permissions': reverse(RemoveObjectLevelPermission.name, request=request),
                
                # add group permisiion
                'view-group-level-logged-user-permissions': reverse(ViewGroupLevelLoggedUserPermissions.name, request=request),
                'create-group': reverse(CreateGroup.name, request=request),
                'view-groups': reverse(ViewGroups.name, request=request),
                'add-group-permissions': reverse(CreateGroupPermissions.name, request=request),
                'remove-group-permissions': reverse(RemoveGroupPermissions.name, request=request),
                'add-group-object-permissions': reverse(AddObjectLevelGroupPermissions.name, request=request),
                'remove-group-object-permissions': reverse(RemoveObjectLevelGroupPermissions.name, request=request),
                
                # roles               
                'view-roles': reverse(ViewRoles.name, request=request),      
                'create-role': reverse(CreateRole.name, request=request),  
            })


# view groups list
class ViewGroups(generics.ListAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    serializer_class = GroupSerializers

    def get_queryset(self):
        queryset = Group.objects.order_by('-id').all()
        
        name = self.request.query_params.get('name', None)
        
        if name is not None:
            
            filter_kwargs = {}
            
            if name is not None:
                filter_kwargs['name__icontains'] = name
            
            if filter_kwargs:
                return queryset.filter(**filter_kwargs)
        else:
            return queryset

    name="view-groups"  
    
# get group
class GetGroup(generics.RetrieveAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    serializer_class = GroupSerializers

    def get_queryset(self):
        return Group.objects.all()
    
    def get(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return ok_response(data=serializer.data, message="Successfully retrieve group.")    

# create group
class CreateGroup(generics.CreateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,) 
    
    serializer_class = GroupSerializers 
    name="create-group"
    
    def get_queryset(self):
        return Group.objects.all()
          
    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        return ok_response(data=response.data, message="Successfully create group.")

    
    
# update group
class UpdateGroup(generics.RetrieveUpdateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,) 
    
    serializer_class = GroupSerializers 
    
    def get_queryset(self):
        return Group.objects.all()
          
    def put(self, request, *args, **kwargs):
        response = super().update(request, *args, **kwargs)
        return ok_response(data=response.data, message="Successfully update group.")
    
    # def perform_update(self, serializer):
    #     serializer.save(created_by_id=self.request.user.id, updated_by_id=self.request.user.id)    
         

# view logged user group permissions
class ViewGroupLevelLoggedUserPermissions(generics.ListAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated] 
    
    name = "view-group-level-logged-user-permissions"
    
    def get(self, request):
        user = self.request.user
        user_groups = user.groups.all()
        serialized_groups = PermissionsGroupSerializers(user_groups, many=True)
        
        data = serialized_groups.data
        for group_data in data:
            group = Group.objects.get(id=group_data['id'])
            permissions = [{"id": permission.id, "codename": permission.codename} for permission in group.permissions.all()]
            group_data['permissions'] = permissions

        return ok_response(data=data, message="Successfully get group permissions.")
    
    
# return all permission list
class ViewAllPermissions(generics.ListAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated] 
    name = "view-all-permissions"

    def get_queryset(self):
        return []

    def list(self, request, *args, **kwargs):
        permissions_model_wise = self.permissions_model_wise()
        data = [value for value in permissions_model_wise.values()]
        return ok_response(data=data, message="Permissions fetch successfully.")

    def permissions_model_wise(self):
        permissions_model_wise = {}

        for model, model_admin in admin.site._registry.items():
            content_type = ContentType.objects.get_for_model(model)
            app_label = content_type.app_label
            model_name = content_type.model
            full_model_name = f"{app_label}_{model_name}"

            # Exclude certain models
            if app_label in ["django_celery_beat", "django_celery_results", "authtoken", "token_blacklist"]:
                continue

            permissions = Permission.objects.filter(content_type=content_type)

            if permissions.exists():
                permissions_model_wise[full_model_name] = {
                    'app_label': app_label,
                    'model_name': model_name,
                    'permissions': [],
                    # 'object_permissions': []
                }

                for permission in permissions:
                    permission_id = permission.id
                    permission_codename = permission.codename
                    permissions_model_wise[full_model_name]['permissions'].append({
                        'id': permission_id,
                        'codename': permission_codename,
                    })

        return permissions_model_wise

# return logged user permission list
class ViewModelLevelLoggedUserPermissionsList(generics.ListAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated] 
    name = "view-model-level-logged-user-permissions"

    def get_queryset(self):
        return []

    def list(self, request, *args, **kwargs):
        permissions_model_wise = self.get_permissions_model_wise(self.request.user)
        return ok_response(data=permissions_model_wise, message="Model level permissions fetch successfully.")

    def get_permissions_model_wise(self, user):
        permissions_model_list = []

        for model, model_admin in admin.site._registry.items():
            content_type = ContentType.objects.get_for_model(model)
            app_label = content_type.app_label
            model_name = content_type.model
            full_model_name = f"{app_label}_{model_name}"
        
            # Exclude certain models
            if app_label in ["django_celery_beat", "django_celery_results", "authtoken", "token_blacklist"]:
                continue

            permissions = Permission.objects.filter(content_type=content_type)
            user_permissions = user.user_permissions.filter(content_type=content_type)
            
            if permissions.exists():
                model_permissions = {
                    'model_name': full_model_name,
                    'app_label': app_label,
                    'user_permissions': [],
                }

                for permission in permissions:
                    permission_id = permission.id
                    permission_codename = permission.codename
                    has_permission = permission in user_permissions

                    model_permissions['user_permissions'].append({
                        'id': permission_id,
                        'codename': permission_codename,
                        'has_permission': has_permission
                    })
                    
                permissions_model_list.append(model_permissions)

        return permissions_model_list

# object level permissions    
class ViewObjectLevelLoggedUserPermissionsList(generics.ListAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    name="view-object-level-logged-user-permissions" 
    
    def list(self, request, *args, **kwargs):
        permissions_model_wise = self.get_permissions_model_wise(self.request.user)
        return ok_response(data=permissions_model_wise, message="Object level permissions fetch successfully.")

    def get_permissions_model_wise(self, user):
        permissions_model_list = []

        for model, model_admin in admin.site._registry.items():
            content_type = ContentType.objects.get_for_model(model)
            app_label = content_type.app_label
            model_name = content_type.model
            full_model_name = f"{app_label}_{model_name}"
        
            # Exclude certain models
            if app_label in ["django_celery_beat", "django_celery_results", "authtoken", "token_blacklist"]:
                continue

            permissions = Permission.objects.filter(content_type=content_type)
        
            object_permissions = UserObjectPermission.objects.filter(user=user, content_type=content_type)

            if permissions.exists():
                model_permissions = {
                    'model_name': full_model_name,
                    'app_label': app_label,
                    'object_permissions': []
                }
                
                for obj_perm in object_permissions:
                    model_permissions['object_permissions'].append({
                        'id': obj_perm.id,
                        'permission': obj_perm.permission.codename,
                        'object_id': int(obj_perm.object_pk)
                        # Add more fields as needed
                    })

                permissions_model_list.append(model_permissions)

        return permissions_model_list
    
        
# class add user permissions
class CreateUserPermissions(generics.CreateAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated] 
    
    serializer_class = UserPermissionSerializer
    
    name='add-permissions'
    
    def post(self, request, *args, **kwargs):
        
        serializer = UserPermissionSerializer(data=request.data)
        
        if serializer.is_valid():
            user_id = serializer.validated_data['user_id']
            permission_codenames = serializer.validated_data['permission_codenames']

            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist: 
                return error_response(status_code=status.HTTP_404_NOT_FOUND, message="User not found.", error_details="User not found for ID: {}".format(user_id))
            
            try:
                with transaction.atomic():
                    # add new permissions
                    permissions = Permission.objects.filter(codename__in=permission_codenames)
                    user.user_permissions.add(*permissions)
                    
                    permissions_data = [{'codename': p.codename} for p in permissions]
                    
                    user_data = {
                        "first_name": user.first_name,
                        "last_name": user.last_name,
                        "email": user.email,
                        "mobile_no": user.mobile_no
                    }
                    # save logs
                    UserPermissionsLogs.objects.create(
                        user_json=user_data,
                        permission_json=permissions_data,
                        action="add",
                        permission_level="model level",
                        created_by=self.request.user,
                        updated_by=self.request.user
                    )
                    
                    return ok_response(data=permissions_data, message="Permission added successfully to user.")
            except:
                return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Faild permissions can not added.", error_details=permission_codenames)
        else:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="invalid data.", error_details=serializer.errors)

# remove user permissions
class RemoveUserPermissions(generics.CreateAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated] 
    
    serializer_class = UserPermissionSerializer
    
    name='remove-permissions'

    def post(self, request, *args, **kwargs):
        serializer = UserPermissionSerializer(data=request.data)
        
        if serializer.is_valid():
            user_id = serializer.validated_data['user_id']
            permission_codenames = serializer.validated_data['permission_codenames']

            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                return error_response(status_code=status.HTTP_404_NOT_FOUND, message="User not found.", error_details="User not found for ID: {}".format(user_id))

            try:
                with transaction.atomic():
                    # Remove specific permission 
                    permissions = Permission.objects.filter(codename__in=permission_codenames)

                    # Remove permissions in a single call
                    user.user_permissions.remove(*permissions)
                    permissions_data = [{'codename': p.codename} for p in permissions]
                    
                    user_data = {
                            "first_name": user.first_name,
                            "last_name": user.last_name,
                            "email": user.email,
                            "mobile_no": user.mobile_no
                        }
                        # save logs
                    UserPermissionsLogs.objects.create(
                        user_json=user_data,
                        permission_json=permissions_data,
                        action="remove",
                        permission_level="model level",
                        created_by=self.request.user,
                        updated_by=self.request.user
                    )
                    
                    return ok_response(data=permissions_data, message="Permission removed successfully to user.")
            except:
                return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Faild permissions can not removed.", error_details=permission_codenames)
        else:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="invalid data.", error_details=serializer.errors)

            

# add object level permissions
class AssignObjectLevelPermission(generics.CreateAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated] 
    
    serializer_class = ObjectLevelPermissionSerializer
    name="add-object-permissions"
    
    def post(self, request, *args, **kwargs):
        serializer = ObjectLevelPermissionSerializer(data=request.data)
        
        if serializer.is_valid():
            user_id = serializer.validated_data['user_id']
            permission_codenames = serializer.validated_data['permission_codenames']
            app_label = serializer.validated_data['app_label']
            model_name = serializer.validated_data['model_name']
            object_id = serializer.validated_data['object_id']
            
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                return error_response(status_code=status.HTTP_404_NOT_FOUND, message=f"User does not exist.", error_details="User not found for ID: {}".format(user_id))

            # Dynamically get the model using the app label and model name
            try:
                model = apps.get_model(app_label=app_label, model_name=model_name)
            except LookupError as e:
                return error_response(status_code=status.HTTP_404_NOT_FOUND, message=f"Model with app_label {app_label} and name {model_name} not found.", error_details=f"Error while retrieving model: {str(e)}")

            # Get the object instance using the model and object_id
            try:
                object_instance = model.objects.get(pk=object_id)
            except model.DoesNotExist:
                return error_response(status_code=status.HTTP_404_NOT_FOUND, message=f"Object with ID {object_id} not found.", error_details=f"Object with ID '{object_id}' not found.")

            try:
                
                permissions = Permission.objects.filter(codename__in=permission_codenames)
                permissions_data = [{'codename': p.codename} for p in permissions]
                    
                with transaction.atomic():
                    # Assign permissions dynamically
                    for codename in permissions:
                        assign_perm(codename, user, object_instance)

                    # Create data for user and permissions
                    user_data = {
                        "first_name": user.first_name,
                        "last_name": user.last_name,
                        "email": user.email,
                        "mobile_no": user.mobile_no
                    }

                    permissions_data = {
                        "permission_codenames": permissions,
                        "app_label": app_label,
                        "model_name": model_name,
                        "object_id": object_id
                    }

                    # Save logs
                    UserPermissionsLogs.objects.create(
                        user_json=user_data,
                        permission_json=permissions_data,
                        action="add",
                        permission_level="object level",
                        created_by=self.request.user,
                        updated_by=self.request.user
                    )

                    return ok_response(data=permission_codenames, message="Permissions assigned successfully.")

            except:
                return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Faild permissions can not assigned.", error_details=permission_codenames)
        else:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="invalid data.", error_details=serializer.errors)


# remove object level permission
class RemoveObjectLevelPermission(generics.CreateAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated] 
    
    serializer_class = ObjectLevelPermissionSerializer
    name = "remove-object-permissions"

    def post(self, request, *args, **kwargs):
        serializer = ObjectLevelPermissionSerializer(data=request.data)

        if serializer.is_valid():
            user_id = serializer.validated_data['user_id']
            permission_codenames = serializer.validated_data['permission_codenames']
            app_label = serializer.validated_data['app_label']
            model_name = serializer.validated_data['model_name']
            object_id = serializer.validated_data['object_id']

            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                return error_response(status_code=status.HTTP_404_NOT_FOUND, message=f"User does not exist.", error_details="User not found for ID: {}".format(user_id))

            # Dynamically get the model using the app label and model name
            try:
                model = apps.get_model(app_label=app_label, model_name=model_name)
            except LookupError as e:
                return error_response(status_code=status.HTTP_404_NOT_FOUND, message=f"Model with app_label {app_label} and name {model_name} not found.", error_details=f"Error while retrieving model: {str(e)}")

            # Get the object instance using the model and object_id
            try:
                object_instance = model.objects.get(pk=object_id)
            except model.DoesNotExist:
                return error_response(status_code=status.HTTP_404_NOT_FOUND, message=f"Object with ID {object_id} not found.", error_details=f"Object with ID '{object_id}' not found.")

            try:
                
                permissions = Permission.objects.filter(codename__in=permission_codenames)
                permissions_data = [{'codename': p.codename} for p in permissions]
                    
                with transaction.atomic():
                    # Remove permissions dynamically
                    for codename in permissions:
                        remove_perm(codename, user, object_instance)
                        
                    # Create data for user and permissions
                    user_data = {
                        "first_name": user.first_name,
                        "last_name": user.last_name,
                        "email": user.email,
                        "mobile_no": user.mobile_no
                    }

                    permissions_data = {
                        "permission_codenames": permissions_data,
                        "app_label": app_label,
                        "model_name": model_name,
                        "object_id": object_id
                    }

                    # Save logs
                    UserPermissionsLogs.objects.create(
                        user_json=user_data,
                        permission_json=permissions_data,
                        action="remove",
                        permission_level="object level",
                        created_by=self.request.user,
                        updated_by=self.request.user
                    )    

                    return ok_response(data=permission_codenames, message="Permissions removed successfully.")
            except:
                return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Faild permission can not removed.", error_details=permission_codenames)
        else:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Invalid data.", error_details=serializer.errors)
        

# class add group permissions
class CreateGroupPermissions(generics.CreateAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated] 
    
    serializer_class = GroupPermissionSerializer
    
    name='add-group-permissions'
    
    def post(self, request, *args, **kwargs):
        serializer = GroupPermissionSerializer(data=request.data)
        
        if serializer.is_valid():
            group_id = serializer.validated_data['group_id']
            permission_codenames = serializer.validated_data['permission_codenames']

            try:
                group = Group.objects.get(id=group_id)
            except Group.DoesNotExist: 
                return error_response(status_code=status.HTTP_404_NOT_FOUND, message="Group not found.", error_details="Group not found for ID: {}".format(group_id))
            
            try:
                with transaction.atomic():
                    # add new permissions
                    permissions = Permission.objects.filter(codename__in=permission_codenames)
                    group.permissions.add(*permissions)
                    
                    permissions_data = [{'codename': p.codename} for p in permissions]
                    
                    group_data = {
                        "group_name": group.name,
                    }
                    # save logs
                    GroupPermissionsLogs.objects.create(
                        group_json=group_data,
                        permission_json=permissions_data,
                        action="add",
                        permission_level="group level",
                        created_by=self.request.user,
                        updated_by=self.request.user
                    )
                    
                    return ok_response(data=permissions_data, message=f"{group.name} permissions added successfully.")
            except Exception as e:
                return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Failed, permissions cannot be added.", error_details=str(e))
        else:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Invalid data.", error_details=serializer.errors)



# class remove group permissions
class RemoveGroupPermissions(generics.CreateAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated] 
    
    serializer_class = GroupPermissionSerializer
    
    name='remove-group-permissions'
    
    def post(self, request, *args, **kwargs):
        serializer = GroupPermissionSerializer(data=request.data)
        
        if serializer.is_valid():
            group_id = serializer.validated_data['group_id']
            permission_codenames = serializer.validated_data['permission_codenames']

            try:
                group = Group.objects.get(id=group_id)
            except Group.DoesNotExist:
                return error_response(status_code=status.HTTP_404_NOT_FOUND, message="Group not found.", error_details="Group not found for ID: {}".format(group_id))

            try:
                with transaction.atomic():
                    # Remove specified permissions
                    permissions = Permission.objects.filter(codename__in=permission_codenames)
                    group.permissions.remove(*permissions)

                    removed_permissions_data = [{'codename': p.codename} for p in permissions]
                    
                    group_data = {
                        "group_name": group.name,
                    }
                    # save logs
                    GroupPermissionsLogs.objects.create(
                        group_json=group_data,
                        permission_json=removed_permissions_data,
                        action="remove",
                        permission_level="group level",
                        created_by=self.request.user,
                        updated_by=self.request.user
                    )

                    return ok_response(data={'removed_permissions': removed_permissions_data}, message=f"{group.name} permissions removed successfully.")
            except Exception as e:
                return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Failed to remove permissions.", error_details=str(e))
        else:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Invalid data.", error_details=serializer.errors)

# class Addgroup Object level permissions
class AddObjectLevelGroupPermissions(generics.CreateAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated, IsAdmin,)
    
    serializer_class = GroupObjectLevelPermissionSerializer
    name="add-group-object-permissions"
    
    def post(self, request, *args, **kwargs):

        serializer = self.get_serializer(data=request.data)
    
        if serializer.is_valid():
            group_id = serializer.validated_data["group_id"]
            permission_codenames = serializer.validated_data["permission_codenames"]
            app_label = serializer.validated_data["app_label"]
            model_name = serializer.validated_data["model_name"]
            object_id = serializer.validated_data["object_id"]
            
            # Dynamically get the model using the app label and model name
            try:
                model = apps.get_model(app_label=app_label, model_name=model_name)
            except LookupError as e:
                return error_response(status_code=status.HTTP_404_NOT_FOUND, message=f"Model with app_label {app_label} and name {model_name} not found.", error_details=f"Error while retrieving model: {str(e)}")

            # Get the object instance using the model and object_id
            try:
                object_instance = model.objects.get(pk=object_id)
            except model.DoesNotExist:
                return error_response(status_code=status.HTTP_404_NOT_FOUND, message=f"Object with ID {object_id} not found.", error_details=f"Object with ID '{object_id}' not found.")

            try:
                with transaction.atomic():
                  
                    # Assign permissions to groups
                    try:
                        group = Group.objects.get(id=group_id)
                        for codename in permission_codenames:
                            try:
                                permission = Permission.objects.get(codename=codename)
                            except Permission.DoesNotExist as e:
                                return error_response(status=status.HTTP_404_NOT_FOUND, message=f"error :Permission with codename {codename} does not exist.", error_details=str(e))
                           
                            assign_perm(codename, group, object_instance)
                            
                        permissions = Permission.objects.filter(codename__in=permission_codenames)    
                        permissions_data = [{'codename': p.codename} for p in permissions]
                    
                        group_data = {
                            "group_name": group.name,
                        }
                        # save logs
                        GroupPermissionsLogs.objects.create(
                            group_json=group_data,
                            permission_json=permissions_data,
                            action="add",
                            permission_level="group object level",
                            created_by=self.request.user,
                            updated_by=self.request.user
                        )
                            
                        return ok_response(data=serializer.data, message="Permissions assigned successfully.")    
                        
                    except Group.DoesNotExist:
                        return error_response(status_code=status.HTTP_404_NOT_FOUND, message=f"Group with ID {group_id} not found.", error_details=f"Group with ID '{group_id}' not found.")
                   
            except Exception as e:
                return error_response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, message="Error occurred while assigning permissions.", error_details=str(e))
                              
    
# remove group level object permissions    
class RemoveObjectLevelGroupPermissions(generics.CreateAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated, IsAdmin,)
    serializer_class = GroupObjectLevelPermissionSerializer
    name = "remove-group-object-permissions"
    
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
    
        if serializer.is_valid():
            group_id = serializer.validated_data["group_id"]
            permission_codenames = serializer.validated_data["permission_codenames"]
            app_label = serializer.validated_data["app_label"]
            model_name = serializer.validated_data["model_name"]
            object_id = serializer.validated_data["object_id"]
            
            try:
                model = apps.get_model(app_label=app_label, model_name=model_name)
            except LookupError as e:
                return error_response(status_code=status.HTTP_404_NOT_FOUND, message=f"Model with app_label {app_label} and name {model_name} not found.", error_details=str(e))

            try:
                object_instance = model.objects.get(pk=object_id)
            except model.DoesNotExist:
                return error_response(status_code=status.HTTP_404_NOT_FOUND, message=f"Object with ID {object_id} not found.", error_details=f"Object with ID '{object_id}' not found.")

            try:
                with transaction.atomic():
                    try:
                        group = Group.objects.get(id=group_id)
                        for codename in permission_codenames:
                            remove_perm(codename, group, object_instance)
                            
                        permissions = Permission.objects.filter(codename__in=permission_codenames)    
                        permissions_data = [{'codename': p.codename} for p in permissions]
                    
                        group_data = {
                            "group_name": group.name,
                        }
                        # save logs
                        GroupPermissionsLogs.objects.create(
                            group_json=group_data,
                            permission_json=permissions_data,
                            action="remove",
                            permission_level="group object level",
                            created_by=self.request.user,
                            updated_by=self.request.user
                        )     
                        return ok_response(data=serializer.data, message="Permissions removed successfully.")    
                         
                    except Group.DoesNotExist:
                        return error_response(status_code=status.HTTP_404_NOT_FOUND, message=f"Group with ID {group_id} not found.", error_details=f"Group with ID '{group_id}' not found.")
                   
            except Exception as e:
                return error_response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, message="Error occurred while removing permissions.", error_details=str(e))

        else:
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)    

# view roles list
class ViewRoles(generics.ListAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated, RoleBasedPermission | GlobalPermissions)
    
    serializer_class = RoleSerializers

    def get_queryset(self):
        queryset = Role.objects.filter(is_active=True).order_by('-id').all()
        
        name = self.request.query_params.get('role_name', None)
        
        if name is not None:
            
            filter_kwargs = {}
            
            if name is not None:
                filter_kwargs['name__icontains'] = name
            
            if filter_kwargs:
                queryset = queryset.filter(**filter_kwargs)

        return queryset.order_by('-created_on') 

    name="view-roles"       
    

# get role
class GetRole(generics.RetrieveAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated, RoleBasedPermission | GlobalPermissions)
    
    serializer_class = RoleSerializers

    def get_queryset(self):
        return Role.objects.filter(is_active=True)
    
    def get(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return ok_response(data=serializer.data, message="Successfully retrieve role.")


# class create role
class CreateRole(generics.CreateAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated, RoleBasedPermission | GlobalPermissions) 
    
    serializer_class = RoleSerializer
    name="create-role"
    
    def get_queryset(self):
        return Role.objects.filter(is_active=True).all()
    
    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        return ok_response(data=response.data, message="Successfully create role.")
            
    def perform_create(self, serializer):
        role = serializer.save(created_by_id=self.request.user.id, updated_by_id=self.request.user.id)

        # Check if the role is 'SuperAdmin'
        if role.name == 'SuperAdmin':
            # Get all permissions
            permissions = Permission.objects.all()

            # Add permissions to the newly created role
            role.permissions.set(permissions)
        
# update role
class UpdateRole(generics.RetrieveUpdateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated, RoleBasedPermission | GlobalPermissions) 
    
    serializer_class = RoleSerializer
    
    def get_queryset(self):
        return Role.objects.filter(is_active=True)
          
    def put(self, request, *args, **kwargs):
        response = super().update(request, *args, **kwargs)
        return ok_response(data=response.data, message="Successfully update role.")
    
    def perform_update(self, serializer):
        serializer.save(created_by_id=self.request.user.id, updated_by_id=self.request.user.id)    
         
# delete role
class DeleteRole(generics.RetrieveDestroyAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated, RoleBasedPermission | GlobalPermissions)
    
    serializer_class = RoleSerializers
    
    def get_queryset(self):
        return Role.objects.filter(is_active=True)
    
    def delete(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.is_active=False
        instance.save()
        serializer = self.get_serializer(instance)
        
        return ok_response(data=serializer.data, message="Successfully delete role.")    
    
