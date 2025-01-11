from rest_framework import permissions
from rest_framework.permissions import SAFE_METHODS, DjangoObjectPermissions, DjangoModelPermissions

from guardian.admin import GuardedModelAdmin
from guardian.shortcuts import get_objects_for_user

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