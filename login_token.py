# Standard library imports
import os
import jwt
import json
import time
import hashlib
import webbrowser
from urllib.parse import urlparse, parse_qs

# Third-party imports
import requests
import pyotp
import django
import logging
from datetime import datetime
from fyers_apiv3 import fyersModel

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')

# Initialize Django
django.setup()

# Django app imports
from s2trade.apps.broker.models import UserDematAccount

# Set up logging to a file
LOG_FILE_PATH = 'login_errors.log'


logging.basicConfig(
    filename=LOG_FILE_PATH,
    level=logging.INFO, 
    format='%(asctime)s - %(levelname)s - %(message)s',
)

BASE_URL = "https://api-t2.fyers.in/vagator/v2"
BASE_URL_2 = "https://api.fyers.in/api/v2"
URL_SEND_LOGIN_OTP = BASE_URL + "/send_login_otp"
URL_VERIFY_TOTP = BASE_URL + "/verify_otp"
URL_VERIFY_PIN = BASE_URL + "/verify_pin"
URL_TOKEN = BASE_URL_2 + "/token"
SUCCESS = 1
ERROR = -1

# ANSI escape codes for colors
RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"

from s2trade.apps.broker.models import UserDematAccount, Brokers


def check_jwt_expiration(token):
    try:
        decoded_token = jwt.decode(token, options={"verify_signature": False})
        exp_timestamp = decoded_token.get('exp')
        if exp_timestamp and time.time() < exp_timestamp:
            return 200, "Token is valid."  # Return 200 for valid token
        return 403, "Token has expired or no expiration found."  # Return 407 for invalid/expired token
    except jwt.InvalidTokenError:
        return 403, "Invalid token."  # Return 407 for invalid token


def send_login_otp(fy_id, app_id):
    try:
        result_string = requests.post(url=URL_SEND_LOGIN_OTP, json={"fy_id": fy_id, "app_id": app_id})
        if result_string.status_code != 200:
            raise Exception(f"Error in send_login_otp: {result_string.text}")
        result = json.loads(result_string.text)
        request_key = result["request_key"]
        return SUCCESS, request_key
    except Exception as e:
        logging.error(f"Error in send_login_otp: {str(e)}")
        return ERROR, str(e)

def verify_totp(request_key, totp):
    try:
        result_string = requests.post(url=URL_VERIFY_TOTP, json={"request_key": request_key, "otp": totp})
        if result_string.status_code != 200:
            raise Exception(f"Error in verify_totp: {result_string.text}")
        result = json.loads(result_string.text)
        request_key = result["request_key"]
        return SUCCESS, request_key
    except Exception as e:
        logging.error(f"Error in verify_totp: {str(e)}")
        return ERROR, str(e)

# Function to generate SHA-256 hash of api_id + app_secret
def generate_app_id_hash(api_id, app_secret):
    """
    This function generates SHA-256 hash of the string api_id:app_secret
    and returns the result.
    """
    input_string = f"{api_id}:{app_secret}"  # Concatenate api_id and app_secret with a colon in between
    return hashlib.sha256(input_string.encode()).hexdigest()  # Generate and return the SHA-256 hash

# The URL to send the POST request to
url = 'https://api-t1.fyers.in/api/v3/validate-refresh-token'

# Headers specifying that the request body is in JSON format
headers = {
    'Content-Type': 'application/json'
}

# Get all users from the database (assuming UserAccount model exists)
users = UserDematAccount.objects.filter(is_active=True, broker__broker_name=Brokers.BrokerNames.FYERS).all()

