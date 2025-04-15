# Standard Library Imports
import json
import time
from urllib.parse import urlparse, parse_qs
from datetime import timedelta
from datetime import datetime

from django.utils import timezone

# Third-party Imports
import pyotp
import requests
import webbrowser
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.views import APIView

# Custom Application Imports
# Models
from .models import Brokers, UserDematAccount, IndicesMaster, Follow,UserDematAccountLog
from s2trade.apps.strategy.models import Strategy

# Serializers
from .serializers import BrokersSerializer, UserDematAccountSerializer, IndicesMasterSerializer, FollowSerializer, UserDematAccountLogSerializer

# Utils
from s2trade.apps.utils import ok_response, error_response

# Authentication
from s2trade.settings import redis_client
from SmartApi import SmartConnect
from fyers_apiv3 import fyersModel
from dhanhq import dhanhq

from s2trade.apps.strategy.tasks import log_demat_account_creation
from s2trade.apps.broker.models import Brokers

BASE_URL = "https://api-t2.fyers.in/vagator/v2"
BASE_URL_2 = "https://api.fyers.in/api/v2"
URL_SEND_LOGIN_OTP = BASE_URL + "/send_login_otp"
URL_VERIFY_TOTP = BASE_URL + "/verify_otp"
URL_VERIFY_PIN = BASE_URL + "/verify_pin"
URL_TOKEN = BASE_URL_2 + "/token"
SUCCESS = 1
ERROR = -1

# FyersLoginAPIView
class FyersLoginAPIView(APIView):
    
    def send_login_otp(self, fy_id, app_id):
        try:
            result_string = requests.post(url=URL_SEND_LOGIN_OTP, json={"fy_id": fy_id, "app_id": app_id})
            if result_string.status_code != 200:
                return [ERROR, result_string.text]
            result = json.loads(result_string.text)
            request_key = result["request_key"]
            return [SUCCESS, request_key]
        except Exception as e:
            return [ERROR, str(e)]

    def verify_totp(self, request_key, totp):
        try:
            result_string = requests.post(url=URL_VERIFY_TOTP, json={"request_key": request_key, "otp": totp})
            if result_string.status_code != 200:
                return [ERROR, result_string.text]
            result = json.loads(result_string.text)
            request_key = result["request_key"]
            return [SUCCESS, request_key]
        except Exception as e:
            return [ERROR, str(e)]

    def post(self, request):
        client_id = request.data.get("client_id")
        
        if not client_id:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message=f"client_id is required", error_details="client_id is required")

        try:
            # bk = UserDematAccount.objects.filter(is_active=True).first()
            bk = UserDematAccount.objects.get(client_id=client_id)

            APP_ID = client_id
            APP_TYPE = bk.broker_credentials.get("app_type")
            client_id = f'{APP_ID}-{APP_TYPE}'
            FY_ID = bk.broker_credentials.get("fy_id")
            APP_ID_TYPE = bk.broker_credentials.get("app_id_type")
            TOTP_KEY = bk.broker_credentials.get("totp_key")
            PIN = bk.broker_credentials.get("pin")
            SECRET_KEY = bk.broker_credentials.get("secret_id")
            REDIRECT_URI = bk.broker_credentials.get("redirect_uri")

            session = fyersModel.SessionModel(client_id=client_id, secret_key=SECRET_KEY, redirect_uri=REDIRECT_URI,
                                            response_type='code', grant_type='authorization_code')
            
            url_to_activate = session.generate_authcode()
            if not bk.is_url_activated:
                webbrowser.open(url_to_activate)
                bk.is_url_activated = True
                bk.save()
                time.sleep(10)

            print(f'URL to activate APP: {url_to_activate}')
            
            # Step 1: Retrieve request_key from send_login_otp API
            send_otp_result = self.send_login_otp(fy_id=FY_ID, app_id=APP_ID_TYPE)
            if send_otp_result[0] != SUCCESS:
                return error_response(status_code=status.HTTP_400_BAD_REQUEST, message=f"send_login_otp failure", error_details=send_otp_result[1])

            # Step 2: Verify TOTP and get request_key from verify_otp API
            for _ in range(1, 3):
                request_key = send_otp_result[1]
                verify_totp_result = self.verify_totp(request_key=request_key, totp=pyotp.TOTP(TOTP_KEY).now())
                if verify_totp_result[0] != SUCCESS:
                    time.sleep(1)
                else:
                    break

            request_key_2 = verify_totp_result[1]

            # Step 3: Verify PIN and get the access token
            ses = requests.Session()
            payload_pin = {"request_key": request_key_2, "identity_type": "pin", "identifier": PIN, "recaptcha_token": ""}
            res_pin = ses.post(URL_VERIFY_PIN, json=payload_pin).json()

            if 'data' not in res_pin:
                return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="PIN verification failed", error_details=res_pin)

            ses.headers.update({
                'authorization': f"Bearer {res_pin['data']['access_token']}"
            })
            
        
            authParam = {
                "fyers_id":FY_ID,
                "app_id":APP_ID,
                "redirect_uri":REDIRECT_URI,
                "appType":APP_TYPE,
                "code_challenge":"",
                "state":"None",
                "scope":"",
                "nonce":"",
                "response_type":"code",
                "create_cookie":True
            }

            authres = ses.post('https://api.fyers.in/api/v2/token', json=authParam).json()
        
            if 'Url' not in authres:
                return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Authorization failed", error_details=authParam)
            
            url = authres['Url']
            parsed = urlparse(url)
            auth_code = parse_qs(parsed.query)['auth_code'][0]
            session.set_token(auth_code)

            print("*"*100)
            print(auth_code)
            print("*"*100)
            
            # Generate token and store the access token
            response = session.generate_token()
            access_token = response.get("access_token", None)
            refresh_token = response.get("refresh_token", None)

            if access_token:
                bk.access_token = access_token
                bk.refresh_token = refresh_token
                bk.is_logged_in = True
                bk.save()  

                serializer = UserDematAccountSerializer(bk)
                return ok_response(data=serializer.data, message='Access token stored successfully.')

            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Failed to retrieve access token", error_details=access_token)
        except UserDematAccount.DoesNotExist:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="UserDematAccount with the given client_id does not exist", error_details=client_id)

# logout-fyer
class LogoutBroker(APIView):
    serializer_class = UserDematAccountSerializer
    lookup_field = "client_id"

    def get_queryset(self):
        return UserDematAccount.objects.filter(is_active=True)

    def put(self, request, *args, **kwargs):
        client_ids = request.data.get("client_id", [])  # Expecting an array from the request body
        
        if not isinstance(client_ids, list) or not client_ids:
            return error_response(status_code=400, message="Invalid input.", error_details="client_id should be a non-empty list.")
        
        # Filter brokers with given client_ids
        instances = UserDematAccount.objects.filter(client_id__in=client_ids, is_active=True)
        
        if not instances.exists():
            return error_response(status_code=404, message="No brokers found.", error_details="None of the provided client_ids are active.")
        
        # Update all instances
        instances.update(is_logged_in=False, access_token=None)

        # Serialize the updated instances
        serializer = UserDematAccountSerializer(instances, many=True)
        
        return ok_response(data=serializer.data, message="Successfully logged out brokers.")

# ToggleTradingStatus
class ToggleTradingStatus(APIView):
    lookup_field = "client_id"

    # authentication_classes = [JWTAuthentication]
    # permission_classes = (IsAuthenticated,)
    
    def get_queryset(self):
        # Assuming `Brokers` model has a `client_id` field
        return UserDematAccount.objects.filter(is_active=True)

    def put(self, request, *args, **kwargs):
        client_id = self.kwargs.get("client_id")  # Get client_id from the URL
        
        # Fetch the broker instance by client_id
        try:
            instance = UserDematAccount.objects.get(client_id=client_id, is_active=True)
        except UserDematAccount.DoesNotExist:
            return error_response(status_code=404, message="Broker not found.", error_details="Broker with the given client_id not found or inactive.")
        
        # Toggle the trading_disabled field
        if instance.trading_disabled:
            instance.trading_disabled = False  # If it's True, set it to False
        else:
            instance.trading_disabled = True  # If it's False, set it to True
        
        instance.save()  # Save the changes
        
          # Manually create a response data dict
        response_data = {
            "client_id": instance.client_id,
            "is_active": instance.is_active,
            "trading_disabled": instance.trading_disabled,
            # Include any other fields you need to return
        }
        
        return ok_response(data=response_data, message="Successfully toggled trading status.")



