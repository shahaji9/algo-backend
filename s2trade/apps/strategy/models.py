from django.db import models

class Strategy(models.Model):
    SIGNAL_CHOICES = (
        ('BUY', 'BUY'),
        ('SELL', 'SELL'),
    )
    symbol = models.CharField(max_length=100, blank=True, null=True, unique=True)
    symbol_ltp = models.CharField(max_length=100, blank=True, null=True)
    signal = models.CharField(max_length=20, choices=SIGNAL_CHOICES, blank=True, null=True)
    buy = models.FloatField(default= 1,blank=True, null=True)
    stop_loss = models.FloatField(default=1, blank=True, null=True)
    # buy = models.DecimalField(max_digits=30, decimal_places=2, default = 0.00)
    # stop_loss = models.DecimalField(max_digits=30, decimal_places=2, default = 0.00)
    # stop_loss_trail = models.FloatField(blank=True, null=True)
    # stop_loss_trail = models.FloatField(default=buy - stop_loss,blank=True, null=True)
    stop_loss_trail = models.FloatField(blank=True, null=True)
    quantity = models.IntegerField(blank=True, null=True)
    live_ltp = models.FloatField(blank=True, null=True)
    buy_status = models.BooleanField(blank=True, null=True)
    full_exit_status = models.BooleanField(blank=True, null=True)
    current_sl_status = models.BooleanField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_on = models.DateTimeField(auto_now_add=True, null=True)
    updated_on = models.DateTimeField(auto_now=True, null=True)

    def __str__(self):
        return self.symbol

    @property 
    def get_stop_loss_trail(self):
        return self.buy - self.stop_loss