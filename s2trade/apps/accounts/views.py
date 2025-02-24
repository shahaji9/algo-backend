# Standard library imports
import logging

# Third-party imports
from rest_framework import status, generics
from rest_framework.response import Response
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import (
    IsAuthenticated,
    DjangoModelPermissions,
    DjangoObjectPermissions,
)
from rest_framework_simplejwt.views import TokenVerifyView, TokenBlacklistView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.filters import SearchFilter
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework_guardian import filters
from django.contrib.auth import authenticate, get_user_model

# Local app imports
from .serializers import (
    ForgotPasswordSerializer,
    ChangePasswordSerializer,
    ResetPasswordSerializer,
    RegisterSerializer,
    UserProfileSerializer,
    UserLoginSerializer,
    CustomTokenRefreshSerializer,
    GenerateOTPSerializer,
    UserManagementSerializer,
)
from .managers import GenerateUUIDOTP

from s2trade.apps.utils import ok_response, error_response
from s2trade.apps.logs.models import OTPlogs, ResetPasswordOTPLogs
from s2trade.apps.configurations.models import SMTPEmailConfigrations
from s2trade.apps.permission_management.permissions import (
    CustomObjectPermissions,
    IsAdmin,
)
from s2trade.apps.permission_management.models import Role
from s2trade.apps.broker.models import Brokers,UserDematAccount

from s2trade.settings import redis_client

# Get the user model
User = get_user_model()

# Notes:
# - This file includes imports for standard libraries, third-party libraries, and local app modules.
# - Grouping imports makes it easier to navigate the file and identify dependencies.
# - Ensure that unused imports are removed for better readability and maintainability.

# import logger
logger =  logging.getLogger(__name__)
logger =  logging.getLogger('django')
logger_account_activity_log = logging.getLogger('account_activity_log')


# Registration
class Registration(generics.CreateAPIView):
   
    serializer_class = RegisterSerializer
    name="registration"
    
    def create(self, request, *args, **kwargs):
        print(request.data)
        serializer = RegisterSerializer(data=request.data)
    
        if serializer.is_valid():
            email = serializer.validated_data['email']
            otp = serializer.validated_data['otp']
            uuid = serializer.validated_data['uuid']
            
            # create key using opt and uuid
            key = "{}_{}".format(otp, uuid)  
                 
            # if redis_client.ttl(key) < 0:
            #     return error_response(status_code= status.HTTP_404_NOT_FOUND, message="OTP invalid or expired.", error_details=otp)

            # if not redis_client.hget(key, "email").decode("utf-8") == email:
            #     return error_response(status_code= status.HTTP_404_NOT_FOUND, message="The OTP for email change does not match. Please verify and try again.", error_details=email)

            # Check if a user with the provided email already exists
            if User.objects.filter(email=email).exists():
                return error_response(status_code= status.HTTP_409_CONFLICT, message="Email already exists.", error_details=email)

            # remove otp and uuid from serilizer
            otp = serializer.validated_data.pop('otp')
            uuid = serializer.validated_data.pop('uuid')
                
            # Create the user if the email does not exist
            user = serializer.save()
            user.email_verify=True
            user.set_password(request.data.get('password'))
            user.save()   
            
            # return create after create user
            user_serializer = RegisterSerializer(user)
            user_data = user_serializer.data
            user_data.pop('password', None)
            
            redis_client.delete(key)
            return ok_response(data=user_data, message='user added successfully.')
        else:
            return error_response(status_code= status.HTTP_400_BAD_REQUEST, message="Validation error. Please check the provided data.", error_details=serializer.errors)


# custom token login
class Login(generics.CreateAPIView):
    
    serializer_class = UserLoginSerializer
    
    name="token-obtain-pair"
    
    def post(self, request, *args, **kwargs):
        
        serializer = UserLoginSerializer(data=request.data)
        
        if serializer.is_valid():
            try:
                email = request.data.get('email')
                password = request.data.get('password')
            except KeyError as e:
                # Handle the KeyError gracefully
                return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
            if email and password:
                user = authenticate(email=email, password=password)

                if user is not None:
                    if user.is_active:
                        serializer = self.get_serializer(data=request.data)

                        try:
                            serializer.is_valid(raise_exception=True)
                        except AuthenticationFailed as e:
                            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Faild.", error_details=str(e))
                            
                        refresh = RefreshToken.for_user(user)
                            
                        data = {
                            'access': str(refresh.access_token),
                            'refresh': str(refresh),
                            'email': user.email,
                            'roles': [{"id": role.id, "role":role.name} for role in user.roles.all()],
                        }
                        return ok_response(data=data, message='access token get succeefully.')
                    else:
                        return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="No active account found with the given credentials.", error_details=email)
                else:
                    return error_response(status_code=status.HTTP_401_UNAUTHORIZED, message="Incorrect email or password.", error_details=email)
            else:
                return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Email and password must be provided.", error_details=email)
        else:
            return error_response(status_code= status.HTTP_400_BAD_REQUEST, message="Validation error. Please check the provided data.", error_details=serializer.errors)

