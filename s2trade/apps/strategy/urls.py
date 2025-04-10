from django.urls import path
from .views import(
   ViewStrategy,
   CreateStrategy,
   GetStrategy,
   UpdateStrategy,
   DeleteStrategy,

   ViewOrders,
   GetOrderLogs,
   ViewMultiOrdersLogs,
   GetMultiOrderLogs,
   GetBrokerOrderLogs,
   GetLocalOrderLogs,
   ViewCopyTradingOrders,
   GetCopyTradingOrderLogs,

   ViewPickleStrategy,
   GetTodaysProfitLoss,
   OptionsChainView,
   GetMainIndices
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
    path('get-orders-logs/<str:symbol>/', GetOrderLogs.as_view(), name='get-orders-logs'),
    path('view-copy-trading-orders-logs/', ViewCopyTradingOrders.as_view(), name='view-copy-trading-orders-logs'),
    path('get-copy-trading-orders-logs/<int:id>/', GetCopyTradingOrderLogs.as_view(), name='get-copy-trading-orders-logs'),
    
    

    # get Order Logs
    path('view-multi-orders-logs/', ViewMultiOrdersLogs.as_view(), name='view-multi-orders-logs'),
    path('get-multi-orders-logs/<str:symbol>/', GetMultiOrderLogs.as_view(), name='get-multi-orders-logs'),
    
    path('get-broker-orders-logs/', GetBrokerOrderLogs.as_view(), name='get-broker-orders-logs'),
    path('get-client-orders-logs/', GetLocalOrderLogs.as_view(), name='get-client-orders-logs'),

    path('view-pickle-strategy/<str:symbol>/', ViewPickleStrategy.as_view(), name='view-pickle-strategy'),

    path('view-profit/', GetTodaysProfitLoss.as_view(), name='view-strategy'),
    path('get-option-chain/', OptionsChainView.as_view(), name='get-option-chain'),

    path('view-main-indices/', GetMainIndices.as_view(), name='view-option-match'),


]