from django.db import models
from s2trade.apps.accounts.models import Comman

# class Brokers
class Brokers(Comman):
    broker_name = models.CharField(max_length=50, null=False, blank=False)

    def __str__(self):
        return self.broker_name