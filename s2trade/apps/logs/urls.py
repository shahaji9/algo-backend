from django.urls import path

from .views import (ApiLogsRoot, ViewOtpLogs, GetOtpLogs, ViewResetPasswordOtpLogs, GetResetPasswordOTPLog, ViewPermissionsLogs,
                    GetUserPermissionLog, ViewGroupsLogs, GetGroupPermissionLog)


urlpatterns = [
    
    path('', ApiLogsRoot.as_view(), name=ApiLogsRoot.name),
    
    # logs urls
    path('view-otp-logs/', ViewOtpLogs.as_view(), name='view-otp-logs'),
    path('get-otp-logs/<int:pk>/', GetOtpLogs.as_view(), name='get-otp-logs'),
    path('view-reset-password-logs/', ViewResetPasswordOtpLogs.as_view(), name='view-reset-password-logs'),
    path('get-reset-password-logs/<int:pk>/', GetResetPasswordOTPLog.as_view(), name='get-reset-password-logs'),
    
    # permission logs
    path('view-permissions-logs/', ViewPermissionsLogs.as_view(), name='view-permissions-logs'),
    path('get-user-permission-log/<int:pk>/', GetUserPermissionLog.as_view(), name='get-user-permission-log'),
    
    # view group logs
    path('view-groups-logs/', ViewGroupsLogs.as_view(), name='view-groups-logs'),
    path('get-group-log/<int:pk>/', GetGroupPermissionLog.as_view(), name='get-group-log'),
]