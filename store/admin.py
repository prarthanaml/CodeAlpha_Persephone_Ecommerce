
from django.contrib import admin
from .models import (
    Product,
    SpecialEditionProduct,
    Order,
    OrderItem,
    CustomerProfile,
    CustomerAddress,
    Notification,
)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'category',
        'price',
        'stock',
        'is_new_arrival',
        'is_featured',
    )
    list_filter = ('category', 'is_new_arrival', 'is_featured')
    search_fields = ('name', 'description')
    exclude = ('is_special_edition',)

    def get_queryset(self, request):
        return super().get_queryset(request).filter(is_special_edition=False)


@admin.register(SpecialEditionProduct)
class SpecialEditionProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'stock')
    search_fields = ('name', 'description')
    fields = ('name', 'category', 'description', 'price', 'stock', 'image_url')

    def has_add_permission(self, request):
        return super().has_add_permission(request) and SpecialEditionProduct.objects.count() < 2

    def save_model(self, request, obj, form, change):
        obj.is_special_edition = True
        obj.is_featured = False
        obj.is_new_arrival = False
        super().save_model(request, obj, form, change)


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'customer_name',
        'email',
        'total_amount',
        'payment_method',
        'status',
        'estimated_delivery_date',
        'created_at',
    )

    list_filter = ('status', 'payment_method', 'created_at')
    search_fields = ('customer_name', 'email', 'phone')
    inlines = [OrderItemInline]
    readonly_fields = ('created_at',)


class CustomerAddressInline(admin.TabularInline):
    model = CustomerAddress
    extra = 0


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'created_at')
    search_fields = ('user__username', 'user__email', 'phone')
    inlines = [CustomerAddressInline]


@admin.register(CustomerAddress)
class CustomerAddressAdmin(admin.ModelAdmin):
    list_display = (
        'recipient_name',
        'label',
        'phone',
        'city',
        'state',
        'is_default',
    )

    list_filter = ('label', 'is_default', 'state')
    search_fields = ('recipient_name', 'phone', 'city', 'pincode')


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'order', 'is_read', 'created_at')
    list_filter = ('is_read', 'created_at')
    search_fields = ('title', 'message', 'user__email', 'user__username')
    readonly_fields = ('created_at',)