# ViewBrokers
class ViewBrokers(generics.ListAPIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    

    serializer_class = BrokersSerializer
    
    def get_queryset(self):
        queryset = Brokers.objects.filter(is_active=True)
        
        broker_name = self.request.query_params.get('broker_name', None)
        
        if any([broker_name]):
            filter_kwargs = {}
            
            if broker_name is not None:
                filter_kwargs['broker_name__istartswith'] = broker_name
                
            return queryset.filter(**filter_kwargs)
        
        return queryset

    
# CreateBroker
class CreateBroker(generics.CreateAPIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    serializer_class = BrokersSerializer

    def get_queryset(self):
        return Brokers.objects.filter(is_active=True)
    
    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        return ok_response(data=response.data, message="Successfully create new broker.")
    
    def perform_create(self, serializer):
        serializer.save(created_by_id=self.request.user.id, updated_by_id=self.request.user.id)    
        
# GetBroker 
class GetBroker(generics.RetrieveAPIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    serializer_class = BrokersSerializer    
    
    def get_queryset(self):
        return Brokers.objects.filter(is_active=True)
    
    def get(self, request, *args, **kwargs):

        try:
            instance = self.get_object()
        except Exception as e:
           return error_response(status_code=404, message="Broker not found.", error_details=str(e))

        instance = self.get_object()
        serializer = self.get_serializer(instance)
        response_data = serializer.data
        return ok_response(data=response_data, message="Successfully get broker.")
                  
                  
# UpdateBroker
class UpdateBroker(generics.RetrieveUpdateAPIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    serializer_class = BrokersSerializer
    
    def get_queryset(self):
        return Brokers.objects.filter(is_active=True)
       
    def put(self, request, *args, **kwargs):

        try:
            instance = self.get_object()
        except Exception as e:
           return error_response(status_code=404, message="Broker not found.", error_details=str(e))

        response = super().update(request, *args, **kwargs)
        return ok_response(data=response.data, message="Successfully update broker.")
       
    # save current login user id root
    def perform_update(self, serializer):
        serializer.save(updated_by_id=self.request.user.id)                   


# DeleteBroker
class DeleteBroker(generics.RetrieveDestroyAPIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    serializer_class = BrokersSerializer
    
    def get_queryset(self):
        return Brokers.objects.filter(is_active=True)
   
    def delete(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
        except Exception as e:
           return error_response(status_code=404, message="Broker not found.", error_details=str(e))

        instance.is_active=False
        instance.save()
        serializer = self.get_serializer(instance)
        
        return ok_response(data=serializer.data, message="Successfully delete broker.")   



# ViewUserDematAccount
class ViewUserDematAccount(generics.ListAPIView):

    # authentication_classes = [JWTAuthentication]
    # permission_classes = (IsAuthenticated,)
    
    serializer_class = UserDematAccountSerializer
    
    def get_queryset(self):
        queryset = UserDematAccount.objects.filter(is_active=True)
        client_id = self.request.query_params.get('client_id', None)
        broker_name = self.request.query_params.get('broker_name', None)
        full_name = self.request.query_params.get('full_name', None)
        
        if any([client_id,broker_name,full_name]):
            filter_kwargs = {}
            
            if client_id is not None:
                filter_kwargs['client_id__istartswith'] = client_id
                
            if broker_name is not None:
                filter_kwargs['broker__broker_name__istartswith'] = broker_name

            if full_name is not None:
                filter_kwargs['full_name__istartswith'] = full_name
                    
            return queryset.filter(**filter_kwargs)
        
        return queryset

    
# CreateUserDematAccount
class CreateUserDematAccount(generics.CreateAPIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    serializer_class = UserDematAccountSerializer

    def get_queryset(self):
        return UserDematAccount.objects.filter(is_active=True)
    
    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
          # Call Celery Task for Logging
       
        return ok_response(data=response.data, message="Successfully create user demat account.")
    
    def perform_create(self, serializer):
        # Save the created_by and updated_by fields from the current logged-in user
        instance = serializer.save(created_by_id=self.request.user.id, updated_by_id=self.request.user.id)
        
        # Logic for setting token_expiry_date for DHAN broker
        if instance.broker.broker_name == Brokers.BrokerNames.DHAN and not instance.token_expiry_date:
            instance.token_expiry_date = timezone.now() + timedelta(days=25)
            instance.save() 
        log_demat_account_creation.delay(
            user_id=self.request.user.id,
            account_id=instance.id,
            status = "Created"
        )      
        
# GetUserDematAccount 
class GetUserDematAccount(generics.RetrieveAPIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    serializer_class = UserDematAccountSerializer    
    
    def get_queryset(self):
        return UserDematAccount.objects.filter(is_active=True)
    
    def get(self, request, *args, **kwargs):

        try:
            instance = self.get_object()
        except Exception as e:
           return error_response(status_code=404, message="Demat account not found.", error_details=str(e))

        instance = self.get_object()
        serializer = self.get_serializer(instance)
        response_data = serializer.data
        return ok_response(data=response_data, message="Successfully get demat account.")
                  
                  
# UpdateUserDematAccount
class UpdateUserDematAccount(generics.RetrieveUpdateAPIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    serializer_class = UserDematAccountSerializer
    
    def get_queryset(self):
        return UserDematAccount.objects.filter(is_active=True)
    
    def put(self, request, *args, **kwargs):

        try:
            instance = self.get_object()
        except Exception as e:
           return error_response(status_code=404, message="Demat Account not found.", error_details=str(e))

        response = super().update(request, *args, **kwargs)
        return ok_response(data=response.data, message="Successfully create user demat account.") 
       
    def perform_update(self, serializer):
        # Access token_added_date from the request data or set to now if not provided
        token_added_date = self.request.data.get('token_added_date')

        # Save the updated_by field with the current logged-in user's ID
        instance = serializer.save(updated_by_id=self.request.user.id)

        # Logic to check and update token_expiry_date and token_added_date
        if instance.broker.broker_name == Brokers.BrokerNames.DHAN:
            # Check if token_expiry_date exists and if it has expired
            if instance.token_expiry_date and instance.token_expiry_date < timezone.now():
                # Token has expired, set a new expiry date to 25 days from now
                instance.token_expiry_date = timezone.now() + timedelta(days=25)
                
                # Update the token_added_date to the current date and time
                instance.token_added_date = token_added_date

                # Save the updated instance with the new expiry and added dates
                instance.save()

        log_demat_account_creation.delay(
            user_id=self.request.user.id,
            account_id=instance.id,
            status = "Updated"

        )                        


# DeleteUserDematAccount
class DeleteUserDematAccount(generics.RetrieveDestroyAPIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    serializer_class = UserDematAccountSerializer
    
    def get_queryset(self):
        return UserDematAccount.objects.filter(is_active=True)
   
    def delete(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
        except Exception as e:
           return error_response(status_code=404, message="Demat account not found.", error_details=str(e))

        instance.is_active=False
        instance.save()
        log_demat_account_creation.delay(
            user_id=self.request.user.id,
            account_id=instance.id,
            status = "Deleted"

        )  
        serializer = self.get_serializer(instance)
        
        return ok_response(data=serializer.data, message="Successfully delete demat account.")   


# ViewIndicesMaster
class ViewIndicesMaster(generics.ListAPIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    serializer_class = IndicesMasterSerializer
    
    def get_queryset(self):
        queryset = IndicesMaster.objects.filter(is_active=True)
        
        symbol = self.request.query_params.get('symbol', None)
        exchange = self.request.query_params.get('exchange', None)
        
        if any([symbol,exchange]):
            filter_kwargs = {}
            
            if symbol is not None:
                filter_kwargs['symbol__istartswith'] = symbol
                
            if exchange is not None:
                filter_kwargs['exchange__istartswith'] = exchange
                
            return queryset.filter(**filter_kwargs)
        
        return queryset

    
# CreateIndicesMaster
class CreateIndicesMaster(generics.CreateAPIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    serializer_class = IndicesMasterSerializer

    def get_queryset(self):
        return IndicesMaster.objects.filter(is_active=True)
    
    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        return ok_response(data=response.data, message="Successfully create indice.")
    
    def perform_create(self, serializer):
        serializer.save(created_by_id=self.request.user.id, updated_by_id=self.request.user.id)    
        
# GetIndicesMaster 
class GetIndicesMaster(generics.RetrieveAPIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    serializer_class = IndicesMasterSerializer    
    
    def get_queryset(self):
        return IndicesMaster.objects.filter(is_active=True)
    
    def get(self, request, *args, **kwargs):

        try:
            instance = self.get_object()
        except Exception as e:
           return error_response(status_code=404, message="Indice not found.", error_details=str(e))

        instance = self.get_object()
        serializer = self.get_serializer(instance)
        response_data = serializer.data
        return ok_response(data=response_data, message="Successfully get indice.")
                  
                  
# UpdateIndicesMaster
class UpdateIndicesMaster(generics.RetrieveUpdateAPIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    serializer_class = IndicesMasterSerializer
    
    def get_queryset(self):
        return IndicesMaster.objects.filter(is_active=True)
       
    def put(self, request, *args, **kwargs):

        try:
            instance = self.get_object()
        except Exception as e:
           return error_response(status_code=404, message="Indice not found.", error_details=str(e))

        response = super().update(request, *args, **kwargs)
        return ok_response(data=response.data, message="Successfully update indice.")
       
    # save current login user id rootfollowed_user
    def perform_update(self, serializer):
        serializer.save(updated_by_id=self.request.user.id)                   


# DeleteIndicesMaster
class DeleteIndicesMaster(generics.RetrieveDestroyAPIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    serializer_class = IndicesMasterSerializer
    
    def get_queryset(self):
        return IndicesMaster.objects.filter(is_active=True)
   
    def delete(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
        except Exception as e:
           return error_response(status_code=404, message="Indice not found.", error_details=str(e))

        instance.is_active=False
        instance.save()
        serializer = self.get_serializer(instance)
        
        return ok_response(data=serializer.data, message="Successfully delete indice.")   

# Fetch DMat accountProfile 

class DematProfileAPIView(APIView):
    def post(self, request):
        client_id = request.data.get("client_id")
        access_token = request.data.get("access_token")
        
        if not client_id:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message=f"client_id is required", error_details="client_id is required")
        if not access_token:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message=f"access_token is required", error_details="access_token is required")

        try:
            # bk = UserDematAccount.objects.filter(is_active=True).first()
            bk = UserDematAccount.objects.get(client_id=client_id)
            if bk.broker.broker_name == Brokers.BrokerNames.FYERS:
                APP_ID = client_id
                access_token = bk.access_token
                APP_TYPE = bk.broker_credentials.get("app_type")

                client_id = f'{APP_ID}-{APP_TYPE}'
                
                # Initialize the FyersModel instance with your client_id, access_token, and enable async mode
                fyers = fyersModel.FyersModel(client_id=client_id, is_async=False, token=access_token, log_path="")

                # Make a request to get the user profile information
                response = fyers.get_profile()
                if(response.get("code") == 200):
                    print(response.get("data"))
                    return ok_response(data=response.get("data"), message="Successfully fetch broker profile.")   
                else:
                    return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="UserDematAccount with the given client_id does not exist", error_details=client_id)
            elif bk.broker.broker_name == Brokers.BrokerNames.ANGELONE:
                client_id =client_id
                api_key = bk.broker_credentials.get("api_key")
                totp_key = bk.broker_credentials.get("totp_key")
                password = bk.broker_credentials.get("password")

                totp = pyotp.TOTP(totp_key).now()
                smartApi = SmartConnect(api_key)
                smartApi.generateSession(client_id, password, totp)
                response = smartApi.getProfile(smartApi.refresh_token)
                print(response.get("data"))
                return ok_response(data=response.get("data"), message="Successfully fetch broker profile.")   

            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="UserDematAccount with the given client_id does not exist", error_details=client_id)

            
        except UserDematAccount.DoesNotExist:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Token is expired. Please Login First.", error_details=client_id)

# Fetch List Of Orders Of Given Client    
class FyerOrdersAPIView(APIView):
    def post(self, request):
        client_id = request.data.get("client_id")
        access_token = request.data.get("access_token")
        
        if not client_id:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message=f"client_id is required", error_details="client_id is required")
        if not access_token:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message=f"access_token is required", error_details="access_token is required")

        try:
            bk = UserDematAccount.objects.get(client_id=client_id,access_token=access_token)

            APP_ID = client_id
            access_token = bk.access_token
            APP_TYPE = bk.broker_credentials.get("app_type")

            client_id = f'{APP_ID}-{APP_TYPE}'
            
            # Initialize the FyersModel instance with your client_id, access_token, and enable async mode
            fyers = fyersModel.FyersModel(client_id=client_id, is_async=False, token=access_token, log_path="")

            # Make a request to get the user profile information
            response = fyers.orderbook()
            if(response.get("code") == 200):
                return ok_response(data=response.get("orderBook"), message="Successfully fetch Orders.")   
            else:
                return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="UserDematAccount with the given client_id does not exist", error_details=client_id)
                
            
        except UserDematAccount.DoesNotExist:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Token is expired. Please Login First.", error_details=client_id)

# Exit Selected Orders at LTP    
class FyerOrdersExitAPIView(APIView):
    def post(self, request):
        symbol_list = request.data.get("symbols")
        # Validate if symbol_list is a non-empty list
        if not isinstance(symbol_list, list) or not symbol_list:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message=f"Please send a list of symbols.", error_details=f"Please send a list of symbols.")

        symbol_data = {}
        for symbol in symbol_list:
            data = redis_client.get(symbol)
            if data:
                symbol_data[symbol] = data.decode('utf-8')  # Decode the byte data to string
            else:
                symbol_data[symbol] = None 

        # Now loop through symbol_data to update the full_exit value for each strategy
        for symbol, full_exit_value in symbol_data.items():
            if full_exit_value is not None:
                # Convert full_exit_value to a float (assuming it's a numeric value as per your model)
                full_exit_value = float(full_exit_value)
                try:
                    # Find the Strategy by the symbol
                    strategy = Strategy.objects.get(symbol=symbol,buy_status = True,is_active=True)

                    # Update the full_exit value
                    strategy.full_exit = full_exit_value
                    strategy.target = full_exit_value

                    # Save the updated strategy object
                    strategy.save()


                except Strategy.DoesNotExist:
                    # If the strategy does not exist, handle this case (e.g., log or return an error)
                    return error_response(status_code=status.HTTP_400_BAD_REQUEST, message=f"Strategy with symbol {symbol} not found OR {symbol} are expired or inactive or alredy SELL", error_details=f"Strategy with symbol {symbol} not found OR {symbol} are expired or inactive or alredy SELL.")

        return ok_response(data=symbol_data, message="Successfully exit orders at current LTP as given.")   
        
        

# AngelOneLoginAPIView
class AngelOneLoginAPIView(APIView):
    
    def get_totp(self, totp_key):
        totp = pyotp.TOTP(totp_key).now()
        return totp
        
    def post(self, request):
        client_id = request.data.get("client_id")
        
        # Check if client id is provided
        if not client_id:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="client id is required", error_details=client_id)

        try:
            user = UserDematAccount.objects.filter(client_id=client_id, is_active=True).first()
            if not user:
                return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Angelone user not found", error_details=client_id)

            api_key = user.broker_credentials.get("api_key")
            password = user.broker_credentials.get("password")
            totp_key = user.broker_credentials.get("totp_key")

            smartApi = SmartConnect(api_key)

            totp = self.get_totp(totp_key)
            if not totp:
                return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="TOTP generate error", error_details=totp_key)

            data = smartApi.generateSession(client_id, password, totp)

            if data['status'] == False:
                return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Session generate error", error_details=data)
            
            refreshToken = data['data']['refreshToken']

            if refreshToken:
                user.access_token = refreshToken
                user.is_logged_in = True
                user.save()  

            serializer = UserDematAccountSerializer(user)
            return ok_response(data=serializer.data, message='Access token stored successfully.')
        
        except UserDematAccount.DoesNotExist:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="UserDematAccount with the given client_id does not exist", error_details=client_id)


class BrokerLoginAPIView(APIView):
    def get_totp(self, totp_key):
        return pyotp.TOTP(totp_key).now()

    def send_login_otp(self, fy_id, app_id):
        try:
            result_string = requests.post(url=URL_SEND_LOGIN_OTP, json={"fy_id": fy_id, "app_id": app_id})
            if result_string.status_code != 200:
                return [ERROR, result_string.text]
            result = json.loads(result_string.text)
            return [SUCCESS, result["request_key"]]
        except Exception as e:
            return [ERROR, str(e)]

    def verify_totp(self, request_key, totp):
        try:
            result_string = requests.post(url=URL_VERIFY_TOTP, json={"request_key": request_key, "otp": totp})
            if result_string.status_code != 200:
                return [ERROR, result_string.text]
            result = json.loads(result_string.text)
            return [SUCCESS, result["request_key"]]
        except Exception as e:
            return [ERROR, str(e)]

    def post(self, request):
        # client_id = request.data.get("client_id")
        client_ids = request.data.get("client_id", [])  # Expecting an array from the request body
        
        if not isinstance(client_ids, list) or not client_ids:
            return error_response(status_code=400, message="Invalid input.", error_details="client_id should be a non-empty list.")

        
        try:
            for client_id in client_ids:
                print(client_id)
                user = UserDematAccount.objects.get(client_id=client_id)
                broker = user.broker.broker_name
                broker_credentials = user.broker_credentials
                
                if broker == Brokers.BrokerNames.DHAN:
                    return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="No Required Login For Dhan", error_details=broker)

                if broker == Brokers.BrokerNames.ANGELONE:
                    print(Brokers.BrokerNames.ANGELONE)
                    api_key = broker_credentials.get("api_key")
                    password = broker_credentials.get("password")
                    totp_key = broker_credentials.get("totp_key")
                    
                    smartApi = SmartConnect(api_key)
                    totp = self.get_totp(totp_key)
                    if not totp:
                        return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="TOTP generate error")
                    
                    data = smartApi.generateSession(client_id, password, totp)
                    if not data.get('status'):
                        return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Session generate error", error_details=data)
                    
                    user.access_token = data['data']['refreshToken']
                    user.is_logged_in = True
                    expiry = datetime.now().replace(hour=23, minute=59, second=59, microsecond=0)
                    
                    bk.token_added_date = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
                    bk.token_expiry_date = expiry.strftime("%Y-%m-%dT%H:%M:%S")
                    user.save()

                elif broker == Brokers.BrokerNames.FYERS:
                    print("akshayyyyyyy")
                    bk = UserDematAccount.objects.get(client_id=client_id)

                    APP_ID = client_id
                    APP_TYPE = bk.broker_credentials.get("app_type")
                    client_id = f'{APP_ID}-{APP_TYPE}'
                    FY_ID = bk.broker_credentials.get("fy_id")
                    APP_ID_TYPE = bk.broker_credentials.get("app_id_type")
                    TOTP_KEY = bk.broker_credentials.get("totp_key")
                    PIN = bk.broker_credentials.get("pin")
                    SECRET_KEY = bk.broker_credentials.get("secret_id")
                    REDIRECT_URI = bk.broker_credentials.get("redirect_uri")

                    session = fyersModel.SessionModel(client_id=client_id, secret_key=SECRET_KEY, redirect_uri=REDIRECT_URI,
                                                    response_type='code', grant_type='authorization_code')
                    
                    url_to_activate = session.generate_authcode()
                    if not bk.is_url_activated:
                        webbrowser.open(url_to_activate)
                        bk.is_url_activated = True
                        bk.save()
                        time.sleep(10)

                    print(f'URL to activate APP: {url_to_activate}')
                    
                    # Step 1: Retrieve request_key from send_login_otp API
                    send_otp_result = self.send_login_otp(fy_id=FY_ID, app_id=APP_ID_TYPE)
                    if send_otp_result[0] != SUCCESS:
                        return error_response(status_code=status.HTTP_400_BAD_REQUEST, message=f"send_login_otp failure", error_details=send_otp_result[1])

                    # Step 2: Verify TOTP and get request_key from verify_otp API
                    for _ in range(1, 3):
                        request_key = send_otp_result[1]
                        verify_totp_result = self.verify_totp(request_key=request_key, totp=pyotp.TOTP(TOTP_KEY).now())
                        if verify_totp_result[0] != SUCCESS:
                            time.sleep(1)
                        else:
                            break

                    request_key_2 = verify_totp_result[1]

                    # Step 3: Verify PIN and get the access token
                    ses = requests.Session()
                    payload_pin = {"request_key": request_key_2, "identity_type": "pin", "identifier": PIN, "recaptcha_token": ""}
                    res_pin = ses.post(URL_VERIFY_PIN, json=payload_pin).json()

                    if 'data' not in res_pin:
                        return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="PIN verification failed", error_details=res_pin)

                    ses.headers.update({
                        'authorization': f"Bearer {res_pin['data']['access_token']}"
                    })
                    
                
                    authParam = {
                        "fyers_id":FY_ID,
                        "app_id":APP_ID,
                        "redirect_uri":REDIRECT_URI,
                        "appType":APP_TYPE,
                        "code_challenge":"",
                        "state":"None",
                        "scope":"",
                        "nonce":"",
                        "response_type":"code",
                        "create_cookie":True
                    }

                    authres = ses.post('https://api-t1.fyers.in/api/v3/token', json=authParam).json()
                    
                    if 'Url' not in authres:
                        return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Authorization failed", error_details=authParam)
                    
                    url = authres['Url']
                    parsed = urlparse(url)
                    auth_code = parse_qs(parsed.query)['auth_code'][0]
                    session.set_token(auth_code)
                    
                    # Generate token and store the access token
                    response = session.generate_token()
                    access_token = response.get("access_token", None)

                    print("*"*100)
                    print("access_token")
                    print("datetime.now()::::::::::::::::::::")
                    print(datetime.now())
                    if access_token:
                        expiry = datetime.now().replace(hour=23, minute=59, second=59, microsecond=0)

                        bk.access_token = access_token
                        bk.is_logged_in = True
                        bk.token_added_date = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
                        bk.token_expiry_date = expiry.strftime("%Y-%m-%dT%H:%M:%S")
                        bk.save()  

                        serializer = UserDematAccountSerializer(bk)
                        # return ok_response(data=serializer.data, message='Access token stored successfully.')

                    
                serializer = UserDematAccountSerializer(user)
            return ok_response(data=serializer.data, message='Access token stored successfully.')
        
        except UserDematAccount.DoesNotExist:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="UserDematAccount not found")
        
        
class BrokerOrdersAPIView(APIView):
    def post(self, request):
        client_id = request.data.get("client_id")
        # access_token = request.data.get("access_token")
        
        if not client_id:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message=f"client_id is required", error_details="client_id is required")
        # if not access_token:
        #     return error_response(status_code=status.HTTP_400_BAD_REQUEST, message=f"access_token is required", error_details="access_token is required")

        try:
            bk = UserDematAccount.objects.get(client_id=client_id)            
            match bk.broker.broker_name:
                case Brokers.BrokerNames.DHAN:
                    dhan = dhanhq(client_id, bk.access_token)
                    response = dhan.get_order_list()
                    # Make a request to get the user profile information
                    # response = smartApi.orderBook()
                    if(response.get("status") == "success"):
                        return ok_response(data=response.get("data"), message="Successfully fetch Orders.")   
                    else:
                        return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="UserDematAccount with the given client_id does not exist", error_details=client_id)
               
                case Brokers.BrokerNames.ANGELONE:
                    try:
                        client_code = client_id
                        access_token = bk.access_token
                        api_key = bk.broker_credentials.get("api_key")
                        password = bk.broker_credentials.get("password")
                        totp_secret = bk.broker_credentials.get("totp_key")
                    
                        smartApi = SmartConnect(api_key)

                        totp = pyotp.TOTP(totp_secret).now()

                        data = smartApi.generateSession(client_code, password, totp)

                        if not data['status']:
                            # logger.error(data)
                            exit()

                        authToken = data['data']['jwtToken']
                        refreshToken = data['data']['refreshToken']
                        feedToken = smartApi.getfeedToken()
                        # smartApi.getProfile(refreshToken)
                        smartApi.generateToken(refreshToken)

                        # Make a request to get the user profile information
                        response = smartApi.orderBook()
                        print("response::")
                        print(response)
                        if(response.get("status") == True):
                            return ok_response(data=response.get("data"), message="Successfully fetch Orders.")   
                        else:
                            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="UserDematAccount with the given client_id does not exist", error_details=client_id)
                    except UserDematAccount.DoesNotExist:
                        return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="User Not Found.", error_details=client_id)
                    
                case Brokers.BrokerNames.FYERS:
                    client_id = request.data.get("client_id")
                    # access_token = request.data.get("access_token")
                    
                    if not client_id:
                        return error_response(status_code=status.HTTP_400_BAD_REQUEST, message=f"client_id is required", error_details="client_id is required")
                
                    try:
                        bk = UserDematAccount.objects.get(client_id=client_id)

                        APP_ID = client_id
                        access_token = bk.access_token
                        APP_TYPE = bk.broker_credentials.get("app_type")

                        client_id = f'{APP_ID}-{APP_TYPE}'
                        
                        # Initialize the FyersModel instance with your client_id, access_token, and enable async mode
                        fyers = fyersModel.FyersModel(client_id=client_id, is_async=False, token=access_token, log_path="")

                        # Make a request to get the user profile information
                        response = fyers.orderbook()
                        if(response.get("code") == 200):
                            return ok_response(data=response.get("orderBook"), message="Successfully fetch Orders.")   
                        else:
                            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="UserDematAccount with the given client_id does not exist", error_details=client_id)
                    except UserDematAccount.DoesNotExist:
                        return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="User Not Found.", error_details=client_id)
                    
        except UserDematAccount.DoesNotExist:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Token is expired. Please Login First.", error_details=client_id)



