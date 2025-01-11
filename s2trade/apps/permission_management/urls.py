from django.urls import path
from . views import (ApiPermissionRoot, ViewModelLevelLoggedUserPermissionsList, ViewObjectLevelLoggedUserPermissionsList, CreateUserPermissions, RemoveUserPermissions, 
                    AssignObjectLevelPermission, RemoveObjectLevelPermission, CreateGroupPermissions, RemoveGroupPermissions, AddObjectLevelGroupPermissions, RemoveObjectLevelGroupPermissions,
                    ViewRoles, GetRole, CreateRole, UpdateRole, DeleteRole, CreateGroup, ViewGroups, ViewGroupLevelLoggedUserPermissions, GetGroup, ViewAllPermissions, UpdateGroup)

urlpatterns = [

    path('', ApiPermissionRoot.as_view(),name=ApiPermissionRoot.name),
    
    # model and object level permissions url
    path('view-all-permissions/', ViewAllPermissions.as_view(), name="view-all-permissions"),
    path('view-model-level-logged-user-permissions/', ViewModelLevelLoggedUserPermissionsList.as_view(), name="view-model-level-logged-user-permissions"),
    path('view-object-level-logged-user-permissions/', ViewObjectLevelLoggedUserPermissionsList.as_view(), name="view-object-level-logged-user-permissions"),
    path('add-permissions/', CreateUserPermissions.as_view(), name="add-permissions"),
    path('remove-permissions/', RemoveUserPermissions.as_view(), name="remove-permissions"),   
    path('add-object-permissions/', AssignObjectLevelPermission.as_view(), name="add-object-permissions"),   
    path('remove-object-permissions/', RemoveObjectLevelPermission.as_view(), name="remove-object-permissions"), 
    
    # group permissions urls
    path('view-group-level-logged-user-permissions/', ViewGroupLevelLoggedUserPermissions.as_view(), name='view-group-level-logged-user-permissions'),
    path('create-group/', CreateGroup.as_view(), name='create-group'),
    path('view-groups/', ViewGroups.as_view(), name='view-groups'),
    path('get-group/<int:pk>/', GetGroup.as_view(), name='get-group'),
    path('update-group/<int:pk>/', UpdateGroup.as_view(), name='update-group'),
    
    path('add-group-permissions/', CreateGroupPermissions.as_view(), name='add-group-permissions'), 
    path('remove-group-permissions/', RemoveGroupPermissions.as_view(), name='remove-group-permissions'), 
    path('add-group-object-permissions/', AddObjectLevelGroupPermissions.as_view(), name='add-group-object-permissions'), 
    path('remove-group-object-permissions/', RemoveObjectLevelGroupPermissions.as_view(), name='remove-group-object-permissions'), 
    
    # role urls
    path('view-roles/', ViewRoles.as_view(), name='view-roles'),
    path('get-role/<int:pk>/', GetRole.as_view(), name='get-role'),
    path('create-role/', CreateRole.as_view(), name='create-role'),
    path('update-role/<int:pk>/', UpdateRole.as_view(), name='update-role'),
    path('delete-role/<int:pk>/', DeleteRole.as_view(), name='delete-role'),
    
]