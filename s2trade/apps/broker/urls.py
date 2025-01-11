from django.urls import path
from .views import (
    FyersLoginAPIView,
    ViewBrokers,
    CreateBroker,
    GetBroker,
    UpdateBroker,
    DeleteBroker,

    )

urlpatterns = [
    path('fyers-login/', FyersLoginAPIView.as_view(), name='fyers-login'),

    # BROKER URLS 
    path('view-broker/', ViewBrokers.as_view(), name='view-broker'),
    path('create-broker/', CreateBroker.as_view(), name='create-broker'),
    path('get-broker/<int:pk>/', GetBroker.as_view(), name='get-broker'),
    path('update-broker/<int:pk>/', UpdateBroker.as_view(), name='update-broker'),
    path('delete-broker/<int:pk>/', DeleteBroker.as_view(), name='delete-broker'),

   
]