class AngelOneOrdersAPIView(APIView):
    def post(self, request):
        client_id = request.data.get("client_id")
        access_token = request.data.get("access_token")
        
        if not client_id:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message=f"client_id is required", error_details="client_id is required")
        if not access_token:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message=f"access_token is required", error_details="access_token is required")

        try:
            bk = UserDematAccount.objects.get(client_id=client_id,access_token=access_token)

            client_code = client_id
            access_token = bk.access_token
            api_key = bk.broker_credentials.get("api_key")
            password = bk.broker_credentials.get("password")
            totp_secret = bk.broker_credentials.get("totp_secret")
        
            # # User credentials
            # api_key = "hgu8L8X9"
            # client_code = "A52668826"       
            # password = "1432"
            # totp_secret = "ZBL4BVJQCRP2YFNNXH7IBLEE4A"

            smartApi = SmartConnect(api_key)
            totp = pyotp.TOTP(totp_secret).now()
            data = smartApi.generateSession(client_code, password, totp)

            if not data['status']:
                # logger.error(data)
                exit()

            authToken = data['data']['jwtToken']
            refreshToken = data['data']['refreshToken']
            feedToken = smartApi.getfeedToken()
            smartApi.getProfile(refreshToken)
            smartApi.generateToken(refreshToken)

            # Make a request to get the user profile information
            response = smartApi.orderBook()
            if(response.get("code") == 200):
                return ok_response(data=response.get("orderBook"), message="Successfully fetch Orders.")   
            else:
                return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="UserDematAccount with the given client_id does not exist", error_details=client_id)
                
            
        except UserDematAccount.DoesNotExist:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Token is expired. Please Login First.", error_details=client_id)



