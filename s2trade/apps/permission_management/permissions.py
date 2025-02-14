from rest_framework import permissions
from rest_framework.permissions import SAFE_METHODS, DjangoObjectPermissions, DjangoModelPermissions

from guardian.admin import GuardedModelAdmin
from guardian.shortcuts import get_objects_for_user
from rest_framework.exceptions import PermissionDenied

from s2trade.apps.permission_management.models import Role

# comman object level permission in admin side
class ObjectLevelAdminPermissions(GuardedModelAdmin):
    
    def has_module_permission(self, request):
        if super().has_module_permission(request):
            return True
        return self.get_model_objects(request).exists()

    def get_queryset(self, request):
        if request.user.is_superuser:
            return super().get_queryset(request)
        data = self.get_model_objects(request)
        return data

    def get_model_objects(self, request, action=None, klass=None):
        opts = self.opts
        actions = [action] if action else ['view','edit','delete']
        klass = klass if klass else opts.model
        model_name = klass._meta.model_name
        return get_objects_for_user(user=request.user, perms=[f'{perm}_{model_name}' for perm in actions], klass=klass, any_perm=True)

    def has_permission(self, request, obj, action):
        opts = self.opts
        code_name = f'{action}_{opts.model_name}'
        if obj:
            return request.user.has_perm(f'{opts.app_label}.{code_name}', obj)
        else:
            return self.get_model_objects(request).exists()

    def has_view_permission(self, request, obj=None):
        return self.has_permission(request, obj, 'view')

    def has_change_permission(self, request, obj=None):
        return self.has_permission(request, obj, 'change')

    def has_delete_permission(self, request, obj=None):
        return self.has_permission(request, obj, 'delete')



# model level and object level permission in api side
class CustomObjectPermissions(permissions.DjangoObjectPermissions):
    
    """ 
    Similar to `DjangoObjectPermissions`, but adding 'view' permissions.
    """
    
    perms_map = {
        'GET': ['%(app_label)s.view_%(model_name)s'],
        'OPTIONS': ['%(app_label)s.view_%(model_name)s'],
        'HEAD': ['%(app_label)s.view_%(model_name)s'],
        'POST': ['%(app_label)s.add_%(model_name)s'],
        'PUT': ['%(app_label)s.change_%(model_name)s'],
        'PATCH': ['%(app_label)s.change_%(model_name)s'],
        'DELETE': ['%(app_label)s.delete_%(model_name)s'],
    }
    

# handle group permission
class GroupPermission(permissions.BasePermission):
    def has_permission(self, request, view):
       
        required_groups = self.get_required_groups(request.user)
        result = any(request.user.groups.filter(name=group).exists() for group in required_groups)
        return result
    
    def get_required_groups(self, user):
        if user and user.groups.exists():
            return list(user.groups.values_list('name', flat=True))
        return []

# group and custom permission mixin
class GroupOrCustomPermission(permissions.BasePermission):
    def has_permission(self, request, view):
        group_permission = GroupPermission().has_permission(request, view)
        object_permission = CustomObjectPermissions().has_permission(request, view)
       
        return object_permission or group_permission 


""" commited code running but test cases runnig problem """
# class RolesPermission(permissions.BasePermission):
    
#     def has_permission(self, request, view):  
#         user_roles = []
#         role = request.user.profile.roles.all()
#         if request.user.is_authenticated and role:
#             for i in role:
#                 user_roles.append(i.role_name)
#             if request.user.is_authenticated and 'Gifgp_server' in user_roles:
#                 return True  
#             return False     
#         return False    


# class CustomDjangoModelPermissions(DjangoModelPermissions):

#     def __init__(self):
#         self.perms_map['GET'] = ['%(app_label)s.view_%(model_name)s']



# class PostUserWrirePermissions(DjangoObjectPermissions):
    
#     message = "Editing products is resrticated to the bulk order authoer only."    
#     def has_object_permission(self, request, view, obj):   
#         if request.method in SAFE_METHODS:
#             return True
#         return obj.author == request.user
""" commited code running but test cases runnig problem """


# Manage Roles

# check IsAdmin role permissions
class IsAdmin(permissions.BasePermission):
   
    def has_permission(self, request, view):
        try:
            admin_role = Role.objects.get(name='Admin') 
        except Role.DoesNotExist:
            admin_role = None

        role_list = request.user.roles.all()
        if admin_role in role_list or request.user.is_superuser:
            return True
        return False
            
