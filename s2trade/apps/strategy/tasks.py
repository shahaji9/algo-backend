from celery import shared_task
from s2trade.apps.broker.models import UserDematAccount, UserDematAccountLog
from s2trade.apps.strategy.models import (
    Orders, 
    MultiOrdersLogs, 
    BrokerOrderLogs, 
    ClientOrders, 
    CopyTradingrOrderLogs, 
    CopyTradingrCancelOrderLogs
)

@shared_task
def orders_logs(signal, symbol, quantity, live_ltp, when_called, order_data):
    order = Orders.objects.create(
        signal = signal,
        symbol = symbol,
        quantity = quantity,
        live_ltp = live_ltp,
        when_called = when_called,
        order_data = order_data
    )
    order.save()

    
@shared_task
def client_orders_logs(client_id,signal, symbol, quantity, live_ltp, when_called, order_data):
    order = ClientOrders.objects.create(
        client_id = client_id,
        signal = signal,
        symbol = symbol,
        quantity = quantity,
        live_ltp = live_ltp,
        when_called = when_called,
        order_data = order_data
    )
    order.save()


# multi_orders_logs
@shared_task
def multi_orders_logs(signal, symbol, quantity, live_ltp, when_called, order_data):

    order = MultiOrdersLogs.objects.create(
        signal = signal,
        symbol = symbol,
        quantity = quantity,
        live_ltp = live_ltp,
        when_called = when_called,
        order_data = order_data
    )
    order.save()


# broker_orders_logs
@shared_task
def broker_orders_logs(order_id, broker, client_id, message, order_type, symbol, order_qty, live_ltp, when_called, to_dict):

    order = BrokerOrderLogs.objects.create(
        order_id = order_id,
        broker = broker,
        client_id = client_id,
        message = message,
        order_type = order_type,
        symbol = symbol,
        order_qty = order_qty,
        live_ltp = live_ltp,
        when_called = when_called,
        order_data = to_dict
    )
    order.save()

@shared_task
def log_demat_account_creation(user_id, account_id,status):
    """
    Logs the creation of a User Demat Account asynchronously.
    """
    try:
        print("Log for demat account")
        account = UserDematAccount.objects.get(id=account_id)
        print(account)
        userdemataccountlog = UserDematAccountLog.objects.create(
            status=status,
            user_id=user_id,
            full_name =account.full_name,
            broker=account.broker,
            client_id=account.client_id,
            fund=account.fund,
            used_percentage=account.used_percentage,
            access_token=account.access_token,
            broker_credentials=account.broker_credentials,
            strategies=account.strategies,
            token_valid=account.token_valid,
            is_logged_in=account.is_logged_in,
            is_master=account.is_master,
            trading_disabled=account.trading_disabled,
            is_url_activated=account.is_url_activated,
            token_added_date=account.token_added_date,
            token_expiry_date=account.token_expiry_date,
        )
        userdemataccountlog.save()
    except UserDematAccount.DoesNotExist:
        print(f"UserDematAccount with ID {account_id} not found.")    



# broker_orders_logs
@shared_task
def copy_trading_logs(order_id, broker, client_id, message, order_type, symbol, order_qty, live_ltp, when_called, to_dict):

    order = CopyTradingrOrderLogs.objects.create(
        order_id = order_id,
        broker = broker,
        client_id = client_id,
        message = message,
        order_type = order_type,
        symbol = symbol,
        order_qty = order_qty,
        live_ltp = live_ltp,
        when_called = when_called,
        order_data = to_dict
    )
    order.save()


# OrderCnacel logs
@shared_task
def cancel_order_logs(order_id, broker, client_id, message):

    order = CopyTradingrCancelOrderLogs.objects.create(
        order_id = order_id,
        broker = broker,
        client_id = client_id,
        message = message
    )
    order.save()    