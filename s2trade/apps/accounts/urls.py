from django.urls import path
from .views import FyersLoginAPIView

urlpatterns = [
    path('fyers-login/', FyersLoginAPIView.as_view(), name='fyers-login'),
]