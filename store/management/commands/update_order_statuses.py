from django.core.management.base import BaseCommand
from django.db.models import Q

from store.models import Order
from store.tracking import sync_order_tracking_status


class Command(BaseCommand):
    help = 'Advance PERSEPHONE demo order statuses using each order timezone.'

    def handle(self, *args, **options):
        orders = Order.objects.exclude(status='Cancelled').filter(
            Q(status='Pending')
            | Q(status='Confirmed')
            | Q(status='Shipped')
            | Q(status='Out for Delivery')
            | Q(status='Delivered')
        ).order_by('created_at')

        updated = 0
        for order in orders.iterator():
            previous_status = order.status
            order = sync_order_tracking_status(order)
            if order.status != previous_status:
                updated += 1
                self.stdout.write(
                    f'Order #{order.pk}: {previous_status} -> {order.status}'
                )

        self.stdout.write(self.style.SUCCESS(
            f'Order status check complete. {updated} order(s) advanced.'
        ))
