# -*- coding: utf-8 -*-
import uuid
from django.db import models
from django.conf import settings
User = settings.AUTH_USER_MODEL

from django.contrib.auth.models import Group

from django.contrib.auth.models import Permission

# Create your models here.

class Role(models.Model):
    name = models.CharField(max_length=50, null=False, blank=False, unique=True)
    permissions = models.ManyToManyField(Permission, related_name="roles", blank=True)
    created_by = models.ForeignKey(User, related_name="role_created_by", on_delete=models.PROTECT)
    updated_by = models.ForeignKey(User, related_name="role_updated_by", on_delete=models.PROTECT)
    created_on = models.DateTimeField(auto_now_add=True, null=True)
    updated_on = models.DateTimeField(auto_now=True, null=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name
    


# Create your models here.
class GroupPriority(models.Model):
    group = models.ForeignKey(Group,on_delete=models.PROTECT)
    priority = models.IntegerField(null=True)


class Source(models.Model):
    name = models.CharField(max_length=32, db_index=True, unique=True)
    parent = models.ForeignKey("Source", related_name="childsource",on_delete=models.PROTECT)
    uuid = models.CharField(max_length=128, default=uuid.uuid4)

    def __repr__ (self):
        parent_string = ''
        parent = self.parent
        while parent:
            parent_string += ' |--> ' + parent.name
            parent = parent.parent
        else:
            parent_string += ' |-->Root'

        return '<Source %s %s>' % (self.name, parent_string)


    def __str__ (self):

        parent_string = ''
        parent = self.parent
        while parent:
            parent_string += ' |--> ' + parent.name
            parent = parent.parent
        else:
            parent_string += ' |-->Root'

        return '<Source %s %s>' % (self.name, parent_string)


    def get_parent_route_set(self):
        parent = self.parent
        parent_list = [self]
        while parent:
            parent_list.append(parent)
            parent = parent.parent

        return set(parent_list)

class GroupSourceMap(models.Model):
    group = models.ForeignKey(Group,on_delete=models.PROTECT)
    source = models.ManyToManyField(Source)    