# update profile serializer

class UpdateProfile(generics.RetrieveUpdateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated] 
    
    serializer_class = UserProfileSerializer    
    
    def get_queryset(self):
        User.objects.filter(is_active=True).all()
        
    def get_object(self):
        return self.request.user
       
    def put(self, request, *args, **kwargs):
        instance = self.get_object()  # Get the current user object

        serializer = self.get_serializer(instance, data=request.data)
        serializer.is_valid(raise_exception=True)
        
        email = request.data.get("email")
        
        if not instance.email==email:
            if User.objects.filter(email=email).exists():
                return error_response(status_code=status.HTTP_409_CONFLICT, message="email alreday exist.", error_details=email)
            
        serializer.save()
        return ok_response(data=serializer.data, message='Successfully update Profile.')
       
    def perform_update(self, serializer):
        serializer.save(updated_by_id=self.request.user.id)
       
    name = "update-profile"

# user profile
class Profile(generics.RetrieveAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    
    serializer_class = UserProfileSerializer
    
    name="profile"
    
    def get(self, request):
        try:
            user = User.objects.get(id=request.user.id)

            if user:
                # if user.profile_image:
                #     profile_image_url = request.build_absolute_uri(user.profile_image.url)
                # else:
                #     profile_image_url = None
                
                data = {
                        'id':user.id,
                        'first_name': user.first_name,
                        'last_name': user.last_name,  
                        'email': user.email,      
                        'mobile_no': user.mobile_no,                
                        # 'profile_image': profile_image_url,                                       
                        'email_verify': user.email_verify,                                               
                    }
                
                return ok_response(data=data, message='User profile fetched successfully.')
            else:
                return error_response(status_code= status.HTTP_404_NOT_FOUND,  message="Profile not found.", error_details=user)
            
        except Exception as e:
            # log_error_once(logger_account_activity_log, e)  
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="An error occurred. Please try again.", error_details=str(e))

  

""" Custom Refresh token View """

class CustomTokenRefreshView(generics.CreateAPIView):
    
    serializer_class = CustomTokenRefreshSerializer
    name = "token-refresh"
    
    def post(self, request, *args, **kwargs):
        # Assuming request.data contains the refresh token
        serializer = CustomTokenRefreshSerializer(data=request.data)
        
        if serializer.is_valid():
            refresh = serializer.validated_data.get('refresh')
            try:
                if refresh:
                    refresh_token = RefreshToken(refresh)
                    
                    # Create a new access token
                    access_token = str(refresh_token.access_token)
                    data = {"access_token":access_token}
                    return ok_response(data=data, message='New access token retrieved successfully.')
                else:
                    return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Invalid refresh token", error_details="No refresh token provided")
            except Exception as e:
                return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Invalid refresh token", error_details=str(e))
        else:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Token is invalid or expired", error_details=serializer.errors)



""" token verify view """

class CustomTokenVerifyView(TokenVerifyView):
    
    name="token-verify"
    
    def post(self, request, *args, **kwargs):
        # Custom code before token verification
        
        response = super().post(request, *args, **kwargs)
        token = request.data.get('token', '')
     
        if response.status_code == 200:
           
            data = {"token":token}
            return ok_response(data=data, message='Token verification successful.')
        else:
            return error_response(status_code= status.HTTP_401_UNAUTHORIZED, message="Token verification failed", error_details=token)
    
        
""" end token verify view """
    
