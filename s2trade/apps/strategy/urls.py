from django.urls import path
from .views import(
   ViewStrategy,
   CreateStrategy,
   GetStrategy,
   UpdateStrategy,
   DeleteStrategy,

   ViewOrders,
   ViewMultiOrdersLogs

)

urlpatterns = [
    
    # Strategy URLS 
    path('view-strategy/', ViewStrategy.as_view(), name='view-strategy'),
    path('get-strategy/<int:pk>/', GetStrategy.as_view(), name='get-strategy'),
    path('create-strategy/', CreateStrategy.as_view(), name='create-strategy'),
    path('update-strategy/<int:pk>/', UpdateStrategy.as_view(), name='update-strategy'),
    path('delete-strategy/<int:pk>/', DeleteStrategy.as_view(), name='delete-strategy'),

    # Order Logs
    path('view-orders-logs/', ViewOrders.as_view(), name='view-orders-logs'),
    path('view-multi-orders-logs/', ViewMultiOrdersLogs.as_view(), name='view-multi-orders-logs'),


]