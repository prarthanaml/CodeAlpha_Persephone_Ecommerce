
from django.conf import settings
from django.db import models


class Product(models.Model):

    CATEGORY_CHOICES = [
        ('Beauty', 'Beauty'),
        ('Fashion', 'Fashion'),
        ('Jewellery', 'Jewellery'),
        ('Accessories', 'Accessories'),
        ('Lifestyle', 'Lifestyle'),
        ('Home & Living', 'Home & Living'),
    ]

    name = models.CharField(max_length=200)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    image_url = models.URLField(blank=True)
    is_featured = models.BooleanField(default=False)
    is_new_arrival = models.BooleanField(default=False)
    is_special_edition = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        from django.core.exceptions import ValidationError

        super().clean()

        if self.is_special_edition and (self.is_featured or self.is_new_arrival):
            raise ValidationError(
                "Special Edition products cannot also be Featured or New Arrivals."
            )

        if self.is_featured and self.is_new_arrival:
            raise ValidationError(
                "A product cannot be both a New Arrival and a Featured product."
            )

        if self.category:
            other_products = Product.objects.exclude(pk=self.pk).filter(
                category=self.category
            )

            if self.is_new_arrival and other_products.filter(
                is_new_arrival=True
            ).exists():
                raise ValidationError({
                    "is_new_arrival": (
                        "Only one New Arrival can be selected per category."
                    )
                })

            if self.is_featured and other_products.filter(
                is_featured=True
            ).exists():
                raise ValidationError({
                    "is_featured": (
                        "Only one Featured product can be selected per category."
                    )
                })

    def __str__(self):
        return self.name


class SpecialEditionProductManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_special_edition=True)


class SpecialEditionProduct(Product):
    """Admin-managed exclusive products using the existing shopping system.

    This proxy model keeps Special Edition items separate in Django Admin while
    reusing Product IDs and the existing cart, wishlist, order and checkout flow.
    """
    objects = SpecialEditionProductManager()

    class Meta:
        proxy = True
        verbose_name = 'Special Edition Product'
        verbose_name_plural = 'Special Edition Products'

    def clean(self):
        from django.core.exceptions import ValidationError

        self.is_special_edition = True
        self.is_featured = False
        self.is_new_arrival = False
        super().clean()

        if SpecialEditionProduct.objects.exclude(pk=self.pk).count() >= 2:
            raise ValidationError(
                'PERSEPHONE can have only two Special Edition products.'
            )


class CustomerProfile(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='customer_profile'
    )

    phone = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.email or self.user.username


class CustomerAddress(models.Model):

    ADDRESS_LABEL_CHOICES = [
        ('Home', 'Home'),
        ('College', 'College'),
        ('Work', 'Work'),
        ('Other', 'Other'),
    ]

    profile = models.ForeignKey(
        CustomerProfile,
        on_delete=models.CASCADE,
        related_name='addresses'
    )

    label = models.CharField(
        max_length=20,
        choices=ADDRESS_LABEL_CHOICES,
        default='Home'
    )

    recipient_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)

    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True)

    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)

    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.label} - {self.recipient_name}"


class Order(models.Model):

    PAYMENT_CHOICES = [
        ('COD', 'Cash on Delivery'),
    ]

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Confirmed', 'Confirmed'),
        ('Shipped', 'Shipped'),
        ('Out for Delivery', 'Out for Delivery'),
        ('Delivered', 'Delivered'),
        ('Cancelled', 'Cancelled'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='orders'
    )

    customer_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=20)

    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)

    total_amount = models.DecimalField(max_digits=10, decimal_places=2)

    payment_method = models.CharField(
        max_length=10,
        choices=PAYMENT_CHOICES,
        default='COD'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending'
    )

    estimated_delivery_date = models.DateField(
        null=True,
        blank=True
    )

    # IANA timezone captured from the customer's browser when the order is placed.
    # Existing orders receive UTC as a safe migration fallback.
    customer_timezone = models.CharField(max_length=64, default='UTC')

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Order #{self.id} - {self.customer_name}"


class OrderItem(models.Model):

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items'
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT
    )

    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"


class WishlistItem(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='wishlist_items'
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='wishlisted_by'
    )

    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'product'],
                name='unique_user_wishlist_product'
            )
        ]
        ordering = ['-added_at']

    def __str__(self):
        return f"{self.user} - {self.product.name}"


class Notification(models.Model):
    """A persistent account notification for a customer."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    order = models.ForeignKey(
        Order,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notifications'
    )
    event_key = models.CharField(max_length=160)
    title = models.CharField(max_length=160)
    message = models.TextField()
    url = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'event_key'],
                name='unique_user_notification_event'
            )
        ]

    def __str__(self):
        return f"{self.title} - {self.user}"