# reset password view
class ResetPasswordView(generics.CreateAPIView):   
    
    serializer_class = ResetPasswordSerializer
   
    name="reset-password"
   
    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        if serializer.is_valid():
            # check email exist
            email = serializer.data.get('email')
            if User.objects.filter(email=email).exists(): 
                
                smtp = SMTPEmailConfigrations.objects.filter(is_active=True).first()
                if not smtp:
                    return error_response(status_code= status.HTTP_400_BAD_REQUEST, message="SMTP server credentials not provided.", error_details=smtp)
                
                # generate and check otp is valid
                otp = GenerateUUIDOTP.generate_otp(self)
                if not otp:
                    return error_response(status_code= status.HTTP_400_BAD_REQUEST, message="OTP not generate.", error_details=otp)
                
                # generate and check uuid is valid
                uuid = GenerateUUIDOTP.generate_uuid(self)
                if not uuid:
                    return error_response(status_code= status.HTTP_400_BAD_REQUEST, message="UUID not generate.", error_details=uuid)
                
                # first format data denoted by key and second dict data denoted by data
                key = "{}_{}".format(otp, uuid)
                # result = redis_client.hmset(key, {'otp':otp, 'uuid': str(uuid), 'email': email})
                
                # if not result:
                #     return error_response(status_code= status.HTTP_400_BAD_REQUEST, message="result not stored in redis.", error_details=result)
                
                # set result succefully in redis after send otp using celery to email     
                # task_result = SendOtp.send_otp.delay(otp, email, smtp.smtp_server, smtp.smtp_port, smtp.smtp_username, smtp.sender_email,  smtp.smtp_password)
                # actual_result = task_result.get()
                # redis_client.expire(key, 300)
                
                # if actual_result["result"]=="success":     
                if True:     
                    data = {'otp':otp, 'uuid':uuid, 'email':email}   
                    logs = ResetPasswordOTPLogs(otp=otp, uuid=uuid, email=email)
                    logs.save()
                    # return ok_response(data=data, message=actual_result["message"])
                    return ok_response(data=data, message="Success")
                
                # elif actual_result["result"]=="error":
                #     return error_response(status_code= status.HTTP_400_BAD_REQUEST, message=actual_result["message"], error_details=str(task_result))
                # else:
                #     return error_response(status_code= status.HTTP_400_BAD_REQUEST, message="Task did not complete or encountered an error.", error_details=str(task_result))
            else:
                return error_response(status_code= status.HTTP_404_NOT_FOUND, message="email does not exist", error_details=email)
        else:
            return error_response(status_code= status.HTTP_409_CONFLICT,  message="Validation error. Please check the provided data.", error_details=serializer.errors)

# chnage password view
class ForgotPasswordView(generics.UpdateAPIView):
    
    """
    An endpoint for changing password.
    """
    serializer_class = ForgotPasswordSerializer
    
    name="forgot-user-password"
    
    def update(self, request, *args, **kwargs):
        serializer = ForgotPasswordSerializer(data=request.data)
        
        if serializer.is_valid():
            new_password = serializer.data.get('new_password')
            otp = serializer.data.get('otp')
            uuid = serializer.data.get('uuid')
            email = request.data.get('email')
            # print()
            # print()
            # create key using opt and uuid
            key = "{}_{}".format(otp, uuid)            
            if redis_client.ttl(key) < 0:
                return error_response(status_code= status.HTTP_404_NOT_FOUND, message="OTP invalid or expired.", error_details=otp)

            # get email from redis
            user = User.objects.filter(email=redis_client.hget(key, "email").decode("utf-8")).first()
            if user:
                if not user.check_password(new_password):
                    user.set_password(serializer.data.get('new_password'))
                    user.save()  
                    if user:
                        redis_client.delete(key)
                        return ok_response(data=new_password, message='Password updated successfully.')
                    else:
                        return error_response(status_code= status.HTTP_400_BAD_REQUEST, message="password does not forgot.", error_details=otp)
                else:
                    return error_response(status_code= status.HTTP_400_BAD_REQUEST, message="New password same as old password choose diffrent password.", error_details=otp)
            else:
                return error_response(status_code= status.HTTP_404_NOT_FOUND, message="email does not exist.", error_details=otp)
        else:    
           return error_response(status_code= status.HTTP_409_CONFLICT,  message="Validation error. Please check the provided data.", error_details=serializer.errors)


