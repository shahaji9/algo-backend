from django.db import models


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

