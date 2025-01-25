import pytest
from unittest.mock import patch,MagicMock
from s2trade.apps.strategy.models import Strategy
from s2trade.apps.broker.models import IndicesMaster
from django.contrib.auth import get_user_model  # to get the User model

from read_symbol_buy_sell import buy, book_50, full_exit, stop_loss

@pytest.mark.django_db
@patch("read_symbol_buy_sell.place_buy_orders")
@patch("read_symbol_buy_sell.orders_logs")
def test_trading_strategy(mock_orders_logs, mock_place_buy_orders):
    user = get_user_model().objects.create_user(
        password='testpassword',
        email='test@gmail.com'
    )
    indice = IndicesMaster.objects.create(
        symbol="NIFTY",
        lot=1,
        freeze_qty=1800,  # example field
        lot_size=75,      # example field
        created_by=user,  # Assign the User object here
        updated_by_id=user.id,  # Assign the User object here
    )

    # Create Strategy object with given data
    strategy = Strategy.objects.create(
        indice=indice,
        symbol="NSE:NIFTY2512323000CE",
        signal="BUY",
        order_type="LIMIT",
        derivative_type="OPTION",
        entry=150.00,
        sl_first=100.00,
        target=400.00,
        sl_second=150.00,
        full_exit=400.00,
        book_50=250.00,
        buy_status=False,
        book_50_status=False,
        current_sl_status=False,
        full_exit_status=False,
        current_quantity=300,
        quantity=300,
        freeze_qty=1800,
        lot_size=75,
        capital=50000,
        is_active=True
    )

    # Test Buy Signal
    buy(
        signal="BUY",
        symbol="NSE:NIFTY2512323000CE",
        current_quantity=300,
        strategy=strategy,
        live_ltp=150,
        _lot_size=75,
        derivative_type="OPTION",
        freeze_qty=1800,
    )

    # Assert Buy Status is updated
    assert strategy.buy_status is True

    # Check that buy order is placed correctly
    mock_place_buy_orders.assert_called_once_with(
        "NSE:NIFTY2512323000CE", 300, "LIMIT", 150.00, 0.0, 1800, "buy", strategy.to_dict()
    )

    # Assert that orders_log was called
    mock_orders_logs.delay.assert_called_once()

    # Test Book 50 Scenario (Sell 50% of quantity)
    book_50(
        signal="SELL",
        symbol="NSE:NIFTY2512323000CE",
        current_quantity=300,
        strategy=strategy,
        live_ltp=250,
        derivative_type="OPTION",
        lot_size=75,
        freeze_qty=900,
    )

    # Assert Book 50 status is updated
    assert strategy.book_50_status is True

    # Check that sell order is placed for 50% of quantity (150 units)
    mock_place_buy_orders.assert_called_with(
        "NSE:NIFTY2512323000CE", 150, "MARKET", 250, 0.0, 900, "book_50", strategy.to_dict()
    )

# Mock the UserDematAccount to return a mock object
    # mock_user_demat_account = MagicMock()
    # mock_user_demat_account.client_id = "PRTTYUAD1I"
    # mock_user_demat_account.access_token = "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJhcGkuZnllcnMuaW4iLCJpYXQiOjE3Mzc2MTIzNDQsImV4cCI6MTczNzY3ODY0NCwibmJmIjoxNzM3NjEyMzQ0LCJhdWQiOlsieDowIiwieDoxIiwieDoyIiwiZDoxIiwiZDoyIiwieDoxIiwieDowIl0sInN1YiI6ImFjY2Vzc190b2tlbiIsImF0X2hhc2giOiJnQUFBQUFCbmtkdzRHM1JzNGRIV2pfcGstMm1PSm1xNmR1UjlwR0dqdkdsQlpDdkNBWkxsZW5PTDEyQmJmSEd6TEtfaEktQWhRQWxnZ1FpWTRZQ1JNN2lNX1ZtMjZqTlBHWEVQNHp3VnlTR2duOXl2OEZ5bUVtaz0iLCJkaXNwbGF5X25hbWUiOiJTSEFIQUpJIFNVUkVTSCBERVNITVVLSCIsIm9tcyI6IksxIiwiaHNtX2tleSI6IjA3YmNkYWUzZjg0YjUwMzQ3YzgzNjAwZjkxMDc5Y2EyNTg0Yzg0ZWQ0NDRkZTliMTNjYzE3YTRkIiwiaXNEZHBpRW5hYmxlZCI6bnVsbCwiaXNNdGZFbmFibGVkIjpudWxsLCJmeV9pZCI6IlhTNzg3OTkiLCJhcHBUeXBlIjoxMDAsInBvYV9mbGFnIjoiTiJ9.KwBALnX5nspfBdOiR96yirmaDzjiwVR9Dh9TehXfe6I"
    # mock_user_demat_account.broker_credentials = {"app_type": "100"}

    # with patch('s2trade.apps.broker.models.UserDematAccount.objects.filter') as mock_filter:
    #     mock_filter.return_value.first.return_value = mock_user_demat_account
        
    #     # Call your function
    #     full_exit(
    #         signal="BUY",
    #         symbol="NSE:NIFTY2512323000CE",
    #         current_quantity=150,
    #         strategy=strategy,
    #         live_ltp=400,
    #         derivative_type="OPTION",
    #         lot_size=75,
    #         freeze_qty=1800,
    #     )

    #     # Assert that the place_sell_orders function was called as expected
    #     mock_place_buy_orders.assert_called_once_with(
    #         "NSE:NIFTY2512323000CE", 150, "LIMIT", 400, 0.0, 1800, "full_exit", strategy.to_dict()
    #     )

    #     # Ensure no other calls are made
    #     assert mock_place_buy_orders.call_count == 1