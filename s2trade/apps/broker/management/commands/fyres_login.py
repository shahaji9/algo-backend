# myapp/management/commands/fetch_symbol_data.py
import json
import time
import pyotp
import requests

from urllib.parse import urlparse, parse_qs

from fyers_apiv3 import fyersModel
from django.core.management.base import BaseCommand
from s2trade.apps.broker.models import UserDematAccount

class Command(BaseCommand):
    help = 'Login multiple fyres account.'

    def handle(self, *args, **kwargs):
       
        BASE_URL = "https://api-t2.fyers.in/vagator/v2"
        BASE_URL_2 = "https://api.fyers.in/api/v2"
        URL_SEND_LOGIN_OTP = BASE_URL + "/send_login_otp"
        URL_VERIFY_TOTP = BASE_URL + "/verify_otp"
        URL_VERIFY_PIN = BASE_URL + "/verify_pin"
        URL_TOKEN = BASE_URL_2 + "/token"
        SUCCESS = 1
        ERROR = -1

        def send_login_otp(fy_id, app_id):
            try:
                result_string = requests.post(url=URL_SEND_LOGIN_OTP, json={"fy_id": fy_id, "app_id": app_id})
                if result_string.status_code != 200:
                    return [ERROR, result_string.text]
                result = json.loads(result_string.text)
                request_key = result["request_key"]
                return [SUCCESS, request_key]
            except Exception as e:
                return [ERROR, str(e)]

        def verify_totp(request_key, totp):
            try:
                result_string = requests.post(url=URL_VERIFY_TOTP, json={"request_key": request_key, "otp": totp})
                if result_string.status_code != 200:
                    return [ERROR, result_string.text]
                result = json.loads(result_string.text)
                request_key = result["request_key"]
                return [SUCCESS, request_key]
            except Exception as e:
                return [ERROR, str(e)]

        
        users = UserDematAccount.objects.filter(is_active=True).all()
        
        for user in users:

            try:
                
                bk = user

                APP_ID = user.client_id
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

                print(f'URL to activate APP: {url_to_activate}')
                
                # Step 1: Retrieve request_key from send_login_otp API
                send_otp_result = send_login_otp(fy_id=FY_ID, app_id=APP_ID_TYPE)
                if send_otp_result[0] != SUCCESS:
                    self.stdout.write(self.style.ERROR(f"Send login otp failure: {send_otp_result[1]}"))
                    pass


                # Step 2: Verify TOTP and get request_key from verify_otp API
                for _ in range(1, 3):
                    request_key = send_otp_result[1]
                    verify_totp_result = verify_totp(request_key=request_key, totp=pyotp.TOTP(TOTP_KEY).now())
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
                    self.stdout.write(self.style.ERROR(f"PIN verification failed: {res_pin} - {user.client_id}"))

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
                    self.stdout.write(self.style.ERROR(f"Authorization failed: {authParam}"))

                url = authres['Url']
                parsed = urlparse(url)
                auth_code = parse_qs(parsed.query)['auth_code'][0]
                session.set_token(auth_code)
                
                # Generate token and store the access token
                response = session.generate_token()
                access_token = response.get("access_token", None)

                if access_token:
                    bk.access_token = access_token
                    bk.is_logged_in = True
                    bk.save()  

                    self.stdout.write(self.style.SUCCESS(f"Access token stored successfully. {bk.client_id}"))
                else:
                    self.stdout.write(self.style.ERROR(f"Failed to retrieve access token: {access_token} - {client_id}"))
            except UserDematAccount.DoesNotExist:
                self.stdout.write(self.style.ERROR(f"UserDematAccount with the given client_id does not exist: {client_id}"))
                