class DhanOrdersAPIView(APIView):
    def post(self, request):
        client_id = request.data.get("client_id")
        access_token = request.data.get("access_token")
        
        if not client_id:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message=f"client_id is required", error_details="client_id is required")
        if not access_token:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message=f"access_token is required", error_details="access_token is required")

        try:
            dhan = dhanhq(client_id, access_token)
            response = dhan.get_order_list()
            print("response:::")
            print(response)

            # Make a request to get the user profile information
            # response = smartApi.orderBook()
            if(response.get("status") == "success"):
                return ok_response(data=response.get("data"), message="Successfully fetch Orders.")   
            else:
                return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="UserDematAccount with the given client_id does not exist", error_details=client_id)
                
            
        except UserDematAccount.DoesNotExist:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Token is expired. Please Login First.", error_details=client_id)

        
class FetchFund(APIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)
    
    def get(self, request):

        try:

            users = UserDematAccount.objects.filter(is_active=True).all()  

            funds = [] 
            
            for user in users:
                print(user.client_id)
                if user.broker.broker_name==Brokers.BrokerNames.ANGELONE:

                    client_id = user.client_id
                    api_key = user.broker_credentials.get("api_key")  # Assuming broker_credentials is a dictionary field
                    totp_key = user.broker_credentials.get("totp_key")
                    password = user.broker_credentials.get("password")

                    totp = pyotp.TOTP(totp_key).now()
                            
                    smartApi = SmartConnect(api_key)
                    smartApi.generateSession(client_id, password, totp)

                    response = smartApi.rmsLimit()
                    print("response::::::::::::",response)
                    if response.get("success" )== False:
                        user.fund = user.fund
                        user.save()
                    else:    
                        net_balance = response['data']['net']
                        user.fund = net_balance
                        user.save()
                    
                    funds.append({'broker': user.broker.broker_name, 'user': user.full_name, 'fund': net_balance})
                    
                if user.broker.broker_name==Brokers.BrokerNames.DHAN:
                    
                    client_id = user.client_id
                    access_token = user.access_token
                        
                    dhan = dhanhq(client_id, access_token)

                    response = dhan.get_fund_limits()
                    available_balance = user.fund
                    if(response.get("status") == "success"):
                        available_balance = response['data']['availabelBalance']
                        user.fund = available_balance
                    else:    
                        user.fund = user.fund
                        
                    user.save()

                    funds.append({'broker': user.broker.broker_name, 'user': user.full_name, 'fund': available_balance}) 

                if user.broker.broker_name==Brokers.BrokerNames.FYERS:
                    
                    client_id = user.client_id + "-100"
                    access_token = user.access_token

                    fyers = fyersModel.FyersModel(client_id=client_id, is_async=False, token=access_token, log_path="")

                    response = fyers.funds()
                    
                    if(response.get("s") == "error"):
                        user.fund = user.fund
                        user.save()
                        
                        
                    else:    
                        total_balance_equity = response['fund_limit'][0].get('equityAmount')
                        
                        user.fund = total_balance_equity
                        user.save()

                        funds.append({'broker': user.broker.broker_name, 'user': user.full_name, 'fund': total_balance_equity}) 
             
             
            return ok_response(data=funds, message='Fund fetch successfully.')
        
        except Exception as e:
            print(e)
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Fund cannot fetch", error_details=str(e))
        

