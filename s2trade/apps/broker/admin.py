from django.contrib import admin
from .models import Brokers

class BrokersAdmin(admin.ModelAdmin):
    list_display = ('id', 'broker_name', 'created_on', 'updated_on', 'is_active') 
    search_fields = ('broker_name',)  
    list_filter = ('broker_name',) 

# Register the model with the admin site
admin.site.register(Brokers, BrokersAdmin)
