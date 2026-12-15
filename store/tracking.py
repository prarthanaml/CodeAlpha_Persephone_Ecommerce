"""Timezone-aware calendar-day order tracking for PERSEPHONE.

This is simulated tracking: it advances demo statuses from the order date and
customer timezone. It is not connected to a courier service.
"""
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from datetime import timedelta

from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from .models import Notification, Order

TRACKING_MILESTONES = (
    (0, 'Pending'),
    (1, 'Confirmed'),
    (2, 'Shipped'),
    (4, 'Out for Delivery'),
    (5, 'Delivered'),
)

STATUS_MESSAGES = {
    'Confirmed': (
        'Order confirmed',
        'has been confirmed and is being prepared.',
    ),
    'Shipped': (
        'Your order has shipped',
        'is on its way.',
    ),
    'Out for Delivery': (
        'Out for delivery',
        'is out for delivery.',
    ),
    'Delivered': (
        'Order delivered',
        'has been marked as delivered.',
    ),
}


def get_order_timezone(order):
    """Return the saved IANA timezone, falling back safely to Django's zone."""
    zone_name = getattr(order, 'customer_timezone', None) or timezone.get_default_timezone_name()
    try:
        return ZoneInfo(zone_name)
    except (ZoneInfoNotFoundError, ValueError, TypeError):
        return timezone.get_default_timezone()


def get_order_local_date(order, instant=None):
    """Get an instant's calendar date in the timezone saved on this order."""
    instant = instant or timezone.now()
    return timezone.localtime(instant, get_order_timezone(order)).date()


def get_order_day_number(order, instant=None):
    """Number of local calendar-date boundaries since the order was placed."""
    order_date = get_order_local_date(order, order.created_at)
    current_date = get_order_local_date(order, instant)
    return max((current_date - order_date).days, 0)


def get_target_order_status(order, instant=None):
    """Return the status due on this order's local calendar day."""
    if order.status == 'Cancelled':
        return 'Cancelled'

    day_number = get_order_day_number(order, instant)
    target = 'Pending'
    for day_offset, status in TRACKING_MILESTONES:
        if day_number >= day_offset:
            target = status
    return target


def get_order_tracking_status(order):
    """Return the calendar-based status expected now without saving it."""
    if order.status == 'Cancelled':
        return 'Cancelled'
    # Never downgrade a manually advanced status.
    statuses = [status for _, status in TRACKING_MILESTONES]
    target = get_target_order_status(order)
    if order.status in statuses and statuses.index(order.status) > statuses.index(target):
        return order.status
    return target


def get_order_delivery_date(order):
    """Estimated delivery date: five local calendar days after order date."""
    return get_order_local_date(order, order.created_at) + timedelta(days=5)


def _create_status_notification(order, status):
    if not order.user_id or status not in STATUS_MESSAGES:
        return

    title, message_suffix = STATUS_MESSAGES[status]
    event_key = f"order-{order.id}-status-{status.lower().replace(' ', '-')}"
    Notification.objects.get_or_create(
        user_id=order.user_id,
        event_key=event_key,
        defaults={
            'order': order,
            'title': title,
            'message': f"Your PERSEPHONE order #{order.id} {message_suffix}",
            'url': reverse('order_detail', kwargs={'order_id': order.id}),
        },
    )


def sync_order_tracking_status(order):
    """Persist due status changes and create one notification per milestone.

    If the scheduled task was offline for multiple days, all milestones reached
    since the stored status are recorded once, in chronological order.
    """
    with transaction.atomic():
        locked = Order.objects.select_for_update().get(pk=order.pk)
        if locked.status == 'Cancelled':
            order.status = locked.status
            return order

        statuses = [status for _, status in TRACKING_MILESTONES]
        target = get_target_order_status(locked)
        current = locked.status if locked.status in statuses else 'Pending'

        # Keep manually advanced states; otherwise catch up through each due step.
        start_index = statuses.index(current)
        target_index = statuses.index(target)
        if target_index > start_index:
            for next_status in statuses[start_index + 1:target_index + 1]:
                locked.status = next_status
                locked.save(update_fields=['status'])
                _create_status_notification(locked, next_status)

        delivery_date = get_order_delivery_date(locked)
        if locked.estimated_delivery_date != delivery_date:
            locked.estimated_delivery_date = delivery_date
            locked.save(update_fields=['estimated_delivery_date'])

        order.status = locked.status
        order.estimated_delivery_date = locked.estimated_delivery_date
        return order