class ToggleIsMasterStatus(APIView):
    lookup_field = "client_id"

    # authentication_classes = [JWTAuthentication]
    # permission_classes = (IsAuthenticated,)
    
    def get_queryset(self):
        # Assuming `Brokers` model has a `client_id` field
        return UserDematAccount.objects.filter(is_active=True)

    def put(self, request, *args, **kwargs):
        client_id = self.kwargs.get("client_id")  # Get client_id from the URL
        
        # Fetch the broker instance by client_id
        try:
            instance = UserDematAccount.objects.get(client_id=client_id, is_active=True)
        except UserDematAccount.DoesNotExist:
            return error_response(status_code=404, message="Demat account not found.", error_details="Demat account with the given client_id not found or inactive.")
        
        # Toggle the trading_disabled field
        if instance.is_master:
            instance.is_master = False  # If it's True, set it to False
        else:
            instance.is_master = True  # If it's False, set it to True
        
        instance.save()  # Save the changes
        print("instance.is_master:::")
        print(instance.is_master)
        if not instance.is_master:
            print(client_id)
            deleted_count, _ = Follow.objects.filter(follower__client_id=client_id).delete()
            redis_key = f"*copy_trading_{client_id}*"
            print(redis_key)
            # Fetch all matching keys
            keys_to_delete = redis_client.scan_iter(redis_key)

            # Delete the keys
            for key in keys_to_delete:
                redis_client.delete(key)
          # Manually create a response data dict
        response_data = {
            "client_id": instance.client_id,
            "is_active": instance.is_active,
            "is_master": instance.is_master,
            # Include any other fields you need to return
        }
        
        return ok_response(data=response_data, message="Successfully toggled is master status.")
    

# FollowTrader
class FollowTrader(generics.CreateAPIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)

    serializer_class = FollowSerializer

    def get_queryset(self):
        return Follow.objects.filter(is_active=True).all()

    def create(self, request, *args, **kwargs):
        follower_id = request.data.get('follower_id')
        followed_id = request.data.get('followed_id')

        if follower_id == followed_id:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="Cannot follow yourself.", error_details=follower_id)

        follower_user = UserDematAccount.objects.filter(id=follower_id).first()
        followed_user = UserDematAccount.objects.filter(id=followed_id).first()

        if not follower_user:
            return error_response(status_code=404, message="Follower user does not exist.", error_details=follower_id)

        if not followed_user:
            return error_response(status_code=404, message="Followed user does not exist.", error_details=followed_id)

        if not follower_user.is_master:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="The follower user is not the master.", error_details=follower_id)

        # Ensure a Follow instance exists
        follow_instance, created = Follow.objects.get_or_create(follower=follower_user, defaults={'created_by': self.request.user, 'updated_by': self.request.user})

        if followed_user in follow_instance.followed.all():
            follow_instance.followed.remove(followed_user)
            return ok_response(data=followed_user.full_name, message="Unfollowed user successfully.")
        else:
            follow_instance.followed.add(followed_user)
            return ok_response(data=followed_user.full_name, message="Followed user successfully.")


