
import re
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST
from django.contrib import messages
from datetime import timedelta
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import SetPasswordForm
from django.contrib.auth import update_session_auth_hash, get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.core.mail import send_mail
from django.conf import settings
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from urllib.parse import urlencode
from django.views.decorators.cache import never_cache


from .models import (
    Product,
    Order,
    OrderItem,
    CustomerProfile,
    CustomerAddress,
    WishlistItem,
    Notification,
)
from .tracking import sync_order_tracking_status, get_order_delivery_date


from .forms import (
    RegistrationForm,
    LoginForm,
    ProfileForm,
    CustomerProfileForm,
    CustomerAddressForm,
)


def get_cart_count(request):
    """Return the total number of units in the visitor's shopping bag."""
    cart_items = request.session.get('cart', {})
    return sum(int(quantity) for quantity in cart_items.values())


def get_or_create_customer_profile(user):
    """Ensure every registered customer has a profile."""
    profile, created = CustomerProfile.objects.get_or_create(user=user)
    return profile


def create_order_notification(user, order, event_key, title, message):
    """Create one notification per customer/order event."""
    if not user or not user.is_authenticated:
        return None

    return Notification.objects.get_or_create(
        user=user,
        event_key=event_key,
        defaults={
            'order': order,
            'title': title,
            'message': message,
            'url': reverse('order_detail', kwargs={'order_id': order.id}),
        }
    )[0]


# HOME

def home(request):
    featured_products = Product.objects.filter(is_featured=True, is_special_edition=False)

    return render(request, 'store/home.html', {
        'featured_products': featured_products,
        'cart_count': get_cart_count(request),
    })




def special_edition(request):
    """Show only the two exclusive Special Edition products."""
    from .models import SpecialEditionProduct

    products = SpecialEditionProduct.objects.all().order_by('id')[:2]
    return render(request, 'store/special_edition.html', {
        'products': products,
        'cart_count': get_cart_count(request),
    })




# BRAND INFORMATION PAGES

def about_us(request):
    return render(request, 'store/about_us.html', {
        'cart_count': get_cart_count(request),
    })