# check IsManager role permission          
class IsManager(permissions.BasePermission):
   
    def has_permission(self, request, view):
        try:
            candidate_role = Role.objects.get(name='Manager')
        except Role.DoesNotExist:
            candidate_role = None    
            
        role_list = request.user.roles.all()     
        if candidate_role in role_list or request.user.is_superuser:
            return True
        return False
    
    
# check IsEmployee role permission          
class IsEmployee(permissions.BasePermission):
   
    def has_permission(self, request, view):
        try:
            candidate_role = Role.objects.get(name='Employee')
        except Role.DoesNotExist:
            candidate_role = None    
            
        role_list = request.user.roles.all()     
        if candidate_role in role_list or request.user.is_superuser:
            return True
        return False    
    # base model
class BasePermissionWithModelInfo(permissions.BasePermission):
    """
    Base class to handle common model and app label retrieval.
    """

    # get model info
    def _get_model_info(self, view):
        """
        Determine the model name and app label from the view's queryset or serializer class.
        """
        for attr in ['queryset', 'serializer_class']:
            model = getattr(view, attr, None)
            if model:
                if attr == 'serializer_class' and hasattr(model.Meta, 'model'):
                    model = model.Meta.model
                return model._meta.model_name, model._meta.app_label

        queryset = getattr(view, 'get_queryset', lambda: None)()
        if queryset:
            return queryset.model._meta.model_name, queryset.model._meta.app_label

        raise ValueError("Model and app label cannot be determined from the view")

    # get permission code name
    def _get_permission_codename(self, request, app_label, model_name):
        """
        Define the mapping of HTTP methods to permission codenames and return the permission codename.
        """
        permissions_mapping = {
            'GET': f'{app_label}.view_{model_name}',
            'POST': f'{app_label}.add_{model_name}',
            'PUT': f'{app_label}.change_{model_name}',
            'PATCH': f'{app_label}.change_{model_name}',
            'DELETE': f'{app_label}.delete_{model_name}'
        }
        permission_codename = permissions_mapping.get(request.method)
        if permission_codename:
            _, codename = permission_codename.split('.', 1)
            # Check if the user has been explicitly denied the permission (exclude permission)
            if request.user.exclude_permissions.filter(codename=codename).exists():
                return None
            return permission_codename
        return None



# global permissions
class GlobalPermissions(BasePermissionWithModelInfo):
    """
    Custom permission to check global permissions dynamically based on model name.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Check if the user is a superuser or has a SuperAdmin role
        if request.user.is_superuser or self.is_superadmin(request.user):
            return True

        # Get the model name and app label dynamically
        model_name, app_label = self._get_model_info(view)
        
        # Get the permission codename
        permission_codename = self._get_permission_codename(request, app_label, model_name)
        if permission_codename:
            return self.has_global_permission(request, permission_codename)

        return False

    def has_global_permission(self, request, permission_codename):
        # Check if the user has the specified global permission
        return request.user.has_perm(permission_codename)
    
    def is_superadmin(self, user):
        # Check if the user has a SuperAdmin role
        return user.roles.filter(name='SuperAdmin').exists()



# return role based permissions
class RoleBasedPermission(BasePermissionWithModelInfo):
    """
    Custom permission to check role-based permissions dynamically based on model name and HTTP method.
    Includes handling of user-specific include and exclude permissions.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        # Check if the user is a superuser or has a SuperAdmin role
        if request.user.is_superuser or self.is_superadmin(request.user):
            return True

        # Get the model name and app label dynamically
        model_name, app_label = self._get_model_info(view)

        # Get the permission codename
        permission_codename = self._get_permission_codename(request, app_label, model_name)
        if permission_codename:
            # Extract just the codename part
            _, codename = permission_codename.split('.', 1)

            # Check if the user has been explicitly denied the permission (exclude permission)
            if request.user.exclude_permissions.filter(codename=codename).exists():
                return False

            # Check role-based permissions
            user_roles = request.user.roles.all()
            if user_roles:
                for role in user_roles:
                    permissions_for_role = role.permissions.all()
                    if permissions_for_role.filter(codename=codename).exists():
                        return True

        return False

    def is_superadmin(self, user):
        # Check if the user has a SuperAdmin role
        return user.roles.filter(name='SuperAdmin').exists()



# custome permission denied
class CustomPermissionDenied(PermissionDenied):
    def __init__(self, detail=None, code=None):
        if detail is None:
            detail = "You do not have permission to perform this action."
        self.detail = detail

    def is_superadmin(self, user):
        # Check if the user has a SuperAdmin role
        return user.roles.filter(name='SuperAdmin').exists()

    