class ViewFollowers(generics.ListAPIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = (IsAuthenticated,)

    serializer_class = FollowSerializer

    def get_queryset(self):
        
        queryset = Follow.objects.filter(is_active=True).all()
        
        full_name = self.request.query_params.get('full_name', None)
        
        if any([full_name]):
            filter_kwargs = {}
            
            if full_name is not None:
                filter_kwargs['follower__full_name__istartswith'] = full_name
                
            return queryset.filter(**filter_kwargs)
        
        return queryset


# View MultiOrdersLogs
class ViewUserDematAccountLogs(generics.ListAPIView):
    
    serializer_class = UserDematAccountLogSerializer
    
    def get_queryset(self):
        queryset = UserDematAccountLog.objects.filter().all().order_by('-id')
        
        full_name = self.request.query_params.get('full_name', None)
        
        if any([full_name]):
            filter_kwargs = {}
            
            if full_name is not None:
                filter_kwargs['full_name__istartswith'] = full_name
                
            return queryset.filter(**filter_kwargs)
        
        return queryset 

class BrokerOrdersAllUsersAPIView(APIView):
    def get_client(self,client_id):
        User = UserDematAccount.objects.filter(client_id=client_id).first()
        return User
    def format_date(self,date_str):
        if not date_str:
            return None  # Return None if date is missing

        # Try parsing different date formats
        possible_formats = ["%Y-%m-%d %H:%M:%S", "%d%b%Y"]  # Example: '2025-04-03 14:30:00' or '03APR2025'
        
        for fmt in possible_formats:
            try:
                parsed_date = datetime.strptime(date_str, fmt)
                return parsed_date.strftime("%Y-%m-%d %H:%M:%S")  # Standard output format
            except ValueError:
                continue  # Try the next format

        return date_str  # Return original if no format matched
    def get_fyers_order_status(self, status):
        return {
                    1: "Canceled",
                    2: "Traded / Filled",
                    3: "(Not used currently)",
                    4: "Transit",
                    5: "Rejected",
                    6: "Pending",
                    7: "Expired"
                }.get(status, "Unknown Status")
    def get_fyers_order_side(self, side):
        return {
                1: "BUY",
                2: "SELL"
        }.get(side, "Unknown Type") 
    def get_fyers_order_type(self, type):
        return {
                1: "LIMIT",
                2: "MARKET",
                3: "STOPLOSS MARKET (SL-M)",
                4: "STOPLOSS LIMIT (SL-L)"
        }.get(type, "Unknown Type")   
    
    def get_fyers_order_exchange(self,segment):
         return {
        # CM Segment
        '.': 'CM segment',
        0: 'EQ (EQUITY)',
        1: 'PREFSHARES',
        2: 'DEBENTURES',
        3: 'WARRANTS',
        4: 'MISC (NSE, BSE)',
        5: 'SGB',
        6: 'G - Secs',
        7: 'T - Bills',
        8: 'MF',
        9: 'ETF',
        10: 'INDEX',
        50: 'MISC (BSE)',

        # FO Segment
        11: 'FUTIDX',
        12: 'FUTIVX',
        13: 'FUTSTK',
        14: 'OPTIDX',
        15: 'OPTSTK',

        # CD Segment
        16: 'FUTCUR',
        17: 'FUTIRT',
        18: 'FUTIRC',
        19: 'OPTCUR',
        20: 'UNDCUR',
        21: 'UNDIRC',
        22: 'UNDIRT',
        23: 'UNDIRD',
        24: 'INDEX_CD',
        25: 'FUTIRD',

        # COM Segment
        30: 'FUTCOM',
        31: 'OPTFUT',
        32: 'OPTCOM',
        33: 'FUTBAS',
        34: 'FUTBLN',
        35: 'FUTENR',
        36: 'OPTBLN',
        37: 'OPTFUT (NCOM)',
    }.get(segment, "Unknown Instrument Type")  
         
                 
    def process_orders(self, data,order_status):
        all_orders = []
        id = 1
        for item in data:
            if "orders" in item and isinstance(item["orders"], list):  # Ensure 'orders' exists and is a list
                client_id = item.get("client_id", "Unknown")  # Get client ID, default to 'Unknown' if not present
                broker_name = item.get("broker", "Unknown")  # Get broker name

                for order in item["orders"]:
                    
                    order_status = order_status.lower()
                    
                    o_status = order.get("orderStatus") or order.get("orderstatus") or self.get_fyers_order_status(order.get("status"))
                    
                    if  order_status == "" or order_status == o_status.lower():                        
                        exchange = order.get("exchangeSegment") or order.get("exchange")
                        if broker_name == Brokers.BrokerNames.FYERS:
                            exchange = self.get_fyers_order_exchange(order.get("instrument"))
                                                     
                        filtered_order = {
                                                "id": id,
                                                "broker_name": broker_name,
                                                "client_id": client_id,
                                                "client_name":self.get_client(client_id).full_name,
                                                "order_id": order.get("orderId") or order.get("orderid") or order.get("id"),
                                                "trading_symbol": order.get("tradingSymbol") or order.get("tradingsymbol") or order.get("symbol"),
                                                "symbol_token": order.get("securityId") or order.get("symboltoken") or order.get("fyToken"),
                                                "price": order.get("price") or order.get("price") or order.get("limitPrice"),
                                                "quantity": order.get("quantity") or order.get("quantity") or order.get("qty"),
                                                "product_type": order.get("productType") or order.get("producttype") ,
                                                "order_status": order.get("orderStatus") or order.get("orderstatus") or self.get_fyers_order_status(order.get("status")),
                                                "transaction_type": order.get("transactionType") or order.get("transactiontype") or self.get_fyers_order_side(order.get("side")),
                                                "order_type": order.get("orderType") or order.get("ordertype")or self.get_fyers_order_type(order.get("type")),
                                                "exchange": exchange,
                                                "create_time": self.format_date(order.get("createTime")) or self.format_date(order.get("exchtime")) or self.format_date(order.get("orderDateTime")),
                                            }
                        all_orders.append(filtered_order)
                        id += 1

        return all_orders
    def get(self, request):
        try:
            # instance = UserDematAccount.objects.get(client_id=client_id, is_active=True)

            users = UserDematAccount.objects.all() # Fetch all users
            if not users.exists():
                return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="No user accounts found.", error_details="No user accounts found.")

            orders = []  # List to store all fetched orders
            order_status = self.request.query_params.get('order_status', "")

            for bk in users:
                client_id = bk.client_id
                match bk.broker.broker_name:
                    case Brokers.BrokerNames.DHAN:
                        try:
                            dhan = dhanhq(client_id, bk.access_token)
                            response = dhan.get_order_list()

                            if response.get("status") == "success":
                                orders.append({
                                    "client_id": client_id,
                                    "broker": Brokers.BrokerNames.DHAN,
                                    "orders": response.get("data", [])
                                })
                            else:
                                orders.append({
                                    "client_id": client_id,
                                    "broker": Brokers.BrokerNames.DHAN,
                                    "error": "Failed to fetch orders"
                                })
                        except Exception as e:
                            orders.append({"client_id": client_id, "broker": Brokers.BrokerNames.DHAN, "error": str(e)})

                    case Brokers.BrokerNames.ANGELONE:
                        try:
                            print("*"*100)
                            
                            print(client_id)   
                            
                            client_code = client_id
                            access_token = bk.access_token
                            api_key = bk.broker_credentials.get("api_key")
                            password = bk.broker_credentials.get("password")
                            totp_secret = bk.broker_credentials.get("totp_key")

                            smartApi = SmartConnect(api_key)
                            totp = pyotp.TOTP(totp_secret).now()
                            data = smartApi.generateSession(client_code, password, totp)

                            if not data['status']:
                                orders.append({"client_id": client_id, "broker":Brokers.BrokerNames.ANGELONE, "error": "Session generation failed"})
                                continue

                            refreshToken = data['data']['refreshToken']
                            smartApi.generateToken(refreshToken)
                            response = smartApi.orderBook() 
                            if response.get("status") == True:
                                orders.append({
                                    "client_id": client_id,
                                    "broker": Brokers.BrokerNames.ANGELONE,
                                    "orders": response.get("data", [])
                                })
                            else:
                                orders.append({
                                    "client_id": client_id,
                                    "broker": Brokers.BrokerNames.ANGELONE,
                                    "error": "Failed to fetch orders"
                                })
                        except Exception as e:
                            orders.append({"client_id": client_id, "broker": Brokers.BrokerNames.ANGELONE, "error": str(e)})

                    case Brokers.BrokerNames.FYERS:
                     
                        try:
                            APP_ID = client_id
                            access_token = bk.access_token
                            APP_TYPE = bk.broker_credentials.get("app_type")
                            fyers_client_id = f'{APP_ID}-{APP_TYPE}'

                            fyers = fyersModel.FyersModel(client_id=fyers_client_id, is_async=False, token=access_token, log_path="")
                            response = fyers.orderbook()

                            if response.get("code") == 200:
                                orders.append({
                                    "client_id": client_id,
                                    "broker": Brokers.BrokerNames.FYERS,
                                    "orders": response.get("orderBook", [])
                                })
                            else:
                                orders.append({
                                    "client_id": client_id,
                                    "broker": Brokers.BrokerNames.FYERS,
                                    "error": "Failed to fetch orders"
                                })
                        except Exception as e:
                            orders.append({"client_id": client_id, "broker": Brokers.BrokerNames.FYERS, "error": str(e)})
            orders = self.process_orders(orders,order_status)
            response_data = {
                "filter": [
                            {
                                "value": "TRADED",
                                "label": "TRADED / FILLED"
                            },
                            {
                                "value": "PENDING",
                                "label": "PENDING"
                            },
                            {
                                "value": "COMPLETE",
                                "label": "COMPLETE"
                            },
                            {
                                "value": "TRANSIT",
                                "label": "TRANSIT"
                            },
                            {
                                "value": "REJECTED",
                                "label": "REJECTED"
                            },
                            {
                                "value": "EXPIRED",
                                "label": "EXPIRED"
                            },
                            {
                                "value": "CANCELLED",
                                "label": "CANCELLED"
                            },
                        ],
                "data": orders
            }
            return ok_response(data=response_data, message="Successfully fetched orders for all users.")
        
        except Exception as e:
            return error_response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, message="Internal Server Error", error_details=str(e))
    

