from django.contrib import admin
from django.forms import ModelForm
from django import forms
from django.contrib.auth.models import  Permission
from django.contrib.contenttypes.models import ContentType

from django.utils.translation import gettext_lazy as _

from .models import Role, GroupPriority, GroupSourceMap
from s2trade.apps.permission_management.permissions import ObjectLevelAdminPermissions

# register role model
class RoleAdmin(ObjectLevelAdminPermissions, admin.ModelAdmin):
    list_display = ('name', 'created_by', 'updated_by', 'created_on', 'updated_on', 'is_active')
    
admin.site.register(Role, RoleAdmin)  


class UserPermissionForm(ModelForm):
    
    content_type = forms.ModelChoiceField(queryset=ContentType.objects.filter(app_label__iexact='ACCESS_CONTROL'))
    
    class Meta:
        model = Permission
        fields = ('codename', 'name', 'content_type')
        labels = {
            'codename': _('PermissionName'),
            'name': _('Description'),
            'content_type':_('Domain')
        }
        help_texts = {
            'name': _('Description'),
            'codename': _('Permission Short Identifier'),
            'content_type': _('Domain of Permission')
        }
        
        

def admin_method_attributes(**outer_kwargs):
    """ Wrap an admin method with passed arguments as attributes and values.
    DRY way of extremely common admin manipulation such as setting short_description, allow_tags, etc.
    """
    def method_decorator(func):
        for kw, arg in outer_kwargs.items():
            setattr(func, kw, arg)
        return func
    return method_decorator

class UserPermissionsAdmin(admin.ModelAdmin):
    list_display = ('id', 'code_name', 'description', 'domain')
    ordering = ('codename', 'content_type',)
    search_fields = ('codename',)
    list_filter = ('content_type',)
    form = UserPermissionForm
    
    def get_queryset(self, request):
        qs = super(UserPermissionsAdmin, self).get_queryset(request)
        qs = qs.filter(content_type__app_label='ACCESS_CONTROL')
        # print "Here----->"
        return qs
        
        

    @admin_method_attributes(short_description='PermissionCodeName', allow_tags=True)
    def code_name(self, obj):
        return obj.codename
    
    @admin_method_attributes(short_description='PermissionDescription', allow_tags=True)
    def description(self, obj):
        return obj.name
    
    @admin_method_attributes(short_description='Domain', allow_tags=True)
    def domain(self, obj):
        return obj.content_type
    
class GroupPriorityAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'priority')
    ordering = ('priority', 'group',)
    search_fields = ('group',)
    list_filter = ('priority','group')
    

admin.site.register(GroupPriority, GroupPriorityAdmin)
admin.site.register(Permission, UserPermissionsAdmin)


class GroupSourceMapAdmin(admin.ModelAdmin):
    list_display =  ('id', 'group', 'get_sources',)
    search_fields = ('get_sources', 'group',)
    ordering = ('group',)

    def get_sources(self, obj):
        return "\n".join([p.name for p in obj.source.all()])
admin.site.register(GroupSourceMap, GroupSourceMapAdmin)