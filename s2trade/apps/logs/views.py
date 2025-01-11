from rest_framework import status
from rest_framework import generics
from rest_framework.reverse import reverse
from rest_framework.response import Response

# import authentication classes
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.permissions import IsAuthenticated

# import serializer
from .serializers import OTPlogsSerializer, ResetPasswordOTPLogsSerializer, UserPermissionsLogsSerializer, GroupPermissionsLogsSerializer

# import model 
from .models import OTPlogs, ResetPasswordOTPLogs, UserPermissionsLogs, GroupPermissionsLogs

# import utils
from s2trade.apps.utils import ok_response, error_response

# organization root api view 
class ApiLogsRoot(generics.GenericAPIView):
    
    name = 'logs-api-root'
    
    def get(self, request, *args, **kwargs):
        
        return Response(
            {
                # comapany urls                
                'view-otp-logs': reverse(ViewOtpLogs.name, request=request),             
                'view-reset-password-logs': reverse(ViewResetPasswordOtpLogs.name, request=request),  
                
                # view permissions logs           
                'view-permissions-logs': reverse(ViewPermissionsLogs.name, request=request),   
                
                # view group logs          
                'view-groups-logs': reverse(ViewGroupsLogs.name, request=request),             
            })


# view otp logs list
class ViewOtpLogs(generics.ListAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    serializer_class = OTPlogsSerializer

    def get_queryset(self):
        
        queryset =  OTPlogs.objects.filter(is_active=True).order_by('-id')
        
        otp = self.request.query_params.get('otp', None)
        email = self.request.query_params.get('email', None)
        uuid = self.request.query_params.get('uuid', None)
        start_date = self.request.query_params.get('start_date', None)
        end_date = self.request.query_params.get('end_date', None)
        
        if any([otp, email, uuid]):
            
            filter_kwargs = {}
            
            if otp is not None:
                filter_kwargs['otp__icontains'] = otp
                
            if email is not None:
                filter_kwargs['email__icontains'] = email 
            
            if uuid is not None:
                filter_kwargs['uuid__icontains'] = uuid
            
            if start_date is not None and end_date is not None:
                filter_kwargs['created_on__range'] = (start_date, end_date)    
            
            if filter_kwargs:
                return queryset.filter(**filter_kwargs)
        else:
            return queryset

    name="view-otp-logs"
    
# get otp logs
class GetOtpLogs(generics.RetrieveAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    serializer_class = OTPlogsSerializer    
    
    def get_queryset(self):
        return OTPlogs.objects.filter(is_active=True)
    
    def get(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        response_data = serializer.data
        return ok_response(data=response_data, message="Successfully get otp log.")    
    
    
# view reset otp password logs list
class ViewResetPasswordOtpLogs(generics.ListAPIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    serializer_class = ResetPasswordOTPLogsSerializer

    def get_queryset(self):
        
        queryset =  ResetPasswordOTPLogs.objects.filter(is_active=True).order_by('-id')
        
        otp = self.request.query_params.get('email', None)
        email = self.request.query_params.get('email', None)
        uuid = self.request.query_params.get('uuid', None)
        start_date = self.request.query_params.get('start_date', None)
        end_date = self.request.query_params.get('end_date', None)
        
        if any([otp, email, uuid]):
            
            filter_kwargs = {}
            
            if otp is not None:
                filter_kwargs['otp__icontains'] = otp
                
            if email is not None:
                filter_kwargs['email__icontains'] = email 
            
            if uuid is not None:
                filter_kwargs['uuid__icontains'] = uuid
            
            if start_date is not None and end_date is not None:
                filter_kwargs['created_on__range'] = (start_date, end_date)    
            
            if filter_kwargs:
                return queryset.filter(**filter_kwargs)
        else:
            return queryset

    name="view-reset-password-logs"
    
    
# get otp logs
class GetResetPasswordOTPLog(generics.RetrieveAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    serializer_class = ResetPasswordOTPLogsSerializer    
    
    def get_queryset(self):
        return ResetPasswordOTPLogs.objects.filter(is_active=True)
    
    def get(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        response_data = serializer.data
        return ok_response(data=response_data, message="Successfully get reset password log.")     
    

# view permissions logs
class ViewPermissionsLogs(generics.ListAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)    
    
    serializer_class = UserPermissionsLogsSerializer
    
    def get_queryset(self):
        
        queryset =  UserPermissionsLogs.objects.filter(is_active=True).order_by('-id')
        
        action = self.request.query_params.get('action', None)
        permission_level = self.request.query_params.get('permission_level', None)
       
        if any([action, permission_level]):
            
            filter_kwargs = {}
            
            if action is not None:
                filter_kwargs['action__icontains'] = action
                
            if permission_level is not None:
                filter_kwargs['permission_level__icontains'] = permission_level 
            
            if filter_kwargs:
                return queryset.filter(**filter_kwargs)
        else:
            return queryset

    name="view-permissions-logs"
    

class GetUserPermissionLog(generics.RetrieveAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    serializer_class = UserPermissionsLogsSerializer    
    
    def get_queryset(self):
        return UserPermissionsLogs.objects.filter(is_active=True)
    
    def get(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        response_data = serializer.data
        return ok_response(data=response_data, message="Successfully get user permission log.")     
        
        
# view groups logs
class ViewGroupsLogs(generics.ListAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)    
    
    serializer_class = GroupPermissionsLogsSerializer
    
    def get_queryset(self):
        
        queryset =  GroupPermissionsLogs.objects.filter(is_active=True).order_by('-id')
        
        action = self.request.query_params.get('action', None)
        permission_level = self.request.query_params.get('permission_level', None)
       
        if any([action, permission_level]):
            
            filter_kwargs = {}
            
            if action is not None:
                filter_kwargs['action__icontains'] = action
                
            if permission_level is not None:
                filter_kwargs['permission_level__icontains'] = permission_level 
            
            if filter_kwargs:
                return queryset.filter(**filter_kwargs)
        else:
            return queryset

    name="view-groups-logs"        
    
# get group permissions    
class GetGroupPermissionLog(generics.RetrieveAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    serializer_class = GroupPermissionsLogsSerializer    
    
    def get_queryset(self):
        return GroupPermissionsLogs.objects.filter(is_active=True)
    
    def get(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        response_data = serializer.data
        return ok_response(data=response_data, message="Successfully get group permission log.")     
        
            