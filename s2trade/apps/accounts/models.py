from django.db import models
from django.utils import timezone

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin, Group, Permission
from django.utils.translation import gettext_lazy as _
from s2trade.apps.permission_management.models import Role


class BrokerAccount(models.Model):
    broker_name = models.CharField(max_length=50, choices=[
        ('zerodha', 'Zerodha'),
        ('fyers', 'Fyers'),
        ('kite', 'Kite'),
    ], verbose_name="Broker Name")

    app_id = models.CharField(max_length=250)
    secret_id = models.CharField(max_length=250)
    redirect_uri = models.CharField(max_length=250)
    access_token = models.TextField(null=True, blank=True)
    app_type = models.CharField(max_length=10, null=True, blank=True, verbose_name="App Type")
    fy_id = models.CharField(max_length=50, null=True, blank=True, verbose_name="Fyers ID")
    app_id_type = models.CharField(max_length=10, null=True, blank=True, default="2", verbose_name="App ID Type")
    totp_key = models.CharField(max_length=50, null=True, blank=True, verbose_name="TOTP Key")
    pin = models.CharField(max_length=10, null=True, blank=True, verbose_name="User PIN")

    # Ensure that is_active field is present
    is_active = models.BooleanField(default=True, verbose_name="Is Active")

    def __str__(self):
        return self.app_id

class AccountManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)

        return self.create_user(email, password, **extra_fields)

class User(AbstractBaseUser, PermissionsMixin):
    first_name = models.CharField(max_length=150, blank=False, null=False)
    last_name = models.CharField(max_length=150, blank=True, null=True)
    email = models.EmailField(max_length=50, blank=False, null=False, unique=True)
    mobile_no = models.CharField(max_length=15, blank=True, null=True)
    # roles = models.ManyToManyField(Role)
    email_verify = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)
    last_login = models.DateTimeField(null=True)
    is_active = models.BooleanField(default=True)
    
    # roles = models.ManyToManyField(Role, blank=True)
    groups = models.ManyToManyField(
        Group,
        verbose_name=_('groups'),
        blank=True,
        help_text=_('The groups this user belongs to.'),
        related_name='accounts_user_groups'  # You can choose a different name here
    )

    # Add a related_name to the user_permissions field
    user_permissions = models.ManyToManyField(
        Permission,
        verbose_name=_('user permissions'),
        blank=True,
        help_text=_('Specific permissions for this user.'),
        related_name='accounts_user_permissions'  # You can choose a different name here
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = AccountManager()

    def __str__(self):
        return self.email