def contact(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        subject = request.POST.get('subject', '').strip()
        message = request.POST.get('message', '').strip()

        if not all([name, email, subject, message]):
            messages.error(request, 'Please complete every field before sending your enquiry.')
        else:
            email_body = (
                f'Name: {name}\\n'
                f'Email: {email}\\n\\n'
                f'Message:\\n{message}'
            )
            try:
                send_mail(
                    subject=f'PERSEPHONE Contact: {subject}',
                    message=email_body,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=['teampersephone13@gmail.com'],
                    fail_silently=False,
                    headers={'Reply-To': email},
                )
                messages.success(request, 'Thank you for contacting PERSEPHONE. Your message has been sent.')
                return redirect('contact')
            except Exception:
                messages.error(
                    request,
                    'We could not send your message right now. Please email teampersephone13@gmail.com directly.'
                )

    return render(request, 'store/contact.html', {
        'cart_count': get_cart_count(request),
    })


def privacy_policy(request):
    return render(request, 'store/privacy_policy.html', {
        'cart_count': get_cart_count(request),
    })


def terms_conditions(request):
    return render(request, 'store/terms_conditions.html', {
        'cart_count': get_cart_count(request),
    })


# PRODUCT SEARCH + LIVE TYPEAHEAD SUGGESTIONS

def _search_products(query):
    """
    Match complete words or the beginning of words in product name,
    category and description. For example, 'sh' matches 'Shirt',
    while 'hi' does not match the middle of 'Shirt'.
    """
    from django.db.models import Q

    query = (query or '').strip()
    if not query:
        return Product.objects.none()

    # Friendly shopping synonyms supplement the product's own description.
    keyword_map = {
        'bag': ['tote', 'handbag', 'purse', 'accessories'],
        'purse': ['tote', 'handbag', 'bag'],
        'handbag': ['tote', 'purse', 'bag'],
        'clothes': ['fashion', 'shirt', 'dress', 'apparel'],
        'clothing': ['fashion', 'shirt', 'dress', 'apparel'],
        'jewelry': ['jewellery', 'necklace'],
        'jewellery': ['jewelry', 'necklace'],
        'skincare': ['beauty', 'serum'],
        'makeup': ['beauty'],
        'home': ['home & living', 'candle', 'lifestyle'],
        'decor': ['home & living', 'candle', 'lifestyle'],
        'candle': ['home & living', 'lifestyle'],
    }

    tokens = [token.lower() for token in query.split() if token]
    queryset = Product.objects.filter(is_special_edition=False)
    for token in tokens:
        # Each typed word must match, but its synonyms are alternatives.
        # A token must begin a word, so 'hi' will not match 'shirt'.
        alternatives = [token] + keyword_map.get(token, [])
        token_query = Q()
        for alternative in alternatives:
            word_prefix_pattern = r'(^|[^a-z0-9])' + alternative
            token_query |= (
                Q(name__iregex=word_prefix_pattern) |
                Q(category__iregex=word_prefix_pattern) |
                Q(description__iregex=word_prefix_pattern)
            )
        queryset = queryset.filter(token_query)

    return queryset.order_by('-is_featured', 'name').distinct()


def search(request):
    from django.http import JsonResponse

    query = request.GET.get('q', '').strip()
    products = _search_products(query)

    # Lightweight endpoint used by the header search dropdown as the
    # customer types. It returns the same matching products as full search.
    if request.GET.get('suggest') == '1':
        suggestions = []
        for product in products[:8]:
            suggestions.append({
                'id': product.id,
                'name': product.name,
                'category': product.category,
                'price': str(product.price),
                'url': reverse('product_detail', args=[product.id]),
                'image_url': product.image_url or '',
            })
        return JsonResponse({'results': suggestions})

    return render(request, 'store/search_results.html', {
        'products': products,
        'search_query': query,
        'cart_count': get_cart_count(request),
    })


# PRODUCT DETAILS

def product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    return render(request, 'store/product_detail.html', {
        'product': product,
        'cart_count': get_cart_count(request),
    })


# WISHLIST

def _safe_auth_redirect(request, default_name='home'):
    """Return a same-site next URL, or a safe named default destination."""
    next_url = request.POST.get('next') or request.GET.get('next', '')
    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url
    return reverse(default_name)


@never_cache
def wishlist(request):
    if request.user.is_authenticated:
        wishlist_items = WishlistItem.objects.filter(
            user=request.user
        ).select_related('product')
        show_auth_modal = False
    else:
        wishlist_items = []
        show_auth_modal = True

    wishlist_next = reverse('wishlist')
    auth_query = urlencode({'next': wishlist_next})

    return render(request, 'store/wishlist.html', {
        'wishlist_items': wishlist_items,
        'cart_count': get_cart_count(request),
        'show_auth_modal': show_auth_modal,
        'login_url': f'{reverse("login")}?{auth_query}',
        'register_url': f'{reverse("register")}?{auth_query}',
    })


def begin_wishlist(request, product_id):
    """Remember the guest's selected product before sending them to auth."""
    get_object_or_404(Product, id=product_id)
    request.session['pending_wishlist_product_id'] = product_id
    request.session.modified = True

    auth_choice = request.GET.get('auth', 'login')
    auth_route = 'register' if auth_choice == 'register' else 'login'
    next_url = reverse('complete_wishlist')
    return redirect(f'{reverse(auth_route)}?{urlencode({"next": next_url})}')


@require_POST
def add_to_wishlist(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    if not request.user.is_authenticated:
        request.session['pending_wishlist_product_id'] = product_id
        request.session.modified = True
        next_url = reverse('complete_wishlist')
        return redirect(f'{reverse("login")}?{urlencode({"next": next_url})}')

    wishlist_item, created = WishlistItem.objects.get_or_create(
        user=request.user,
        product=product
    )

    if created:
        messages.success(
            request,
            f'{product.name} has been added to your wishlist.'
        )
    else:
        messages.info(
            request,
            f'{product.name} is already in your wishlist.'
        )

    return redirect('wishlist')


@login_required
def complete_wishlist(request):
    """Complete a guest's saved wishlist action after authentication."""
    product_id = request.session.pop('pending_wishlist_product_id', None)
    if product_id:
        product = Product.objects.filter(id=product_id).first()
        if product:
            _, created = WishlistItem.objects.get_or_create(
                user=request.user,
                product=product
            )
            if created:
                messages.success(
                    request,
                    f'{product.name} has been added to your wishlist.'
                )
            else:
                messages.info(
                    request,
                    f'{product.name} is already in your wishlist.'
                )
        else:
            messages.warning(request, 'That product is no longer available.')
    return redirect('wishlist')


@login_required
@require_POST
def remove_from_wishlist(request, product_id):
    wishlist_item = get_object_or_404(
        WishlistItem,
        user=request.user,
        product_id=product_id
    )

    product_name = wishlist_item.product.name
    wishlist_item.delete()

    messages.success(
        request,
        f'{product_name} has been removed from your wishlist.'
    )

    return redirect('wishlist')


# CUSTOMER AUTHENTICATION

def register(request):
    if request.user.is_authenticated:
        return redirect(_safe_auth_redirect(request))

    next_url = request.POST.get('next') or request.GET.get('next', '')
    form = RegistrationForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        user = form.save()

        get_or_create_customer_profile(user)
        auth_login(request, user)

        messages.success(
            request,
            'Welcome to PERSEPHONE! Your account has been created successfully.'
        )
        return redirect(_safe_auth_redirect(request))

    return render(request, 'store/register.html', {
        'form': form,
        'cart_count': get_cart_count(request),
        'next': next_url,
    })


def login_view(request):
    if request.user.is_authenticated:
        return redirect(_safe_auth_redirect(request))

    next_url = request.POST.get('next') or request.GET.get('next', '')
    form = LoginForm(request, data=request.POST or None)

    if request.method == 'POST' and form.is_valid():
        user = form.get_user()

        get_or_create_customer_profile(user)
        auth_login(request, user)

        messages.success(request, 'Welcome back to PERSEPHONE!')
        return redirect(_safe_auth_redirect(request))

    return render(request, 'store/login.html', {
        'form': form,
        'cart_count': get_cart_count(request),
        'next': next_url,
    })


@require_POST
def logout_view(request):
    auth_logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('home')


# SHOPPING BAG


@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    cart = request.session.get('cart', {})
    product_id_str = str(product.id)

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (ValueError, TypeError):
        quantity = 1

    quantity = max(quantity, 1)
    current_quantity = int(cart.get(product_id_str, 0))

    if product.stock > 0:
        new_quantity = min(
            current_quantity + quantity,
            product.stock
        )

        cart[product_id_str] = new_quantity

        if new_quantity == current_quantity:
            messages.warning(
                request,
                'Your bag already contains the maximum available stock for this product.'
            )

        elif current_quantity + quantity > product.stock:
            messages.warning(
                request,
                f'Only {product.stock} units are available. '
                'Your bag quantity has been adjusted.'
            )

        else:
            messages.success(
                request,
                f'{product.name} added to your bag.'
            )

        # Remove the product from the logged-in user's wishlist
        # only when its quantity has successfully increased.
        if (
            request.user.is_authenticated
            and new_quantity > current_quantity
        ):
            WishlistItem.objects.filter(
                user=request.user,
                product=product
            ).delete()

    else:
        messages.error(
            request,
            f'{product.name} is currently out of stock.'
        )

    request.session['cart'] = cart
    request.session.modified = True

    return redirect('cart')



@require_POST
def update_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    cart = request.session.get('cart', {})
    product_id_str = str(product.id)

    if product_id_str not in cart:
        return redirect('cart')

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (ValueError, TypeError):
        quantity = 1

    if quantity <= 0 or product.stock <= 0:
        cart.pop(product_id_str, None)
        messages.success(request, f'{product.name} was removed from your bag.')
    elif quantity > product.stock:
        cart[product_id_str] = product.stock
        messages.warning(
            request,
            f'Only {product.stock} units are available. '
            'Your quantity has been adjusted.'
        )
    else:
        cart[product_id_str] = quantity
        messages.success(request, f'Quantity updated for {product.name}.')

    request.session['cart'] = cart
    request.session.modified = True

    return redirect('cart')


@require_POST
def remove_from_cart(request, product_id):
    cart = request.session.get('cart', {})
    product = Product.objects.filter(id=product_id).first()
    removed = cart.pop(str(product_id), None)

    if removed is not None and product:
        messages.success(request, f'{product.name} was removed from your bag.')

    request.session['cart'] = cart
    request.session.modified = True

    return redirect('cart')


def cart(request):
    cart_items = request.session.get('cart', {})
    products = Product.objects.filter(id__in=cart_items.keys())

    items = []
    total = 0

    for product in products:
        quantity = int(cart_items.get(str(product.id), 0))

        if quantity <= 0:
            continue

        subtotal = product.price * quantity

        items.append({
            'product': product,
            'quantity': quantity,
            'subtotal': subtotal,
        })

        total += subtotal

    return render(request, 'store/cart.html', {
        'items': items,
        'total': total,
        'cart_count': get_cart_count(request),
    })




# CHECKOUT

def checkout(request):
    # Do not rely only on the cart-page popup: protect the checkout URL too.
    if not request.user.is_authenticated:
        next_url = request.get_full_path()
        login_url = reverse('login')
        return redirect(f"{login_url}?{urlencode({'next': next_url})}")

    cart_items = request.session.get('cart', {})
    products = Product.objects.filter(id__in=cart_items.keys())

    items = []
    total = 0

    for product in products:
        quantity = int(cart_items.get(str(product.id), 0))

        if quantity <= 0:
            continue

        subtotal = product.price * quantity

        items.append({
            'product': product,
            'quantity': quantity,
            'subtotal': subtotal,
        })

        total += subtotal

    if not items:
        messages.warning(
            request,
            'Your bag is empty. Add products before checking out.'
        )
        return redirect('cart')

    # Default checkout values for guests
    checkout_data = {
        'customer_name': '',
        'email': '',
        'phone': '',
        'address': '',
        'city': '',
        'state': '',
        'pincode': '',
    }

    addresses = []
    selected_address_id = ''

    # Load saved addresses for logged-in customers
    profile = None

    if request.user.is_authenticated:
        profile = get_or_create_customer_profile(request.user)

        addresses = profile.addresses.all().order_by(
            '-is_default',
            '-created_at'
        )

        # Choose default address, otherwise latest address
        saved_address = (
            addresses.filter(is_default=True).first()
            or addresses.first()
        )

        if saved_address:
            selected_address_id = str(saved_address.id)

        checkout_data.update({
            'customer_name': (
                saved_address.recipient_name
                if saved_address and saved_address.recipient_name
                else request.user.get_full_name().strip()
                or request.user.username
            ),
            'email': request.user.email or '',
            'phone': (
                saved_address.phone
                if saved_address and saved_address.phone
                else profile.phone or ''
            ),
        })

        if saved_address:
            full_address = saved_address.address_line1 or ''

            if saved_address.address_line2:
                full_address = (
                    f'{full_address}, {saved_address.address_line2}'
                    if full_address
                    else saved_address.address_line2
                )

            checkout_data.update({
                'address': full_address,
                'city': saved_address.city or '',
                'state': saved_address.state or '',
                'pincode': saved_address.pincode or '',
            })

    if request.method == 'POST':

        # Remember the selected saved address
        selected_address_id = request.POST.get(
            'selected_address_id', ''
        )
        # Browser submits an IANA timezone (for example, Europe/London).
        # The tracking service validates it and falls back safely if invalid.
        customer_timezone = request.POST.get('customer_timezone', settings.TIME_ZONE)

        # Validate that the selected address belongs to this customer
        if selected_address_id and profile:
            valid_address = profile.addresses.filter(
                id=selected_address_id
            ).exists()

            if not valid_address:
                messages.error(
                    request,
                    'Please select a valid saved delivery address.'
                )

                return redirect('checkout')

        required_fields = [
            'customer_name',
            'email',
            'phone',
            'address',
            'city',
            'state',
            'pincode',
        ]

        # Submitted values take priority over saved details
        checkout_data = {
            field: request.POST.get(field, '').strip()
            for field in required_fields
        }
        country_code = request.POST.get('country_code', '+91').strip()
        allowed_country_codes = {
            '+91', '+1', '+44', '+61', '+64', '+65', '+60', '+971', '+966',
            '+974', '+965', '+968', '+973', '+27', '+234', '+254', '+49',
            '+33', '+39', '+34', '+31', '+46', '+41', '+81', '+82', '+86',
            '+852', '+880', '+92', '+94', '+977', '+63', '+66', '+84', '+55', '+52'
        }
        local_phone_digits = re.sub(r'\D', '', checkout_data['phone'])
        phone_is_valid = (
            country_code in allowed_country_codes
            and 6 <= len(local_phone_digits) <= 15
        )
        full_phone = f'{country_code}{local_phone_digits}'

        address_label = request.POST.get('address_label', 'Home').strip()
        valid_address_labels = dict(CustomerAddress.ADDRESS_LABEL_CHOICES)

        if address_label not in valid_address_labels:
            messages.error(request, 'Please choose a valid address type.')
        elif not phone_is_valid:
            messages.error(request, 'Please enter a valid phone number and country code.')
        elif any(not value for value in checkout_data.values()):
            messages.error(
                request,
                'Please complete all delivery and contact fields.'
            )

        else:
            with transaction.atomic():

                locked_products = {
                    str(product.id): product
                    for product in Product.objects.select_for_update().filter(
                        id__in=cart_items.keys()
                    )
                }

                unavailable = []
                current_total = 0
                order_lines = []

                for product_id, quantity_value in cart_items.items():
                    product = locked_products.get(str(product_id))
                    quantity = int(quantity_value)

                    if (
                        product is None
                        or quantity <= 0
                        or product.stock < quantity
                    ):
                        unavailable.append(
                            product.name
                            if product
                            else 'A product in your bag'
                        )
                        continue

                    subtotal = product.price * quantity
                    current_total += subtotal
                    order_lines.append((product, quantity))

                if unavailable:
                    messages.error(
                        request,
                        'Some items are no longer available in the requested '
                        'quantity. Please review your bag and try again.'
                    )
                    return redirect('cart')

                order = Order.objects.create(
                    user=(
                        request.user
                        if request.user.is_authenticated
                        else None
                    ),
                    customer_name=checkout_data['customer_name'],
                    email=checkout_data['email'],
                    phone=full_phone,
                    address=checkout_data['address'],
                    city=checkout_data['city'],
                    state=checkout_data['state'],
                    pincode=checkout_data['pincode'],
                    total_amount=current_total,
                    payment_method='COD',
                    customer_timezone=customer_timezone,
                    estimated_delivery_date=None,
                )

                for product, quantity in order_lines:
                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        quantity=quantity,
                        price=product.price,
                    )

                    product.stock -= quantity
                    product.save(update_fields=['stock'])

                # Save a newly entered checkout address to the customer's
                # profile. A selected saved address is never overwritten,
                # even if its details were edited for this one order.
                if profile and not selected_address_id:
                    address_values = {
                        'label': address_label,
                        'recipient_name': checkout_data['customer_name'],
                        'phone': full_phone,
                        'address_line1': checkout_data['address'],
                        'address_line2': '',
                        'city': checkout_data['city'],
                        'state': checkout_data['state'],
                        'pincode': checkout_data['pincode'],
                    }

                    saved_address = profile.addresses.filter(
                        **address_values
                    ).first()

                    if not saved_address:
                        has_existing_address = profile.addresses.exists()
                        CustomerAddress.objects.create(
                            profile=profile,
                            **address_values,
                            is_default=not has_existing_address,
                        )

                # Keep the account's Personal Details phone number in sync
                # with the number used for this successful checkout.
                # This also applies when the customer selects a saved address.
                if profile and profile.phone != full_phone:
                    profile.phone = full_phone
                    profile.save(update_fields=['phone'])

            # Notify registered customers after the order transaction succeeds.
            if request.user.is_authenticated:
                create_order_notification(
                    request.user,
                    order,
                    f'order-{order.id}-placed',
                    'Order placed successfully',
                    f'Your PERSEPHONE order #{order.id} has been received. '
                    'You can follow its progress from My Orders.'
                )

            # Clear the bag only after successful order creation
            request.session['cart'] = {}
            request.session['latest_order_id'] = order.id
            request.session.modified = True

            messages.success(
                request,
                'Your order has been placed successfully.'
            )

            return redirect(
                'order_confirmation',
                order_id=order.id
            )

    return render(request, 'store/checkout.html', {
        'items': items,
        'total': total,
        'cart_count': get_cart_count(request),
        'checkout_data': checkout_data,
        'addresses': addresses,
        'selected_address_id': selected_address_id,
    })


# ORDER CONFIRMATION

def order_confirmation(request, order_id):
    order = get_object_or_404(Order, id=order_id)

    is_latest_order = request.session.get('latest_order_id') == order_id
    is_owner = (
        request.user.is_authenticated
        and order.user_id == request.user.id
    )

    if not is_latest_order and not is_owner:
        messages.error(request, 'You cannot access this order.')
        return redirect('home')

    order.cancel_deadline = order.created_at + timedelta(hours=48)
    order.estimated_delivery_at = order.created_at + timedelta(days=5)

    return render(request, 'store/order_confirmation.html', {
        'order': order,
        'cart_count': get_cart_count(request),
    })


# MY ACCOUNT

@login_required
def my_account(request):
    profile = get_or_create_customer_profile(request.user)

    recent_orders = Order.objects.filter(
        user=request.user
    ).order_by('-created_at')[:5]

    return render(request, 'store/my_account.html', {
        'profile': profile,
        'addresses': profile.addresses.all(),
        'recent_orders': recent_orders,
        'cart_count': get_cart_count(request),
    })


# EDIT PROFILE

@login_required
def edit_profile(request):
    profile = get_or_create_customer_profile(request.user)

    if request.method == 'POST':
        user_form = ProfileForm(request.POST, instance=request.user)
        profile_form = CustomerProfileForm(
            request.POST,
            instance=profile
        )

        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()

            messages.success(request, 'Your profile has been updated.')
            return redirect('my_account')
    else:
        user_form = ProfileForm(instance=request.user)
        profile_form = CustomerProfileForm(instance=profile)

    return render(request, 'store/edit_profile.html', {
        'user_form': user_form,
        'profile_form': profile_form,
        'cart_count': get_cart_count(request),
    })


# SAVED ADDRESSES

@login_required
def address_list(request):
    profile = get_or_create_customer_profile(request.user)

    addresses = profile.addresses.all().order_by('-is_default', '-created_at')

    return render(request, 'store/address_list.html', {
        'addresses': addresses,
        'cart_count': get_cart_count(request),
    })


@login_required
def add_address(request):
    profile = get_or_create_customer_profile(request.user)

    if request.method == 'POST':
        form = CustomerAddressForm(request.POST)

        if form.is_valid():
            address = form.save(commit=False)
            address.profile = profile

            if address.is_default:
                profile.addresses.update(is_default=False)

            elif not profile.addresses.filter(is_default=True).exists():
                address.is_default = True

            address.save()

            messages.success(request, 'Your address has been saved.')
            return redirect('address_list')
    else:
        form = CustomerAddressForm()

    return render(request, 'store/address_form.html', {
        'form': form,
        'page_title': 'Add New Address',
        'cart_count': get_cart_count(request),
    })


@login_required
def edit_address(request, address_id):
    profile = get_or_create_customer_profile(request.user)

    address = get_object_or_404(
        CustomerAddress,
        id=address_id,
        profile=profile
    )

    if request.method == 'POST':
        form = CustomerAddressForm(request.POST, instance=address)

        if form.is_valid():
            updated_address = form.save(commit=False)

            if updated_address.is_default:
                profile.addresses.exclude(
                    id=address.id
                ).update(is_default=False)

            elif address.is_default:
                # Keep the current address as default unless another
                # address is explicitly selected as default.
                updated_address.is_default = True

            updated_address.save()

            messages.success(request, 'Your address has been updated.')
            return redirect('address_list')
    else:
        form = CustomerAddressForm(instance=address)

    return render(request, 'store/address_form.html', {
        'form': form,
        'page_title': 'Edit Address',
        'cart_count': get_cart_count(request),
    })


@login_required
@require_POST
def delete_address(request, address_id):
    profile = get_or_create_customer_profile(request.user)

    address = get_object_or_404(
        CustomerAddress,
        id=address_id,
        profile=profile
    )

    was_default = address.is_default
    address.delete()

    if was_default:
        replacement = profile.addresses.order_by('created_at').first()

        if replacement:
            replacement.is_default = True
            replacement.save(update_fields=['is_default'])

    messages.success(request, 'The address has been deleted.')
    return redirect('address_list')


# MY ORDERS

def prepare_order_tracking(order):
    """Synchronise the persisted status and attach tracking display data."""
    tracking_steps = [
        'Pending',
        'Confirmed',
        'Shipped',
        'Out for Delivery',
        'Delivered',
    ]

    # This saves any calendar-day transition and creates its notification(s).
    order = sync_order_tracking_status(order)
    order.display_status = order.status

    order.cancel_deadline = order.created_at + timedelta(hours=48)
    order.estimated_delivery_at = order.created_at + timedelta(days=5)
    order.cancellation_allowed = (
        timezone.now() < order.cancel_deadline
        and order.display_status in ('Pending', 'Confirmed')
        and order.status != 'Cancelled'
    )

    if not order.estimated_delivery_date:
        order.estimated_delivery_date = get_order_delivery_date(order)

    order.tracking_steps = [
        {
            'label': step,
            'completed': (
                tracking_steps.index(order.display_status) >= index
                if order.display_status in tracking_steps
                else False
            ),
            'current': order.display_status == step,
        }
        for index, step in enumerate(tracking_steps)
    ] if order.display_status != 'Cancelled' else []

    for item in order.items.all():
        item.line_subtotal = item.price * item.quantity

    return order


# MY ORDERS

@login_required
def my_orders(request):
    orders = Order.objects.filter(
        user=request.user
    ).prefetch_related('items__product').order_by('-created_at')

    for order in orders:
        prepare_order_tracking(order)

    return render(request, 'store/my_orders.html', {
        'orders': orders,
        'cart_count': get_cart_count(request),
    })


@login_required
def order_detail(request, order_id):
    order = get_object_or_404(
        Order.objects.prefetch_related('items__product'),
        id=order_id,
        user=request.user
    )
    prepare_order_tracking(order)

    return render(request, 'store/order_detail.html', {
        'order': order,
        'cart_count': get_cart_count(request),
    })


@login_required
@require_POST
def cancel_order(request, order_id):
    """Cancel an eligible order and restore its stock exactly once."""
    with transaction.atomic():
        order = get_object_or_404(
            Order.objects.select_for_update().prefetch_related('items'),
            id=order_id,
            user=request.user
        )

        now = timezone.now()
        deadline = order.created_at + timedelta(hours=48)
        order = sync_order_tracking_status(order)
        current_status = order.status

        if order.status == 'Cancelled':
            messages.info(request, 'This order has already been cancelled.')
            return redirect('order_detail', order_id=order.id)

        if now >= deadline:
            messages.error(
                request,
                'The 48-hour cancellation window for this order has expired.'
            )
            return redirect('order_detail', order_id=order.id)

        if current_status not in ('Pending', 'Confirmed'):
            messages.error(
                request,
                'This order can no longer be cancelled because it has been shipped or is further along.'
            )
            return redirect('order_detail', order_id=order.id)

        # Restore stock only after all eligibility checks pass.
        for item in order.items.all():
            product = Product.objects.select_for_update().get(
                pk=item.product_id
            )
            product.stock += item.quantity
            product.save(update_fields=['stock'])

        order.status = 'Cancelled'
        order.save(update_fields=['status'])

    create_order_notification(
        request.user, order, f'order-{order.id}-status-cancelled',
        'Order cancelled', f'Your order #{order.id} has been cancelled.'
    )

    messages.success(
        request,
        'Your order has been cancelled successfully. The item quantities have been returned to stock.'
    )
    return redirect('order_detail', order_id=order.id)



# CHANGE PASSWORD - EMAIL VERIFICATION

@login_required
def change_password(request):
    if request.method == 'POST':
        if not request.user.email:
            messages.error(
                request,
                'No registered email address is associated with your account.'
            )
            return redirect('change_password')

        uid = urlsafe_base64_encode(force_bytes(request.user.pk))
        token = default_token_generator.make_token(request.user)

        confirmation_url = request.build_absolute_uri(
            reverse(
                'confirm_password_change',
                kwargs={'uidb64': uid, 'token': token}
            )
        )

        subject = 'PERSEPHONE - Password Change Verification'

        message = (
            f"Hello {request.user.first_name or 'Customer'},\n\n"
            "We received a request to change the password for your "
            "PERSEPHONE account.\n\n"
            "To continue, open the secure link below:\n\n"
            f"{confirmation_url}\n\n"
            "This link is time-limited and can only be used while "
            "your current password remains unchanged.\n\n"
            "If you did not request this change, you can ignore this email. "
            "Your password will remain unchanged.\n\n"
            "Regards,\n"
            "PERSEPHONE Team"
        )

        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [request.user.email],
                fail_silently=False,
            )

            messages.success(
                request,
                'A password verification link has been sent to your '
                'registered email address.'
            )

        except Exception:
            messages.error(
                request,
                'We could not send the verification email. '
                'Please try again later.'
            )

        return redirect('change_password')

    return render(request, 'store/change_password.html', {
        'cart_count': get_cart_count(request),
    })


