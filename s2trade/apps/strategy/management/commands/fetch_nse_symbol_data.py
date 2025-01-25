# myapp/management/commands/fetch_symbol_data.py
import requests
from django.core.management.base import BaseCommand
from s2trade.apps.strategy.models import SymbolData

class Command(BaseCommand):
    help = 'Fetch symbol data from the API and store in the database'

    def handle(self, *args, **kwargs):
        url = "https://public.fyers.in/sym_details/NSE_FO_sym_master.json"
        response = requests.get(url)
        
        if response.status_code == 200:
            data = response.json()
            # self.stdout.write(self.style.SUCCESS(f"Received data"))

            # List of indices you want to extract
            indices = ["NIFTY", "BANKNIFTY", "MIDCPNIFTY"]

            # Iterate over all the top-level keys (such as 'NSE:NIFTY2512318350CE')
            for key, value in data.items():
                ex_symbol = value.get('exSymbol')
                ex_sym_name = value.get('exSymName')
                strike_price = value.get('strikePrice')

                # Filter to only process NIFTY, BANKNIFTY, MIDCPNIFTY symbols
                if ex_symbol in indices:
                    if ex_symbol and ex_sym_name:
                        # Use update_or_create to either update existing record or create a new one
                        symbol, created = SymbolData.objects.update_or_create(
                            ex_symbol=ex_symbol,
                            ex_sym_name=ex_sym_name,
                            strike_price=strike_price,

                            defaults={
                                'ex_symbol': ex_symbol,
                                'ex_sym_name': ex_sym_name,
                                'strike_price': strike_price,
                            }
                        )

                        # Provide feedback on whether the object was created or updated
                        if created:
                            self.stdout.write(self.style.SUCCESS(f"Created {ex_symbol} - {ex_sym_name}"))
                        else:
                            self.stdout.write(self.style.SUCCESS(f"Updated {ex_symbol} - {ex_sym_name}"))
                    else:
                        self.stdout.write(self.style.WARNING(f"Missing exSymbol or exSymName for {key}"))

        else:
            self.stdout.write(self.style.ERROR(f"Failed to fetch data. Status code: {response.status_code}"))
