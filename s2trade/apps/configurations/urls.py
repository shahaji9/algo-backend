from django.urls import path
from .views import ApiConfigurationRoot, ViewSMTPConfigurations, CreateSMTPConfiguration, GetSMTPConfiguration, UpdateSMTPConfiguration, DeleteSMTPConfiguration

urlpatterns = [
    
    path('', ApiConfigurationRoot.as_view(),name=ApiConfigurationRoot.name),
    
    path('view-smtp-configurations/', ViewSMTPConfigurations.as_view(), name='view-smtp-configurations'),
    path('create-smtp-configuration/', CreateSMTPConfiguration.as_view(), name='create-smtp-configuration'),
    path('get-smtp-configuration/<int:pk>/', GetSMTPConfiguration.as_view(), name='get-smtp-configuration'),
    path('update-smtp-configuration/<int:pk>/', UpdateSMTPConfiguration.as_view(), name='update-smtp-configuration'),
    path('delete-smtp-configuration/<int:pk>/', DeleteSMTPConfiguration.as_view(), name='delete-smtp-configuration'),
]