# CONFIRM PASSWORD CHANGE

def confirm_password_change(request, uidb64, token):
    User = get_user_model()

    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)

    except (
        TypeError,
        ValueError,
        OverflowError,
        User.DoesNotExist
    ):
        messages.error(
            request,
            'This password-change link is invalid or has expired.'
        )
        return redirect('login')

    if not default_token_generator.check_token(user, token):
        messages.error(
            request,
            'This password-change link is invalid or has expired.'
        )
        return redirect('login')

    form = SetPasswordForm(user, request.POST or None)

    if request.method == 'POST' and form.is_valid():
        updated_user = form.save()

        if (
            request.user.is_authenticated
            and request.user.pk == updated_user.pk
        ):
            update_session_auth_hash(request, updated_user)

        messages.success(
            request,
            'Your PERSEPHONE password has been changed successfully.'
        )

        return redirect('login')

    return render(request, 'store/confirm_password_change.html', {
        'form': form,
        'cart_count': get_cart_count(request),
    })



# CUSTOMER NOTIFICATIONS

@login_required
def notifications(request):
    customer_notifications = request.user.notifications.select_related(
        'order'
    ).all()
    return render(request, 'store/notifications.html', {
        'notifications': customer_notifications,
        'cart_count': get_cart_count(request),
    })


