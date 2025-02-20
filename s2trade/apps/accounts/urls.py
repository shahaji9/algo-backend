from django.urls import path
from .views import (
    Registration,
    Login,
    Profile,
    UpdateProfile,
    CustomTokenRefreshView,
    CustomTokenVerifyView,
    ResetPasswordView,
    ForgotPasswordView,
    ChangePasswordView,
    ChangeUserPasswordView,
    CustomTokenBlacklistView,
    GenerateOTPAPIView,
    GetAllUsers,
    CreateUser,
    GetUser,
    UpdateUser,
    DeleteUser,
    DashboardCount
)
urlpatterns = [
    # Account Management
    path('registration/', Registration.as_view(), name='registration'),
    path('token-access/', Login.as_view(), name='token-obtain-pair'),

    # Profile Management
    path('profile/', Profile.as_view(), name='profile'),
    path('update-profile/', UpdateProfile.as_view(), name='update-profile'),

    # Token Management
    path('token-refresh/', CustomTokenRefreshView.as_view(), name='token-refresh'),
    path('token-verify/', CustomTokenVerifyView.as_view(), name='token-verify'),
    path('token-blacklist/', CustomTokenBlacklistView.as_view(), name='token-blacklist'),

    # Password Management
    path('reset-password/', ResetPasswordView.as_view(), name='reset-password'),
    path('forgot-user-password/', ForgotPasswordView.as_view(), name='forgot-user-password'),
    path('change-password/', ChangePasswordView.as_view(), name='change-password'),
    path('change-user-password/<int:id>/', ChangeUserPasswordView.as_view(), name='change-user-password'),

    # Email Verification
    path('generate-otp/', GenerateOTPAPIView.as_view(), name='generate-otp'),

    # User Management
    path('get-all-users/', GetAllUsers.as_view(), name='get-all-users'),
    path('create-user/', CreateUser.as_view(), name='create-user'),
    path('get-user/<int:pk>/', GetUser.as_view(), name='get-user'),
    path('update-user/<int:pk>/', UpdateUser.as_view(), name='update-user'),
    path('delete-user/<int:pk>/', DeleteUser.as_view(), name='delete-user'),
    path('get-count-dashboard/', DashboardCount.as_view(), name='get-all-users'),
    
]