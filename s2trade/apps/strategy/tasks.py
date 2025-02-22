from celery import shared_task
from s2trade.apps.strategy.models import Orders, MultiOrdersLogs, BrokerOrderLogs,ClientOrders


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