for user in users:
    print("*"*100)
    print("user:::::::::::::")
    print(user)
    app_secret = user.broker_credentials.get("secret_id")
    app_type = user.broker_credentials.get("app_type")
    pin = user.broker_credentials.get("pin")

    api_id = f"{user.client_id}-{app_type}"
    app_secret = app_secret
    refresh_token = user.refresh_token
    access_token = user.access_token

    # status_code, message = check_jwt_expiration(refresh_token)
    # print("message::::",message)
    # if status_code == 200:
        
    #     status_code, message = check_jwt_expiration(access_token)
   
    #     if status_code == 403:
    #         # Generate appIdHash using SHA-256
    #         appIdHash = generate_app_id_hash(api_id, app_secret)
    #         logging.info(f"Generated appIdHash for user {user.id}: {appIdHash}")  # Log the success message

    #         # Data to be sent in the request body for each user
    #         data = {
    #             "grant_type": "refresh_token",
    #             "appIdHash": appIdHash, 
    #             "refresh_token": refresh_token,  
    #             "pin": pin 
    #         }
            
    #         # Send the POST request
    #         response = requests.post(url, headers=headers, data=json.dumps(data))
    #         print("response:::")
    #         print(response)

    #         # Check if the request was successful
    #         if response.status_code == 200:
    #             response_data = response.json()
    #             logging.info(f"Successfully logged in user {user.id} with Access Token")
    #             print(f"{GREEN}{user.full_name } Succefully login user with Access Token")

    #             user.access_token = response_data.get("access_token")
    #             user.is_logged_in = True
    #             user.save()
    #         else:
    #             error_message = f"Access token not fetched for user {user.id}. Response: {response.text}"
    #             logging.error(error_message)
    #             print(f'{RED} Access token not fetched.')
    #             pass
    #     else:
    #         error_message = f"{user.full_name } Access token not expire."
    #         logging.info(error_message)
    #         print(f'{YELLOW} {user.full_name } Access token not expire.')        
    # else:
    try:
        client_id = user.client_id
        # Assuming UserDematAccount is a model or ORM entity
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

        session = fyersModel.SessionModel(client_id=client_id, secret_key=SECRET_KEY, redirect_uri=REDIRECT_URI, response_type='code', grant_type='authorization_code')
        
        url_to_activate = session.generate_authcode()
        if not bk.is_url_activated:
            webbrowser.open(url_to_activate)
            bk.is_url_activated = True
            bk.save()
            time.sleep(10)

        print(f'{GREEN}URL to activate APP: {url_to_activate}')
        logging.info(f"URL to activate APP: {url_to_activate}")
        
        # Step 1: Retrieve request_key from send_login_otp API
        send_otp_result = send_login_otp(fy_id=FY_ID, app_id=APP_ID_TYPE)
        if send_otp_result[0] != SUCCESS:
            error_message = f"send_login_otp failure: {send_otp_result[1]}"
            logging.error(error_message)
            raise Exception(f"{RED} send_login_otp failure: {send_otp_result[1]}")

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
            error_message = f"PIN verification failed: {res_pin}"
            logging.error(error_message)
            raise Exception(f"{RED} PIN verification failed: {res_pin}")

        ses.headers.update({
            'authorization': f"Bearer {res_pin['data']['access_token']}"
        })
        
        authParam = {
            "fyers_id": FY_ID,
            "app_id": APP_ID,
            "redirect_uri": REDIRECT_URI,
            "appType": APP_TYPE,
            "code_challenge": "",
            "state": "None",
            "scope": "",
            "nonce": "",
            "response_type": "code",
            "create_cookie": True
        }

        # authres = ses.post('https://api.fyers.in/api/v2/token', json=authParam).json()
        authres = ses.post('https://api-t1.fyers.in/api/v3/token', json=authParam).json()

        if 'Url' not in authres:
            error_message = f"Authorization failed: {authParam}"
            logging.error(error_message)
            raise Exception(f"{RED} Authorization failed: {authParam}")
        
        url = authres['Url']
        parsed = urlparse(url)
        auth_code = parse_qs(parsed.query)['auth_code'][0]
        session.set_token(auth_code)

        # Generate token and store the access token
        result = session.generate_token()
        user_access_token = result.get("access_token", None)
        user_refresh_token = result.get("refresh_token", None)
        
        # You can return success or handle it here as needed
        user.access_token = user_access_token
        user.refresh_token = user_refresh_token
        user.is_logged_in = True
        expiry = datetime.now().replace(hour=23, minute=59, second=59, microsecond=0)
        print("Date time:::::::::::::",datetime.now().strftime("%Y-%m-%dT%H:%M:%S"))        
        user.token_added_date = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
        user.token_expiry_date = expiry.strftime("%Y-%m-%dT%H:%M:%S")
        user.save()
        logging.info(f"Successfully logged in user {user.id} with Access and Refresh Tokens.")  # Log success
        print(f'{GREEN} {user.full_name } Succefully login user with Access and Refresh Token.')

    except Exception as e:
        error_message = f"Error while logging in user {user.id}: {str(e)}"
        logging.error(error_message)
        print(f'{RED}{str(e)}')