@login_required
@require_POST
def mark_notification_read(request, notification_id):
    notification = get_object_or_404(
        Notification,
        id=notification_id,
        user=request.user
    )
    notification.is_read = True
    notification.save(update_fields=['is_read'])
    if notification.order_id:
        return redirect('order_detail', order_id=notification.order_id)
    return redirect('notifications')


@login_required
@require_POST
def mark_all_notifications_read(request):
    request.user.notifications.filter(is_read=False).update(is_read=True)
    messages.success(request, 'All notifications have been marked as read.')
    return redirect('notifications')


@login_required
@require_POST
def delete_notification(request, notification_id):
    notification = get_object_or_404(
        Notification,
        id=notification_id,
        user=request.user
    )
    notification.delete()
    messages.success(request, 'Notification dismissed.')
    return redirect('notifications')


# NEW ARRIVALS AND CATEGORY COLLECTIONS

CATEGORY_SLUGS = {
    'beauty': 'Beauty',
    'fashion': 'Fashion',
    'jewellery': 'Jewellery',
    'accessories': 'Accessories',
    'lifestyle': 'Lifestyle',
    'home-living': 'Home & Living',
}


def new_arrivals(request):
    """Display the selected New Arrival from each of the six categories."""
    products = Product.objects.filter(is_new_arrival=True, is_special_edition=False).order_by('category', 'name')
    return render(request, 'store/new_arrivals.html', {
        'products': products,
        'cart_count': get_cart_count(request),
    })


def category_collection(request, category_slug):
    """Display a category's New Arrival, optional Featured item and four others."""
    category_name = CATEGORY_SLUGS.get(category_slug)
    if not category_name:
        from django.http import Http404
        raise Http404('Collection not found')

    category_products = Product.objects.filter(category=category_name, is_special_edition=False)
    new_arrival = category_products.filter(is_new_arrival=True).first()
    featured_product = category_products.filter(is_featured=True).first()

    excluded_ids = []
    if new_arrival:
        excluded_ids.append(new_arrival.id)
    if featured_product:
        excluded_ids.append(featured_product.id)

    other_products = category_products.exclude(id__in=excluded_ids).order_by('name')[:4]

    return render(request, 'store/category_collection.html', {
        'category_name': category_name,
        'category_slug': category_slug,
        'new_arrival': new_arrival,
        'featured_product': featured_product,
        'other_products': other_products,
        'cart_count': get_cart_count(request),
    })