class BrokerPositionsAllUsersAPIView(APIView):
    def check_position_status(self,net_qty):
        if net_qty > 0:
            return "OPEN (Long Position)"
        elif net_qty < 0:
            return "OPEN (Short Position)"
        else:
            return "CLOSED"
    def format_date(self,date_str):
        if not date_str:
            return None  # Return None if date is missing

        # Try parsing different date formats
        possible_formats = ["%Y-%m-%d %H:%M:%S", "%d%b%Y"]  # Example: '2025-04-03 14:30:00' or '03APR2025'
        
        for fmt in possible_formats:
            try:
                parsed_date = datetime.strptime(date_str, fmt)
                return parsed_date.strftime("%Y-%m-%d %H:%M:%S")  # Standard output format
            except ValueError:
                continue  # Try the next format

        return date_str  # Return original if no format matched
    def process_orders(self, data,order_status):
        all_orders = []
        id = 1  # Start ID from 1
        for item in data:
            if "orders" in item and isinstance(item["orders"], list):  # Ensure 'orders' exists and is a list
                client_id = item.get("client_id", "Unknown")  # Get client ID, default to 'Unknown' if not present
                broker_name = item.get("broker", "Unknown")  # Get broker name

                for order in item["orders"]:
                    print("order:")
                    print(order)
                    order_status = order_status.lower()
                    o_status = order.get("positionType") or self.check_position_status(int(order.get("netqty")))
                    if  order_status == "" or order_status == o_status.lower():
                        filtered_order = {
                                                "id": id,
                                                "broker_name": broker_name,
                                                "client_id": client_id,
                                                "trading_symbol": order.get("tradingSymbol") or order.get("tradingsymbol"),
                                                "security_id": order.get("securityId") or 0,
                                                "avg_value": order.get("buyAvg") or order.get("buyavgprice"),
                                                "avg_trade_price": order.get("sellAvg") or order.get("sellavgprice"),
                                                "quantity": order.get("buyQty") or order.get("buyqty"),
                                                "product_type": order.get("productType") or order.get("producttype"),
                                                "order_status": order.get("positionType") or self.check_position_status(int(order.get("netqty"))),
                                                "order_type": "SELL" if order.get("sellQty") or order.get("sellqty") else "BUY",
                                                
                                                "order_price": order.get("costPrice") or order.get("buyamount"),
                                                # "order_id": order.get("securityId") or order.get("symboltoken"),
                                                "exchange": order.get("exchangeSegment") or order.get("exchange"),
                                                "pnl": order.get("realizedProfit") or order.get("pnl"),
                                                "exp_date": self.format_date(order.get("drvExpiryDate") or order.get("expirydate")),
                                            }
                        all_orders.append(filtered_order)
                        id += 1

        return all_orders
    def get(self, request):
        try:
            order_status = self.request.query_params.get('order_status', "")

            users = UserDematAccount.objects.all()  # Fetch all users
            if not users.exists():
                return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="No user accounts found.", error_details="No user accounts found.")

            orders = []  # List to store all fetched orders

            for bk in users:
                client_id = bk.client_id

                match bk.broker.broker_name:
                    case Brokers.BrokerNames.DHAN:
                        try:
                            dhan = dhanhq(client_id, bk.access_token)
                            response = dhan.get_positions()
                            if response.get("status") == "success":
                                orders.append({
                                    "client_id": client_id,
                                    "broker": Brokers.BrokerNames.DHAN,
                                    "orders": response.get("data", [])
                                })
                            else:
                                orders.append({
                                    "client_id": client_id,
                                    "broker": Brokers.BrokerNames.DHAN,
                                    "error": "Failed to fetch orders"
                                })
                        except Exception as e:
                            orders.append({"client_id": client_id, "broker": Brokers.BrokerNames.DHAN, "error": str(e)})

                    case Brokers.BrokerNames.ANGELONE:
    
                        try:
                            client_code = client_id
                            access_token = bk.access_token
                            api_key = bk.broker_credentials.get("api_key")
                            password = bk.broker_credentials.get("password")
                            totp_secret = bk.broker_credentials.get("totp_key")

                            smartApi = SmartConnect(api_key)
                            totp = pyotp.TOTP(totp_secret).now()
                            data = smartApi.generateSession(client_code, password, totp)

                            if not data['status']:
                                orders.append({"client_id": client_id, "broker": Brokers.BrokerNames.ANGELONE, "error": "Session generation failed"})
                                continue

                            refreshToken = data['data']['refreshToken']
                            smartApi.generateToken(refreshToken)
                            response = smartApi.position()

                            if response.get("status") == True:
                                orders.append({
                                    "client_id": client_id,
                                    "broker": Brokers.BrokerNames.ANGELONE,
                                    "orders": response.get("data", [])
                                })
                            else:
                                orders.append({
                                    "client_id": client_id,
                                    "broker": Brokers.BrokerNames.ANGELONE,
                                    "error": "Failed to fetch orders"
                                })
                        except Exception as e:
                            orders.append({"client_id": client_id, "broker": Brokers.BrokerNames.ANGELONE, "error": str(e)})

                    case Brokers.BrokerNames.FYERS:
                        try:
                            APP_ID = client_id
                            access_token = bk.access_token
                            APP_TYPE = bk.broker_credentials.get("app_type")
                            fyers_client_id = f'{APP_ID}-{APP_TYPE}'

                            fyers = fyersModel.FyersModel(client_id=fyers_client_id, is_async=False, token=access_token, log_path="")
                            response = fyers.positions()
 
                            if response.get("code") == 200:
                                orders.append({
                                    "client_id": client_id,
                                    "broker": Brokers.BrokerNames.FYERS,
                                    "orders": response.get("netPositions", [])
                                })
                            else:
                                orders.append({
                                    "client_id": client_id,
                                    "broker": Brokers.BrokerNames.FYERS,
                                    "error": "Failed to fetch orders"
                                })
                        except Exception as e:
                            orders.append({"client_id": client_id, "broker": Brokers.BrokerNames.FYERS, "error": str(e)})
            orders = self.process_orders(orders,order_status)
            response_data = {
                 "orderStatus": [
                                    { "value": "OPEN", "label": "Open Positions" },
                                    { "value": "CLOSED", "label": "Closed Positions" },
                                    { "value": "LONG", "label": "Long Positions" }
                                ],
                "data": orders
            }
            return ok_response(data=response_data, message="Successfully fetched orders for all users.")
        
        except Exception as e:
            return error_response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, message="Internal Server Error", error_details=str(e))


#Exit Open Positions    
        
