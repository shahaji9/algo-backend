import pyotp
from logzero import logger
from SmartApi import SmartConnect

class SmartAPIClient:
    def __init__(self, api_key, username, pwd, token, correlation_id):
        self.api_key = api_key
        self.username = username
        self.pwd = pwd
        self.token = token
        self.correlation_id = correlation_id
        self.smartApi = SmartConnect(api_key)
        self.auth_token = None
        self.refresh_token = None
        self.feed_token = None

    def generate_totp(self):
        try:
            totp = pyotp.TOTP(self.token).now()
            return totp
        except Exception as e:
            logger.error("Invalid Token: The provided token is not valid.")
            raise e

    def generate_session(self):
        totp = self.generate_totp()
        data = self.smartApi.generateSession(self.username, self.pwd, totp)
        if data['status'] == False:
            logger.error(data)
            return False
        else:
            self.auth_token = data['data']['jwtToken']
            self.refresh_token = data['data']['refreshToken']
            return True

    def place_buy_order(self, orderparams):
        try:
            orderparams['transactiontype'] = "BUY"  # Set to BUY
            orderid = self.smartApi.placeOrder(orderparams)
            logger.info(f"PlaceBuyOrder : {orderid}")
            response = self.smartApi.placeOrderFullResponse(orderparams)
            logger.info(f"PlaceBuyOrder Response : {response}")
        except Exception as e:
            logger.exception(f"Buy order placement failed: {e}")

    def place_sell_order(self, orderparams):
        try:
            orderparams['transactiontype'] = "SELL"  # Set to SELL
            orderid = self.smartApi.placeOrder(orderparams)
            logger.info(f"PlaceSellOrder : {orderid}")
            response = self.smartApi.placeOrderFullResponse(orderparams)
            logger.info(f"PlaceSellOrder Response : {response}")
        except Exception as e:
            logger.exception(f"Sell order placement failed: {e}")
