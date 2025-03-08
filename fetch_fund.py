import os
import time
import django

# Import third-party modules first
from fyers_apiv3 import fyersModel
from SmartApi import SmartConnect 
import pyotp
from dhanhq import dhanhq

# Now set up Django settings and environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 's2trade.settings')
django.setup()

# Finally, import your Django models
from s2trade.apps.broker.models import UserDematAccount, Brokers


class FetchFundExecution:
    def __init__(self):
        self.funds = []

    def fetch_funds_for_user(self, users):
        """Process each user's fund fetching logic."""
        try:
            for user in users:

                if user.broker.broker_name == Brokers.BrokerNames.ANGELONE:
                    client_id = user.client_id
                    api_key = user.broker_credentials.get("api_key")
                    totp_key = user.broker_credentials.get("totp_key")
                    password = user.broker_credentials.get("password")

                    totp = pyotp.TOTP(totp_key).now()

                    smartApi = SmartConnect(api_key)
                    smartApi.generateSession(client_id, password, totp)

                    response = smartApi.rmsLimit()

                    net_balance = response['data']['net']
                    user.fund = net_balance
                    user.save()

                    self.funds.append({'broker': user.broker.broker_name, 'user': user.full_name, 'fund': net_balance})

                elif user.broker.broker_name == Brokers.BrokerNames.DHAN:
                    client_id = user.client_id
                    access_token = user.access_token

                    dhan = dhanhq(client_id, access_token)

                    response = dhan.get_fund_limits()

                    available_balance = response['data']['availabelBalance']
                    user.fund = available_balance
                    user.save()

                    self.funds.append({'broker': user.broker.broker_name, 'user': user.full_name, 'fund': available_balance})

                elif user.broker.broker_name == Brokers.BrokerNames.FYERS:
                    client_id = user.client_id + "-100"
                    access_token = user.access_token

                    fyers = fyersModel.FyersModel(client_id=client_id, is_async=False, token=access_token, log_path="")

                    response = fyers.funds()

                    total_balance_equity = response['fund_limit'][0].get('equityAmount')

                    user.fund = total_balance_equity
                    user.save()

                    self.funds.append({'broker': user.broker.broker_name, 'user': user.full_name, 'fund': total_balance_equity})

            print("*"*100)
            print(self.funds)
            print("*"*100)
            self.funds = []
        except Exception as e:
            print(f"Error processing {user.full_name}: {str(e)}")

    def main(self):
        """Main function to run the fund fetching process in a loop."""
        while True:
            try:
                # Fetch all active users
                users = UserDematAccount.objects.filter(is_active=True).all()

                self.fetch_funds_for_user(users)

                # time.sleep(300) 
                time.sleep(10) 

            except Exception as e:
                print(e)
                pass    

# Main execution point
if __name__ == "__main__":
    main_execution = FetchFundExecution()
    main_execution.main()