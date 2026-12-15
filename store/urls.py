
from django.urls import path, reverse_lazy
from django.contrib.auth import views as auth_views
from . import views


urlpatterns = [
    # Home
    path('', views.home, name='home'),

    # Exclusive Special Edition collection
    path('special-edition/', views.special_edition, name='special_edition'),

    # New Arrivals and category collections
    path('new-arrivals/', views.new_arrivals, name='new_arrivals'),
    path('collections/<slug:category_slug>/', views.category_collection, name='category_collection'),

    # Brand information and customer support
    path('about-us/', views.about_us, name='about_us'),
    path('contact/', views.contact, name='contact'),
    path('privacy-policy/', views.privacy_policy, name='privacy_policy'),
    path('terms-and-conditions/', views.terms_conditions, name='terms_conditions'),

    # Product search
    path('search/', views.search, name='search'),

    # Products
    path(
        'product/<int:product_id>/',
        views.product_detail,
        name='product_detail'
    ),


    # Wishlist
    path('wishlist/', views.wishlist, name='wishlist'),
    path(
        'wishlist/start/<int:product_id>/',
        views.begin_wishlist,
        name='begin_wishlist'
    ),
    path('wishlist/complete/', views.complete_wishlist, name='complete_wishlist'),
    path(
        'wishlist/add/<int:product_id>/',
        views.add_to_wishlist,
        name='add_to_wishlist'
    ),
    path(
        'wishlist/remove/<int:product_id>/',
        views.remove_from_wishlist,
        name='remove_from_wishlist'
    ),


    # Shopping bag
    path('add-to-cart/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/', views.cart, name='cart'),
    path('cart/update/<int:product_id>/', views.update_cart, name='update_cart'),
    path('cart/remove/<int:product_id>/', views.remove_from_cart, name='remove_from_cart'),

    # Checkout and orders
    path('checkout/', views.checkout, name='checkout'),
    path(
        'order-confirmation/<int:order_id>/',
        views.order_confirmation,
        name='order_confirmation'
    ),

    # Customer authentication
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Customer notifications
    path('my-account/notifications/', views.notifications, name='notifications'),
    path(
        'my-account/notifications/<int:notification_id>/read/',
        views.mark_notification_read,
        name='mark_notification_read'
    ),
    path(
        'my-account/notifications/read-all/',
        views.mark_all_notifications_read,
        name='mark_all_notifications_read'
    ),
    path(
        'my-account/notifications/<int:notification_id>/dismiss/',
        views.delete_notification,
        name='delete_notification'
    ),

    # My Account
    path('my-account/', views.my_account, name='my_account'),
    path('my-account/profile/', views.edit_profile, name='edit_profile'),

    # Saved addresses
    path('my-account/addresses/', views.address_list, name='address_list'),
    path('my-account/addresses/add/', views.add_address, name='add_address'),
    path(
        'my-account/addresses/edit/<int:address_id>/',
        views.edit_address,
        name='edit_address'
    ),
    path(
        'my-account/addresses/delete/<int:address_id>/',
        views.delete_address,
        name='delete_address'
    ),

    # Order history and individual order details
    path('my-account/orders/', views.my_orders, name='my_orders'),
    path(
        'my-account/orders/<int:order_id>/',
        views.order_detail,
        name='order_detail'
    ),
    path(
        'my-account/orders/<int:order_id>/cancel/',
        views.cancel_order,
        name='cancel_order'
    ),

    # Change password
    path(
        'my-account/password/',
        views.change_password,
        name='change_password'
    ),

    path(
    'my-account/password/confirm/<uidb64>/<token>/',
    views.confirm_password_change,
    name='confirm_password_change'
   ),


    # Forgot password
    path(
        'password-reset/',
        auth_views.PasswordResetView.as_view(
            template_name='store/password_reset.html',
            email_template_name='store/password_reset_email.html',
            subject_template_name='store/password_reset_subject.txt',
            success_url=reverse_lazy('password_reset_done'),
        ),
        name='password_reset'
    ),
    path(
        'password-reset/done/',
        auth_views.PasswordResetDoneView.as_view(
            template_name='store/password_reset_done.html'
        ),
        name='password_reset_done'
    ),
    path(
        'reset/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            template_name='store/password_reset_confirm.html',
            success_url=reverse_lazy('password_reset_complete')
        ),
        name='password_reset_confirm'
    ),
    path(
        'reset/complete/',
        auth_views.PasswordResetCompleteView.as_view(
            template_name='store/password_reset_complete.html'
        ),
        name='password_reset_complete'
    ),
]