# change pasword view
class ChangePasswordView(generics.UpdateAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    
    serializer_class = ChangePasswordSerializer
    
    name="change-password"
    
    def get_object(self):
        obj = self.request.user
        return obj
        
    def update(self, request, *args, **kwargs):
        self.object = self.get_object()
        serializer = ChangePasswordSerializer(data=request.data)
        
        if serializer.is_valid():
            new_password = serializer.data.get('new_password')

            if not self.object.check_password(new_password):
                self.object.set_password(serializer.data.get("new_password"))
                self.object.save()
                data = {"data":self.object.email}
                return ok_response(data=data, message='Password changed successfully.')
            else:
                return error_response(status_code= status.HTTP_409_CONFLICT, message="New password same as old password choose diffrent password.", error_details=new_password)
        else:    
           return error_response(status_code= status.HTTP_400_BAD_REQUEST,  message="Validation error. Please check the provided data.", error_details=serializer.errors)

class ChangeUserPasswordView(generics.UpdateAPIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    
    serializer_class = ChangePasswordSerializer

    def update(self, request, *args, **kwargs):
        obj_id = self.kwargs.get('id')
        
        user = User.objects.filter(id=obj_id).first()
        if not user:
            return error_response(status_code= status.HTTP_404_NOT_FOUND,  message="User not found.", error_details=obj_id)

        self.object = user
        serializer = ChangePasswordSerializer(data=request.data)
        
        if serializer.is_valid():
            new_password = serializer.data.get('new_password')

            if not self.object.check_password(new_password):
                self.object.set_password(serializer.data.get("new_password"))
                self.object.save()
                data = {"data":self.object.email}
                return ok_response(data=data, message='Password changed successfully.')
            else:
                return error_response(status_code= status.HTTP_409_CONFLICT, message="New password same as old password choose diffrent password.", error_details=new_password)
        else:    
           return error_response(status_code= status.HTTP_400_BAD_REQUEST,  message="Validation error. Please check the provided data.", error_details=serializer.errors)

# custom blacklist token
class CustomTokenBlacklistView(TokenBlacklistView):
    
    name="token-blacklist"
    
    def post(self, request, *args, **kwargs):
        # Custom code before token blacklisting
        response = super().post(request, *args, **kwargs)
        token = request.data.get('refresh', '')
        # Custom code after token blacklisting
        if response.status_code == 200:
            return ok_response(data=token, message='Token blacklisted successfully.')
        else:
            return error_response(status_code= status.HTTP_400_BAD_REQUEST, message="Token blacklisted failed", error_details=token)

    
# generate OTP for verfy email
class GenerateOTPAPIView(generics.CreateAPIView):
    
    serializer_class = GenerateOTPSerializer
    name="generate-otp"
    
    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        if serializer.is_valid():
            # check email exist
            email = serializer.data.get('email')
            
            if not email:
                return error_response(status_code= status.HTTP_400_BAD_REQUEST, message="Email not provided.", error_details=smtp)
            
            smtp = SMTPEmailConfigrations.objects.filter(is_active=True).first()
            if not smtp:
                return error_response(status_code= status.HTTP_400_BAD_REQUEST, message="SMTP server credentials not provided.", error_details=smtp)
            
            # create unique otp and uuid
            otp = GenerateUUIDOTP.generate_otp(self)
            
            # check otp is valid
            if not otp:
                return error_response(status_code= status.HTTP_400_BAD_REQUEST, message="OTP not generate.", error_details=otp)
            
            # check uuid is valid
            uuid = GenerateUUIDOTP.generate_uuid(self)
            if not uuid:
                return error_response(status_code= status.HTTP_400_BAD_REQUEST, message="UUID not generate.", error_details=uuid)
            
            # # first format data denoted by key and second dict data denoted by data
            # result = redis_client.hmset("{}_{}".format(otp, uuid), {'otp':otp, 'uuid': str(uuid), 'email': email})
           
            # if not result:
            #     return error_response(status_code= status.HTTP_400_BAD_REQUEST, message="result not stored in redis.", error_details=result)
            
            # # set result succefully in redis after send otp using celery to email
            # task_result = SendOtp.send_email_verify_otp.delay(otp, email, smtp.smtp_server, smtp.smtp_port, smtp.smtp_username, smtp.sender_email, smtp.smtp_password)
            # actual_result = task_result.get()
            # redis_client.expire("{}_{}".format(otp, uuid), 900)
                        
            # if actual_result["result"]=="success":     
            if True:     
                data = {'uuid':uuid, 'email':email,'otp':otp}   
                logs = OTPlogs(otp=otp, uuid=uuid, email=email)
                logs.save()
                return ok_response(data=data, message="Mail Send Successfully")
                # return ok_response(data=data, message=actual_result["message"])
            
            # elif actual_result["result"]=="error":
            #     return error_response(status_code= status.HTTP_400_BAD_REQUEST, message=actual_result["message"], error_details=str(task_result))
            # else:
            #     return error_response(status_code= status.HTTP_400_BAD_REQUEST, message="Task did not complete or encountered an error.", error_details=str(task_result))
        else:
            return error_response(status_code= status.HTTP_409_CONFLICT,  message="Validation error. Please check the provided data.", error_details=serializer.errors)


# create new user
class CreateUser(generics.CreateAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated, IsAdmin, DjangoModelPermissions)
    
    serializer_class = UserManagementSerializer
    name="create-user"
    
    def get_queryset(self):
        return User.objects.filter(is_active=True)
         
    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
         # Fetch the user instance created
        # user_instance = self.get_object()  # Retrieve the newly created user
        
        # Fetch Role instances from the Role model
        
        # Assign roles to the user
        # response.roles.set(roles)  # Using `set()` to assign roles

        return ok_response(data=response.data, message="User create Successfully.")
    
    def perform_create(self, serializer):
        created_user = serializer.save()
        roles_ids = self.request.data.get('roles', [])  # Get roles from request
        roles = Role.objects.filter(id__in=roles_ids)
        for role in roles:
            created_user.roles.add(role)

       
   
# get all users
class GetAllUsers(generics.ListAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated, IsAdmin, CustomObjectPermissions)
   
    serializer_class = UserManagementSerializer
    
    filter_backends = [filters.ObjectPermissionsFilter, DjangoFilterBackend, SearchFilter]
    
    filterset_fields = ['first_name', 'last_name', 'email', 'mobile_no'] # Backend filter
    search_fields = ['first_name', 'last_name', 'email', 'mobile_no'] # search filter

    def get_queryset(self):
        queryset = User.objects.filter(is_active=True)       
        first_name = self.request.query_params.get('first_name', None)
        last_name = self.request.query_params.get('last_name', None)
        email = self.request.query_params.get('email', None)
        mobile_no = self.request.query_params.get('mobile_no', None)
        
        if any([first_name, last_name, email, mobile_no]):
            filter_kwargs = {}
            
            if first_name is not None:
                filter_kwargs['first_name__icontains'] = first_name
                
            if last_name is not None:
                filter_kwargs['last_name__icontains'] = last_name  
                
            if email is not None:
                filter_kwargs['email__icontains'] = email
                
            if mobile_no is not None:
                filter_kwargs['mobile_no__icontains'] = mobile_no  
            
            return queryset.filter(**filter_kwargs)
        
        return queryset
    
    name = "get-all-users"

    

# get single user
class GetUser(generics.RetrieveAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated, IsAdmin, DjangoModelPermissions, DjangoObjectPermissions,)
    
    
    serializer_class = UserManagementSerializer
    
    def get_queryset(self):
        return User.objects.filter(is_active=True)
    
    def get(self, request, *args, **kwargs):
        
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return ok_response(data=serializer.data, message="User get successfully.")    
    

# class update user
class UpdateUser(generics.RetrieveUpdateAPIView):
      
    authentication_classes = [JWTAuthentication]
    # permission_classes = (IsAuthenticated, IsAdmin, DjangoModelPermissions, DjangoObjectPermissions,)
        
    serializer_class = UserManagementSerializer
    
    def get_queryset(self):
        return User.objects.filter(is_active=True).all()
    
    def put(self, request, *args, **kwargs):
        response = super().update(request, *args, **kwargs)
        return ok_response(data=response.data, message="Successfully update user.")
    def perform_update(self, serializer):
        updated_user = serializer.save()
        roles_ids = self.request.data.get('roles', [])  # Get roles from request
        roles = Role.objects.filter(id__in=roles_ids)
        updated_user.roles.clear()  # Remove all existing roles

        for role in roles:
            updated_user.roles.add(role)
       
# delete user
class DeleteUser(generics.RetrieveDestroyAPIView):
    
    authentication_classes = [JWTAuthentication]
    # permission_classes = (IsAuthenticated, IsAdmin, DjangoModelPermissions, DjangoObjectPermissions,)
    
    
    serializer_class = UserManagementSerializer
    
    def get_queryset(self):
        return User.objects.filter(is_active=True)
       
    def delete(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.is_active=False
        instance.save()
        serializer = self.get_serializer(instance)
        
        return ok_response(data=serializer.data, message="Successfully delete user.")    
   

# API to get count of active User account, DeMat Account, Broker, etc.
class DashboardCount(generics.RetrieveAPIView):
    def get(self, request, *args, **kwargs):
        try:
            data = {
                "user_active_count": User.objects.filter(is_active=True).count(),
                "user_inactive_count": User.objects.filter(is_active=False).count(),
                "brokers_active_count": Brokers.objects.filter(is_active=True).count(),
                "brokers_inactive_count": Brokers.objects.filter(is_active=False).count(),
                "user_demat_account_active_count": UserDematAccount.objects.filter(is_active=True).count(),
                "user_demat_account_inactive_count": UserDematAccount.objects.filter(is_active=False).count(),
            }
            return ok_response(data=data, message="Successfully get count.")
        except Exception as e:
            return error_response(status_code=500, message="An error occurred.", error_details=str(e))
