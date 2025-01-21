from celery import shared_task
from s2trade.apps.strategy.models import Orders, MultiOrdersLogs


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
