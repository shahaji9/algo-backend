from django.urls import path
from .views import (
    FyersLoginAPIView,
    # LogoutFyer,
    ToggleTradingStatus,
    ToggleIsMasterStatus,

    DematProfileAPIView,
    FyerOrdersAPIView,
    FyerOrdersExitAPIView,
    
    ViewBrokers,
    CreateBroker,
    GetBroker,
    UpdateBroker,
    DeleteBroker,

    ViewUserDematAccount,
    CreateUserDematAccount,
    GetUserDematAccount,
    UpdateUserDematAccount,
    DeleteUserDematAccount,

    ViewIndicesMaster,
    CreateIndicesMaster,
    GetIndicesMaster,
    UpdateIndicesMaster,
    DeleteIndicesMaster,

    AngelOneLoginAPIView,
    AngelOneOrdersAPIView,
    BrokerLoginAPIView,
    DhanOrdersAPIView,
    BrokerOrdersAPIView,
    BrokerOrdersAllUsersAPIView,
    BrokerPositionsAllUsersAPIView,
    LogoutBroker,

    FetchFund,
    FollowTrader,
    ViewFollowers,

    ViewUserDematAccountLogs,
    ExitDhanOrder,
    CancelDhanOrdersView,
    CancelPendingOrdersView
)

urlpatterns = [
    path('fyers-login/', FyersLoginAPIView.as_view(), name='fyers-login'),
    # path('logout-fyer/<str:client_id>/', LogoutFyer.as_view(), name='logout-fyer'),
    path('logout-broker/', LogoutBroker.as_view(), name='logout-fyer'),
    path('toggle-trading/<str:client_id>/', ToggleTradingStatus.as_view(), name='toggle-trading'),
    path('toggle-is-master/<str:client_id>/', ToggleIsMasterStatus.as_view(), name='toggle-is-master'),


    path('demat-profile/', DematProfileAPIView.as_view(), name='demat-profile'),
    path('fyers-orders/', FyerOrdersAPIView.as_view(), name='fyers-orders'),
    path('fyers-orders-exit/', FyerOrdersExitAPIView.as_view(), name='fyers-orders-exit'),

    # BROKER URLS 
    path('view-brokers/', ViewBrokers.as_view(), name='view-broker'),
    path('create-broker/', CreateBroker.as_view(), name='create-broker'),
    path('get-broker/<int:pk>/', GetBroker.as_view(), name='get-broker'),
    path('update-broker/<int:pk>/', UpdateBroker.as_view(), name='update-broker'),
    path('delete-broker/<int:pk>/', DeleteBroker.as_view(), name='delete-broker'),

    # UserDematAccount urls
    path('view-demat-accounts/', ViewUserDematAccount.as_view(), name='view-demat-accounts'),
    path('create-demat-account/', CreateUserDematAccount.as_view(), name='create-demat-account'),
    path('get-demat-account/<int:pk>/', GetUserDematAccount.as_view(), name='get-demat-account'),
    path('update-demat-account/<int:pk>/', UpdateUserDematAccount.as_view(), name='update-demat-account'),
    path('delete-demat-account/<int:pk>/', DeleteUserDematAccount.as_view(), name='delete-demat-account'),

    # IndicesMaster urls
    path('view-indice-masters/', ViewIndicesMaster.as_view(), name='view-indice-masters'),
    path('create-indice-master/', CreateIndicesMaster.as_view(), name='create-indice-master'),
    path('get-indice-master/<int:pk>/', GetIndicesMaster.as_view(), name='get-indice-master'),
    path('update-indice-master/<int:pk>/', UpdateIndicesMaster.as_view(), name='update-indice-master'),
    path('delete-indice-master/<int:pk>/', DeleteIndicesMaster.as_view(), name='delete-indice-master'),

    # AngelOne API
    path('angelone-login/', AngelOneLoginAPIView.as_view(), name='angelone-login'),
    path('angelone-orders/', AngelOneOrdersAPIView.as_view(), name='angelone-orders'),
    path('broker-login/', BrokerLoginAPIView.as_view(), name='broker-login'),
    path('dhan-orders/', DhanOrdersAPIView.as_view(), name='dhan-orders'),
    path('broker-orders/', BrokerOrdersAPIView.as_view(), name='broker-orders'),
    path('broker-orders-all-user/', BrokerOrdersAllUsersAPIView.as_view(), name='broker-orders-all-user'),
    path('broker-positions-all-user/', BrokerPositionsAllUsersAPIView.as_view(), name='broker-positions-all-user'),
    path('broker-exit-position-user/', ExitDhanOrder.as_view(), name='broker-exit-position-user'),
    path('dhan-cancel-pending-order/', CancelDhanOrdersView.as_view(), name='dhan-cancel-pending-order'),
    path('cancel-pending-order/', CancelPendingOrdersView.as_view(), name='cancel-pending-order'),

    # Get funds
    path('fetch-fund/', FetchFund.as_view(), name='fetch-fund'),

    path('follow-trader/', FollowTrader.as_view(), name='follow-trader'),
    path('view-followers/', ViewFollowers.as_view(), name='view-followers'),
    path('view-user-demat-account-logs/', ViewUserDematAccountLogs.as_view(), name='view-user-demat-account-logs'),

]