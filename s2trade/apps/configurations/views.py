from rest_framework import generics
from rest_framework.reverse import reverse
from rest_framework.response import Response

# import filter
from rest_framework_guardian import filters
from rest_framework.filters import SearchFilter
from django_filters.rest_framework import DjangoFilterBackend

# import auth
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.permissions import IsAuthenticated

# import model
from .models import SMTPEmailConfigrations

# import serializers
from .serializers import SMTPEmailConfigrationsSerializer

# import custom permissions
from s2trade.apps.permission_management.permissions import CustomObjectPermissions, IsAdmin, IsManager, IsEmployee
from rest_framework.permissions import DjangoModelPermissions, DjangoObjectPermissions

# import utils
from s2trade.apps.utils import ok_response

class ApiConfigurationRoot(generics.GenericAPIView):
    name = 'configuration-api-root'
    
    def get(self, request, *args, **kwargs):
        
        return Response(
            {
                # email configuration root
                'view-smtp-configurations': reverse(ViewSMTPConfigurations.name, request=request),   
                'create-smtp-configuration': reverse(CreateSMTPConfiguration.name, request=request),   
            })

# create smtp configurations
class ViewSMTPConfigurations(generics.ListAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated, IsAdmin, CustomObjectPermissions,)
    
    serializer_class = SMTPEmailConfigrationsSerializer
    
    filter_backends = [filters.ObjectPermissionsFilter,  DjangoFilterBackend, SearchFilter]
    filterset_fields = ['smtp_server', 'sender_email'] # Backend filter
    search_fields = ['smtp_server', 'sender_email'] # search filter
    
    def get_queryset(self):
        queryset = SMTPEmailConfigrations.objects.filter(is_active=True)
        
        smtp_server = self.request.query_params.get('smtp_server', None)
        sender_email = self.request.query_params.get('sender_email', None)
        
        if any([smtp_server, sender_email]):
            filter_kwargs = {}
            
            if smtp_server is not None:
                filter_kwargs['smtp_server__icontains'] = smtp_server
                
            if sender_email is not None:
                filter_kwargs['sender_email__icontains'] = sender_email  
                
            return queryset.filter(**filter_kwargs)
        
        return queryset
    
    name = "view-smtp-configurations"
    
# create email configration    
class CreateSMTPConfiguration(generics.CreateAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated, IsAdmin, DjangoModelPermissions)
    
    serializer_class = SMTPEmailConfigrationsSerializer
    
    name="create-smtp-configuration"
    
    def get_queryset(self):
        return SMTPEmailConfigrations.objects.filter(is_active=True)
    
    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        return ok_response(data=response.data, message="Successfully create SMTP email configuration.")
    
    def perform_create(self, serializer):
        serializer.save(created_by_id=self.request.user.id, updated_by_id=self.request.user.id)    
        
# get SMTP conf
class GetSMTPConfiguration(generics.RetrieveAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated, IsAdmin, CustomObjectPermissions)
    
    serializer_class = SMTPEmailConfigrationsSerializer    
    
    def get_queryset(self):
        return SMTPEmailConfigrations.objects.filter(is_active=True)
    
    def get(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        response_data = serializer.data
        return ok_response(data=response_data, message="Successfully get SMTP configuration.")
                  
                  
# update SMTP configration
class UpdateSMTPConfiguration(generics.RetrieveUpdateAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated, IsAdmin, DjangoModelPermissions, DjangoObjectPermissions,)
    
    serializer_class = SMTPEmailConfigrationsSerializer
    
    def get_queryset(self):
        return SMTPEmailConfigrations.objects.filter(is_active=True)
       
    def put(self, request, *args, **kwargs):
        response = super().update(request, *args, **kwargs)
        return ok_response(data=response.data, message="Successfully update SMTP configuration.")
       
    # save current login user id root
    def perform_update(self, serializer):
        serializer.save(updated_by_id=self.request.user.id)                   
        
        
# delete SMTP configration
class DeleteSMTPConfiguration(generics.RetrieveDestroyAPIView):
    
    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated, IsAdmin, DjangoModelPermissions, DjangoObjectPermissions,)
    
    serializer_class = SMTPEmailConfigrationsSerializer
    
    def get_queryset(self):
        return SMTPEmailConfigrations.objects.filter(is_active=True)
       
    def delete(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.is_active=False
        instance.save()
        serializer = self.get_serializer(instance)
        
        return ok_response(data=serializer.data, message="Successfully delete SMTP configuration.")    
            