class ExitOpenOrder(APIView):
    def post(self, request):
        try:
            # {
            #   "orders": [
            #     {
            #       "client_id": "client1",
            #       "security_id": "123456",
            #       "symbol": "Symbol"
            #       "exchange_segment": "NSE_FNO",
            #       "quantity": 50,
            #       "product_type":"MARGIN",
            #     },
            #     {
            #       "client_id": "client2",
            #       "security_id": "123456",
            #       "symbol": "Symbol"
            #       "exchange_segment": "NSE_FNO",
            #       "quantity": 75
            #       "product_type":"MARGIN",
            
            #     }
            #   ]
            # }
            orders = request.data.get("orders", [])

            if not orders:
                return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="No orders provided", error_details="No orders provided")

            results = []  # Store results for each order

            for order in orders:
                try:
                    client_id = order["client_id"]
                    security_id = order["security_id"]
                    exchange_segment = order["exchange_segment"]
                    quantity = order["quantity"]
                    product_type = order["product_type"]
                    symbol = order["symbol"]
                    
                    # Get broker credentials from your database
                    user = UserDematAccount.objects.get(client_id=client_id)
                    broker_name = user.broker.broker_name

                    match broker_name:
                        case Brokers.BrokerNames.DHAN:
                            dhan = dhanhq(client_id, user.access_token)
                            response = dhan.place_order(
                                security_id=security_id,
                                exchange_segment=exchange_segment,
                                transaction_type=dhan.SELL,
                                quantity=quantity,
                                order_type=dhan.MARKET,
                                price=0,  # Required even for MARKET orders
                                product_type=product_type,
                                validity='DAY',
                                disclosed_quantity=0,
                                trigger_price=0,
                                after_market_order=False,
                                amo_time='OPEN',
                                tag='EXIT_ORDER'
                            )
                            print("*"*100)
                            print("Exit position Response::::::::::::::::::::")
                            print(response)
                            print("*"*100)
                            if response.get("status") == "success" or response.get("s") == "ok":
                                results.append({"client_id": client_id, "status": "Exit order placed successfully"})
                            else:
                                results.append({"client_id": client_id, "error": response})
                        
                        case Brokers.BrokerNames.FYERS:
                            APP_ID = user.get("client_id")
                            APP_TYPE = user.get("broker_credentials", {}).get("app_type") 
                            client_id = f'{APP_ID}-{APP_TYPE}' if APP_ID and APP_TYPE else None
                            access_token = user.get("access_token")

                            fyers = fyersModel.FyersModel(client_id=client_id, token=access_token, is_async=False, log_path="")
                            data = {
                            "symbol": symbol,
                            "qty": int(quantity),
                            "type": 2,
                            "side": -1,  # -1 indicates a sell order
                            "productType": product_type,
                            "limitPrice": 0,
                            "stopPrice": 0,
                            "validity": "DAY",
                            "disclosedQty": 0,
                            "offlineOrder": False,
                            "orderTag": "tag1",
                            }  
                            response = fyers.place_order(data=data)
                            print("*"*100)
                            print("Exit position Response::::::::::::::::::::")
                            print(response)
                            print("*"*100)
                            if response.get("s") == "ok":
                                 results.append({"client_id": client_id, "status": "Exit order placed successfully"})
                            else:
                                results.append({"client_id": client_id, "error": response})
                                
                        case Brokers.BrokerNames.ANGELONE:
                            client_id = user.get("client_id")
                            api_key = user.get("broker_credentials").get("api_key")
                            totp_key = user.get("broker_credentials").get("totp_key")
                            password = user.get("broker_credentials").get("password")

                            totp = pyotp.TOTP(totp_key).now()
                            smartApi = SmartConnect(api_key)
                            smartApi.generateSession(client_id, password, totp)  
                            
                            orderparams = {
                                "variety": "NORMAL",
                                "tradingsymbol": symbol,
                                "symboltoken":security_id,
                                "transactiontype": "SELL",
                                "exchange":exchange_segment,
                                "ordertype": "MARKET",
                                "producttype": product_type,
                                "duration": "DAY",
                                "price": 0,
                                "squareoff": "0",
                                "stoploss": "0",
                                "quantity": int(quantity)
                            }   

                            response = smartApi.placeOrderFullResponse(orderparams)
                            print("*"*100)
                            print("Exit position Response::::::::::::::::::::")
                            print(response)
                            print("*"*100)
                            if response.get("message") == "SUCCESS":
                                results.append({"client_id": client_id, "status": "Exit order placed successfully"})
                            else:
                                results.append({"client_id": client_id, "error": response})
                                
                        case _:
                            results.append({"client_id": client_id, "error": "Unsupported broker"})
                            continue

                    # if response.get("status") == "success" or response.get("s") == "ok":
                    #     results.append({"client_id": client_id, "status": "Exit order placed successfully"})
                    # else:
                    #     results.append({"client_id": client_id, "error": response})

                except Exception as e:
                    results.append({"client_id": order.get("client_id", "Unknown"), "error": str(e)})
            return ok_response(data=results, message="Successfully exit orders for all given users.")

        except Exception as e:
            return error_response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, message="Internal Server Error", error_details=str(e))


class CancelDhanOrdersView(APIView):
    def post(self, request):
        orders = request.data.get("orders", [])
        if not orders:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="No orders provided", error_details="No orders provided")
        
        cancel_results = []

        for data in orders:
            client_id = data.get("client_id")
            order_id = data.get("order_id")

            if not client_id or not order_id:
                cancel_results.append({
                    "client_id": client_id,
                    "order_id": order_id,
                    "status": "failed",
                    "message": "Missing client_id or order_id"
                })
                continue

            try:
                # Fetch user credentials from DB
                user = UserDematAccount.objects.get(client_id=client_id)
                dhan = dhanhq(client_id, user.access_token)

                # Cancel the order using dhanhq lib
                response = dhan.cancel_order(order_id)

                if response.get("status") == "success":
                    cancel_results.append({
                        "client_id": client_id,
                        "order_id": order_id,
                        "status": "success",
                        "message": response.get("remarks", "Order canceled")
                    })
                else:
                    cancel_results.append({
                        "client_id": client_id,
                        "order_id": order_id,
                        "status": "failed",
                        "message": response.get("message", "Cancel failed")
                    })

            except UserDematAccount.DoesNotExist:
                cancel_results.append({
                    "client_id": client_id,
                    "order_id": order_id,
                    "status": "failed",
                    "message": "Client not found"
                })
            except Exception as e:
                cancel_results.append({
                    "client_id": client_id,
                    "order_id": order_id,
                    "status": "failed",
                    "message": str(e)
                })
        
        return ok_response(data=cancel_results, message="Successfully cancel pending orders for all given users.") 
    
    
# Cancel Pending Orders
class CancelPendingOrdersView(APIView):
    def post(self, request):
        orders = request.data.get("orders", [])
        if not orders:
            return error_response(status_code=status.HTTP_400_BAD_REQUEST, message="No orders provided", error_details="No orders provided")
        
        cancel_results = []

        for data in orders:
            client_id = data.get("client_id")
            order_id = data.get("order_id")

            if not client_id or not order_id:
                cancel_results.append({
                    "client_id": client_id,
                    "order_id": order_id,
                    "status": "failed",
                    "message": "Missing client_id or order_id"
                })
                continue

            try:
                
                # Fetch user credentials from DB
                user = UserDematAccount.objects.get(client_id=client_id)
                
                if user.broker.broker_name == Brokers.BrokerNames.FYERS:
                    APP_ID = client_id
                    access_token = user.access_token
                    APP_TYPE = user.broker_credentials.get("app_type")

                    client_id = f'{APP_ID}-{APP_TYPE}'
                    
                    # Initialize the FyersModel instance with your client_id, access_token, and enable async mode
                    fyers = fyersModel.FyersModel(client_id=client_id, is_async=False, token=access_token, log_path="")
                    response = fyers.cancel_order({"id": order_id})
                    if response.get("s") == "ok":
                        cancel_results.append({
                            "client_id": client_id,
                            "order_id": order_id,
                            "status": "success",
                            "message": response.get("message", "Order canceled")
                        })
                    else:
                        cancel_results.append({
                            "client_id": client_id,
                            "order_id": order_id,
                            "status": "failed",
                            "message": response.get("message", "Cancel failed")
                        })
                elif user.broker.broker_name == Brokers.BrokerNames.DHAN:
                    dhan = dhanhq(client_id, user.access_token)
                
                    # Cancel the order using dhanhq lib
                    response = dhan.cancel_order(order_id)

                    if response.get("status") == "success":
                        cancel_results.append({
                            "client_id": client_id,
                            "order_id": order_id,
                            "status": "success",
                            "message": "Order canceled"
                        })
                    else:
                        cancel_results.append({
                            "client_id": client_id,
                            "order_id": order_id,
                            "status": "failed",
                            "message": response.get("message", "Cancel failed")
                        })
                elif  user.broker.broker_name == Brokers.BrokerNames.ANGELONE:
                    client_code = client_id
                    access_token = user.access_token
                    api_key = user.broker_credentials.get("api_key")
                    password = user.broker_credentials.get("password")
                    totp_secret = user.broker_credentials.get("totp_key")

                    smartApi = SmartConnect(api_key)
                    totp = pyotp.TOTP(totp_secret).now()
                    data = smartApi.generateSession(client_code, password, totp)

                    if not data['status']:
                        continue

                    refreshToken = data['data']['refreshToken']
                    smartApi.generateToken(refreshToken)
                    response = smartApi.cancelOrder(order_id,"NORMAL")  
                     
                    if response.get("status") == True:
                        cancel_results.append({
                            "client_id": client_id,
                            "order_id": order_id,
                            "status": "success",
                            "message": "Order canceled"
                        })
                    else:
                        cancel_results.append({
                            "client_id": client_id,
                            "order_id": order_id,
                            "status": "failed",
                            "message": "Cancel failed"
                        }) 
                else:
                    pass            

            except UserDematAccount.DoesNotExist:
                cancel_results.append({
                    "client_id": client_id,
                    "order_id": order_id,
                    "status": "failed",
                    "message": "Client not found"
                })
            except Exception as e:
                cancel_results.append({
                    "client_id": client_id,
                    "order_id": order_id,
                    "status": "failed",
                    "message": str(e)
                })
        
        return ok_response(data=cancel_results, message="Successfully cancel pending orders for all given users.")     
    