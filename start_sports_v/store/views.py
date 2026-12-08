import uuid
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.views import LoginView
from django.db import transaction
from django.db.models import Count, F, Q, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.text import slugify

from .forms import CategoryForm, JerseyForm, OrderStatusForm, PaymentStatusForm, ProductSizeForm, RegistrationForm, UserProfileForm
from .models import Cart, CartItem, Category, Jersey, Order, OrderItem, Payment, ProductSize, UserProfile, WishlistItem

SPORT_CATEGORIES = [
    {'name': 'Football', 'slug': 'football', 'image': 'category-football'},
    {'name': 'Basketball', 'slug': 'basketball', 'image': 'category-basketball'},
    {'name': 'Cricket', 'slug': 'cricket', 'image': 'category-cricket'},
    {'name': 'Baseball', 'slug': 'baseball', 'image': 'category-baseball'},
    {'name': 'Motorsport', 'slug': 'motorsport', 'image': 'category-motorsport'},
]


def _is_staff_user(user):
    return user.is_authenticated and (
        user.is_staff
        or user.is_superuser
        or (hasattr(user, 'userprofile') and user.userprofile.role == 'Admin')
    )


def _wishlist_ids(user):
    if not user.is_authenticated:
        return set()
    return set(WishlistItem.objects.filter(user=user).values_list('jersey_id', flat=True))


# --------------------------------------------------------------------------
# Public & Catalogue Views
# --------------------------------------------------------------------------

def home(request):
    categories = Category.objects.filter(is_active=True).order_by('name')
    if not categories.exists():
        categories = SPORT_CATEGORIES
    featured_jerseys = Jersey.objects.filter(is_active=True).order_by('-created_at')[:6]
    return render(request, 'store/home.html', {
        'categories': categories,
        'featured_jerseys': featured_jerseys,
        'wishlist_ids': _wishlist_ids(request.user),
    })


def guest_landing(request):
    if request.user.is_authenticated:
        return redirect('home')
    return render(request, 'store/guest_landing.html')


def catalogue(request):
    jerseys = Jersey.objects.filter(is_active=True).select_related('category_record')
    categories = Category.objects.filter(is_active=True).order_by('name')

    selected_category_slug = request.GET.get('category', '').strip()
    search_query = request.GET.get('q', '').strip()
    sort = request.GET.get('sort', 'newest')

    if selected_category_slug:
        jerseys = jerseys.filter(
            Q(category_record__slug=selected_category_slug)
            | Q(sport__iexact=selected_category_slug)
        )

    if search_query:
        jerseys = jerseys.filter(
            Q(name__icontains=search_query)
            | Q(team__icontains=search_query)
            | Q(description__icontains=search_query)
        )

    if sort == 'price_asc':
        jerseys = jerseys.order_by('price')
    elif sort == 'price_desc':
        jerseys = jerseys.order_by('-price')
    elif sort == 'name':
        jerseys = jerseys.order_by('name')
    else:
        jerseys = jerseys.order_by('-created_at')

    return render(request, 'store/catalogue.html', {
        'jerseys': jerseys,
        'categories': categories,
        'selected_category_slug': selected_category_slug,
        'search_query': search_query,
        'sort': sort,
        'wishlist_ids': _wishlist_ids(request.user),
    })


def category(request, sport):
    selected_category = Category.objects.filter(slug__iexact=sport, is_active=True).first()
    if selected_category is None:
        selected_category = next((item for item in SPORT_CATEGORIES if item['slug'] == sport.lower()), None)
    if selected_category is None:
        raise Http404('Sport category not found')

    search_query = request.GET.get('q', '').strip()
    sort = request.GET.get('sort', 'newest')
    category_name = selected_category.name if hasattr(selected_category, 'name') else selected_category['name']

    if isinstance(selected_category, Category):
        category_filter = (
            Q(category_record=selected_category)
            | Q(sport__iexact=category_name)
            | Q(category__iexact=category_name)
        )
    else:
        category_filter = Q(sport__iexact=category_name) | Q(category__iexact=category_name)

    jerseys = Jersey.objects.filter(is_active=True).filter(category_filter)

    if search_query:
        jerseys = jerseys.filter(
            Q(name__icontains=search_query)
            | Q(team__icontains=search_query)
            | Q(description__icontains=search_query)
        )

    if sort == 'price_asc':
        jerseys = jerseys.order_by('price')
    elif sort == 'price_desc':
        jerseys = jerseys.order_by('-price')
    else:
        jerseys = jerseys.order_by('-created_at')

    return render(request, 'store/category.html', {
        'category': selected_category,
        'jerseys': jerseys,
        'search_query': search_query,
        'sort': sort,
        'wishlist_ids': _wishlist_ids(request.user),
    })


def jersey_detail(request, jersey_id):
    jersey = get_object_or_404(Jersey, id=jersey_id, is_active=True)
    sizes = list(jersey.sizes.all())
    if not sizes:
        sizes = [
            ProductSize(jersey=jersey, size=s, stock=jersey.stock_quantity if s == jersey.size else 0)
            for s in ['S', 'M', 'L', 'XL', 'XXL']
        ]

    related_jerseys = Jersey.objects.filter(
        is_active=True,
        category_record=jersey.category_record
    ).exclude(pk=jersey.pk)[:3]

    return render(request, 'store/jersey_detail.html', {
        'jersey': jersey,
        'sizes': sizes,
        'related_jerseys': related_jerseys,
        'wishlist_ids': _wishlist_ids(request.user),
    })


@login_required
@never_cache
def wishlist(request):
    items = WishlistItem.objects.filter(
        user=request.user,
        jersey__is_active=True,
    ).select_related('jersey', 'jersey__category_record')
    return render(request, 'store/wishlist.html', {
        'items': items,
        'wishlist_ids': _wishlist_ids(request.user),
    })


@login_required
def toggle_wishlist(request, jersey_id):
    if request.method != 'POST':
        return redirect('wishlist')

    jersey = get_object_or_404(Jersey, pk=jersey_id)
    item = WishlistItem.objects.filter(user=request.user, jersey=jersey).first()
    if item:
        item.delete()
        messages.success(request, f'{jersey.name} removed from your wishlist.')
    elif jersey.is_active:
        WishlistItem.objects.get_or_create(user=request.user, jersey=jersey)
        messages.success(request, f'{jersey.name} added to your wishlist.')
    else:
        messages.error(request, 'This jersey is no longer available.')

    next_url = request.POST.get('next', '')
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        next_url = ''
    return redirect(next_url or 'wishlist')


# --------------------------------------------------------------------------
# Shopping Cart & Checkout
# --------------------------------------------------------------------------

def _available_stock(jersey, size):
    size_record = ProductSize.objects.filter(jersey=jersey, size=size).first()
    if size_record:
        return size_record.stock
    if jersey.sizes.exists():
        return 0
    return jersey.stock_quantity if size == jersey.size else 0


def _get_cart(request):
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        _merge_guest_cart(request.user, request.session.session_key)
        session_cart = request.session.pop('cart', {})
        session_sizes = request.session.pop('cart_sizes', {})
        for jersey_id, quantity in session_cart.items():
            jersey = Jersey.objects.filter(pk=jersey_id, is_active=True).first()
            if jersey:
                size = session_sizes.get(str(jersey_id), jersey.size or 'M')
                item, created = CartItem.objects.get_or_create(
                    cart=cart, jersey=jersey, size=size,
                    defaults={'quantity': quantity, 'unit_price': jersey.price},
                )
                if not created:
                    item.quantity = min(item.quantity + quantity, _available_stock(jersey, size))
                    item.save(update_fields=['quantity'])
        return cart

    if not request.session.session_key:
        request.session.create()
    cart, _ = Cart.objects.get_or_create(session_key=request.session.session_key, user=None)
    return cart


def _merge_guest_cart(user, session_key):
    if not session_key:
        return
    guest_cart = Cart.objects.filter(session_key=session_key, user=None).first()
    if not guest_cart:
        return
    cart, _ = Cart.objects.get_or_create(user=user)
    for guest_item in guest_cart.items.select_related('jersey'):
        if not guest_item.jersey.is_active:
            continue
        item, created = CartItem.objects.get_or_create(
            cart=cart, jersey=guest_item.jersey, size=guest_item.size,
            defaults={'quantity': guest_item.quantity, 'unit_price': guest_item.jersey.price},
        )
        if not created:
            item.quantity = min(
                item.quantity + guest_item.quantity,
                _available_stock(guest_item.jersey, guest_item.size)
            )
            item.unit_price = guest_item.jersey.price
            item.save(update_fields=['quantity', 'unit_price'])
    guest_cart.delete()


def cart(request):
    cart_record = _get_cart(request)
    items = []
    total = Decimal('0.00')
    for cart_item in cart_record.items.select_related('jersey'):
        subtotal = cart_item.unit_price * cart_item.quantity
        total += subtotal
        items.append({
            'id': cart_item.pk,
            'jersey': cart_item.jersey,
            'quantity': cart_item.quantity,
            'size': cart_item.size,
            'unit_price': cart_item.unit_price,
            'subtotal': subtotal,
            'stock': _available_stock(cart_item.jersey, cart_item.size),
        })
    return render(request, 'store/cart.html', {'items': items, 'total': total})


def add_to_cart(request, jersey_id):
    if request.method != 'POST':
        return redirect('jersey_detail', jersey_id=jersey_id)

    jersey = get_object_or_404(Jersey, id=jersey_id, is_active=True)
    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        messages.error(request, 'Enter a valid quantity.')
        return redirect('jersey_detail', jersey_id=jersey.pk)

    selected_size = request.POST.get('size', jersey.size or 'M').strip()
    stock = _available_stock(jersey, selected_size)

    if quantity < 1 or not selected_size or stock < 1:
        messages.error(request, 'That size is unavailable.')
        return redirect('jersey_detail', jersey_id=jersey.pk)

    cart_record = _get_cart(request)
    item = CartItem.objects.filter(cart=cart_record, jersey=jersey, size=selected_size).first()
    current_qty = item.quantity if item else 0

    if quantity + current_qty > stock:
        messages.error(request, f'Only {stock} available in size {selected_size}.')
        return redirect('jersey_detail', jersey_id=jersey.pk)

    if item:
        item.quantity += quantity
        item.unit_price = jersey.price
        item.save(update_fields=['quantity', 'unit_price'])
    else:
        CartItem.objects.create(
            cart=cart_record,
            jersey=jersey,
            size=selected_size,
            quantity=quantity,
            unit_price=jersey.price,
        )

    messages.success(request, f'Added {jersey.name} (Size {selected_size}) to your lineup.')
    return redirect('cart')


def update_cart(request, item_id):
    if request.method != 'POST':
        return redirect('cart')

    cart_record = _get_cart(request)
    item = get_object_or_404(cart_record.items.select_related('jersey'), pk=item_id)
    try:
        quantity = int(request.POST.get('quantity', ''))
    except (TypeError, ValueError):
        quantity = 0

    stock = _available_stock(item.jersey, item.size)
    if quantity < 1 or quantity > stock:
        messages.error(request, f'Quantity must be between 1 and {stock}.')
    else:
        item.quantity = quantity
        item.unit_price = item.jersey.price
        item.save(update_fields=['quantity', 'unit_price'])
        messages.success(request, 'Cart updated.')

    return redirect('cart')


def remove_from_cart(request, item_id):
    if request.method != 'POST':
        return redirect('cart')
    cart_record = _get_cart(request)
    item = cart_record.items.filter(pk=item_id).select_related('jersey').first()
    if item:
        name = f"{item.jersey.name} (Size {item.size})"
        item.delete()
        messages.info(request, f'"{name}" removed from your lineup.', extra_tags='delete')
    else:
        messages.info(request, 'Item removed from your cart.', extra_tags='delete')
    return redirect('cart')


@login_required
def checkout(request):
    cart_record = _get_cart(request)
    items = list(cart_record.items.select_related('jersey').all())
    if not items:
        messages.error(request, 'Your cart is empty.')
        return redirect('cart')

    total = sum((item.jersey.price * item.quantity for item in items), Decimal('0.00'))
    profile = getattr(request.user, 'userprofile', None)

    if request.method == 'POST':
        address = request.POST.get('shipping_address', '').strip()
        method = request.POST.get('payment_method', 'Cash on delivery').strip()
        phone = request.POST.get('phone', '').strip()

        if not address:
            messages.error(request, 'Please provide a valid shipping address.')
            return render(request, 'store/checkout.html', {
                'items': items,
                'total': total,
                'address': address,
                'phone': phone,
            })

        allowed_methods = {'Cash on delivery', 'Manual transfer', 'UPI / Net Banking'}
        if method not in allowed_methods:
            messages.error(request, 'Choose a supported payment method.')
            return redirect('checkout')

        try:
            with transaction.atomic():
                locked_items = list(cart_record.items.select_related('jersey').all())
                if not locked_items:
                    raise ValueError('Your cart is empty.')

                order_total = Decimal('0.00')

                # Re-validate stock for each item
                for item in locked_items:
                    jersey = Jersey.objects.select_for_update().get(pk=item.jersey_id)
                    size_record = ProductSize.objects.select_for_update().filter(jersey=jersey, size=item.size).first()
                    stock = size_record.stock if size_record else (
                        jersey.stock_quantity if not jersey.sizes.exists() and item.size == jersey.size else 0
                    )

                    if not jersey.is_active or item.quantity > stock:
                        raise ValueError(f'Insufficient stock for {jersey.name}, size {item.size}.')
                    order_total += jersey.price * item.quantity

                order = Order.objects.create(
                    user=request.user,
                    total_amount=order_total,
                    total_cost=order_total,
                    shipping_address=address,
                    status='Pending',
                )

                # Deduct stock and create order items
                for item in locked_items:
                    jersey = Jersey.objects.select_for_update().get(pk=item.jersey_id)
                    size_record = ProductSize.objects.select_for_update().filter(jersey=jersey, size=item.size).first()
                    if size_record:
                        changed = ProductSize.objects.filter(
                            pk=size_record.pk, stock__gte=item.quantity
                        ).update(stock=F('stock') - item.quantity)
                    else:
                        changed = Jersey.objects.filter(
                            pk=jersey.pk, stock_quantity__gte=item.quantity
                        ).update(stock_quantity=F('stock_quantity') - item.quantity)

                    if changed != 1:
                        raise ValueError(f'Insufficient stock for {jersey.name}, size {item.size}.')

                    OrderItem.objects.create(
                        order=order,
                        jersey=jersey,
                        size=item.size,
                        quantity=item.quantity,
                        price=jersey.price,
                        unit_price=jersey.price,
                    )

                Payment.objects.create(
                    order=order,
                    payment_method=method,
                    amount=order_total,
                    payment_status='Pending',
                )

                cart_record.items.all().delete()

                if profile:
                    if not profile.shipping_address or address != profile.shipping_address:
                        profile.shipping_address = address
                    if phone and not profile.phone:
                        profile.phone = phone
                    profile.save()

        except (ValueError, Jersey.DoesNotExist) as error:
            messages.error(request, str(error))
            return redirect('cart')

        messages.success(request, f'Order #{order.order_number or order.pk} placed successfully!')
        return redirect('order_detail', order_id=order.pk)

    initial_address = profile.shipping_address if profile else ''
    initial_phone = profile.phone if profile else ''

    return render(request, 'store/checkout.html', {
        'items': items,
        'total': total,
        'address': initial_address,
        'phone': initial_phone,
    })


# --------------------------------------------------------------------------
# Customer Orders & Account
# --------------------------------------------------------------------------

@login_required
def order_list(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'store/order_list.html', {'orders': orders})


@login_required
def order_detail(request, order_id):
    order_query = Order.objects.prefetch_related('items__jersey', 'payment')
    if not request.user.is_staff:
        order_query = order_query.filter(user=request.user)
    order = get_object_or_404(order_query, pk=order_id)

    items = [
        {'item': item, 'subtotal': (item.price or item.unit_price) * item.quantity}
        for item in order.items.all()
    ]
    return render(request, 'store/order_detail.html', {'order': order, 'items': items})


@login_required
def order_invoice(request, order_id):
    order_query = Order.objects.prefetch_related('items__jersey', 'payment').select_related('user__userprofile')
    if not request.user.is_staff:
        order_query = order_query.filter(user=request.user)
    order = get_object_or_404(order_query, pk=order_id)

    items = []
    subtotal = Decimal('0.00')
    for item in order.items.all():
        rate = item.price if item.price > 0 else item.unit_price
        line_total = rate * item.quantity
        subtotal += line_total
        items.append({
            'item': item,
            'rate': rate,
            'subtotal': line_total,
        })

    # Build invoice metadata
    tax_rate = Decimal('0.00')   # GST / tax can be added later
    tax_amount = (subtotal * tax_rate / 100).quantize(Decimal('0.01'))
    grand_total = subtotal + tax_amount

    profile = getattr(order.user, 'userprofile', None)

    return render(request, 'store/invoice.html', {
        'order': order,
        'items': items,
        'subtotal': subtotal,
        'tax_rate': tax_rate,
        'tax_amount': tax_amount,
        'grand_total': grand_total,
        'profile': profile,
    })


@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=profile)
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        if form.is_valid():
            request.user.first_name = first_name
            request.user.last_name = last_name
            request.user.save(update_fields=['first_name', 'last_name'])
            form.save()
            messages.success(request, 'Profile details updated.')
            return redirect('profile')
    else:
        form = UserProfileForm(instance=profile, initial={
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
        })
    return render(request, 'store/profile.html', {'form': form})


def register(request):
    form = RegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        guest_session_key = request.session.session_key
        user = form.save()
        login(request, user)
        _merge_guest_cart(user, guest_session_key)
        messages.success(request, 'Account created! Welcome to Star Sports.')
        return redirect('home')
    return render(request, 'store/register.html', {'form': form})


class StoreLoginView(LoginView):
    template_name = 'store/login.html'

    def form_valid(self, form):
        guest_session_key = self.request.session.session_key
        response = super().form_valid(form)
        _merge_guest_cart(self.request.user, guest_session_key)
        messages.success(self.request, f'Welcome back, {self.request.user.first_name or self.request.user.username}!')
        return response


# --------------------------------------------------------------------------
# Admin Portal
# --------------------------------------------------------------------------

@user_passes_test(_is_staff_user, login_url='login')
def staff_dashboard(request):
    total_orders = Order.objects.count()
    pending_orders = Order.objects.filter(status='Pending').count()
    total_revenue = Order.objects.filter(
        status__in=['Delivered', 'Processing', 'Shipped']
    ).aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')

    active_jerseys = Jersey.objects.filter(is_active=True).count()
    categories_count = Category.objects.count()

    recent_orders = Order.objects.select_related('user', 'payment').order_by('-created_at')[:8]
    low_stock_sizes = ProductSize.objects.select_related('jersey').filter(stock__lte=5).order_by('stock')[:10]

    return render(request, 'store/admin/dashboard.html', {
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'total_revenue': total_revenue,
        'active_jerseys': active_jerseys,
        'categories_count': categories_count,
        'recent_orders': recent_orders,
        'low_stock_sizes': low_stock_sizes,
    })


@user_passes_test(_is_staff_user, login_url='login')
def staff_categories(request):
    categories = Category.objects.annotate(jerseys_total=Count('jerseys')).order_by('name')
    form = CategoryForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        cat = form.save()
        messages.success(request, f'Category "{cat.name}" created.')
        return redirect('staff_categories')

    return render(request, 'store/admin/category_list.html', {
        'categories': categories,
        'form': form,
    })


@user_passes_test(_is_staff_user, login_url='login')
def staff_category_edit(request, category_id):
    category = get_object_or_404(Category, pk=category_id)
    form = CategoryForm(request.POST or None, instance=category)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Category "{category.name}" updated.')
        return redirect('staff_categories')
    return render(request, 'store/admin/category_form.html', {
        'category': category,
        'form': form,
    })


@user_passes_test(_is_staff_user, login_url='login')
def staff_category_delete(request, category_id):
    category = get_object_or_404(Category, pk=category_id)
    if request.method == 'POST':
        category.is_active = not category.is_active
        category.save(update_fields=['is_active'])
        status_text = 'activated' if category.is_active else 'deactivated'
        messages.success(request, f'Category "{category.name}" {status_text}.')
    return redirect('staff_categories')


@user_passes_test(_is_staff_user, login_url='login')
def staff_jerseys(request):
    jerseys = Jersey.objects.select_related('category_record').prefetch_related('sizes').order_by('-created_at')
    categories = Category.objects.all().order_by('name')

    cat_filter = request.GET.get('category', '').strip()
    search_q = request.GET.get('q', '').strip()

    if cat_filter:
        jerseys = jerseys.filter(category_record_id=cat_filter)
    if search_q:
        jerseys = jerseys.filter(
            Q(name__icontains=search_q) | Q(team__icontains=search_q)
        )

    return render(request, 'store/admin/jersey_list.html', {
        'jerseys': jerseys,
        'categories': categories,
        'selected_category': cat_filter,
        'search_q': search_q,
    })


@user_passes_test(_is_staff_user, login_url='login')
def staff_jersey_add(request):
    if request.method == 'POST':
        form = JerseyForm(request.POST)
        if form.is_valid():
            jersey = form.save(commit=False)
            if jersey.category_record:
                jersey.sport = jersey.category_record.name
                jersey.category = jersey.category_record.name
            jersey.save()

            # Create default sizes with submitted stock
            sizes_list = ['S', 'M', 'L', 'XL', 'XXL']
            total_stock = 0
            for sz in sizes_list:
                qty_str = request.POST.get(f'stock_{sz}', '0')
                try:
                    qty = max(0, int(qty_str))
                except ValueError:
                    qty = 0
                ProductSize.objects.create(jersey=jersey, size=sz, stock=qty)
                total_stock += qty

            jersey.stock_quantity = total_stock
            jersey.save(update_fields=['stock_quantity'])

            messages.success(request, f'Jersey "{jersey.name}" added with size matrix.')
            return redirect('staff_jerseys')
    else:
        form = JerseyForm()

    return render(request, 'store/admin/jersey_form.html', {
        'form': form,
        'is_new': True,
    })


@user_passes_test(_is_staff_user, login_url='login')
def staff_jersey_edit(request, jersey_id):
    jersey = get_object_or_404(Jersey, pk=jersey_id)
    if request.method == 'POST':
        form = JerseyForm(request.POST, instance=jersey)
        if form.is_valid():
            j = form.save(commit=False)
            if j.category_record:
                j.sport = j.category_record.name
                j.category = j.category_record.name
            j.save()

            # Update size matrix
            for ps in jersey.sizes.all():
                qty_val = request.POST.get(f'size_stock_{ps.pk}')
                if qty_val is not None:
                    try:
                        ps.stock = max(0, int(qty_val))
                        ps.save(update_fields=['stock'])
                    except ValueError:
                        pass

            jersey.stock_quantity = sum(s.stock for s in jersey.sizes.all())
            jersey.save(update_fields=['stock_quantity'])

            messages.success(request, f'Jersey "{jersey.name}" updated.')
            return redirect('staff_jerseys')
    else:
        form = JerseyForm(instance=jersey)

    sizes = jersey.sizes.all().order_by('size')
    return render(request, 'store/admin/jersey_form.html', {
        'form': form,
        'jersey': jersey,
        'sizes': sizes,
        'is_new': False,
    })


@user_passes_test(_is_staff_user, login_url='login')
def staff_jersey_toggle(request, jersey_id):
    jersey = get_object_or_404(Jersey, pk=jersey_id)
    if request.method == 'POST':
        jersey.is_active = not jersey.is_active
        jersey.save(update_fields=['is_active'])
        status_text = 'activated' if jersey.is_active else 'deactivated'
        messages.success(request, f'Jersey "{jersey.name}" {status_text}.')
    return redirect('staff_jerseys')


@user_passes_test(_is_staff_user, login_url='login')
def staff_jersey_delete(request, jersey_id):
    jersey = get_object_or_404(Jersey, pk=jersey_id)
    if request.method == 'POST':
        name = f"{jersey.team} - {jersey.name}"
        jersey.delete()
        messages.success(request, f'Jersey "{name}" has been permanently deleted.', extra_tags='delete')
    return redirect('staff_jerseys')


@user_passes_test(_is_staff_user, login_url='login')
def staff_stock(request):
    jerseys = Jersey.objects.filter(is_active=True).prefetch_related('sizes').order_by('name')

    if request.method == 'POST':
        size_id = request.POST.get('size_id')
        new_stock = request.POST.get('stock')
        if size_id and new_stock is not None:
            try:
                ps = ProductSize.objects.get(pk=size_id)
                ps.stock = max(0, int(new_stock))
                ps.save(update_fields=['stock'])
                ps.jersey.stock_quantity = sum(s.stock for s in ps.jersey.sizes.all())
                ps.jersey.save(update_fields=['stock_quantity'])
                messages.success(request, f'Stock for {ps.jersey.name} ({ps.size}) updated to {ps.stock}.')
            except (ProductSize.DoesNotExist, ValueError):
                messages.error(request, 'Invalid stock update request.')
        return redirect('staff_stock')

    return render(request, 'store/admin/stock_management.html', {
        'jerseys': jerseys,
    })


@user_passes_test(_is_staff_user, login_url='login')
def manage_orders(request):
    orders = Order.objects.select_related('user', 'payment').prefetch_related('items__jersey').order_by('-created_at')

    status_filter = request.GET.get('status', '').strip()
    search_q = request.GET.get('q', '').strip()

    if status_filter:
        orders = orders.filter(status=status_filter)
    if search_q:
        orders = orders.filter(
            Q(order_number__icontains=search_q)
            | Q(user__username__icontains=search_q)
            | Q(user__email__icontains=search_q)
            | Q(shipping_address__icontains=search_q)
        )

    if request.method == 'POST':
        order = get_object_or_404(Order, pk=request.POST.get('order_id'))
        status = request.POST.get('status')
        valid_statuses = {'Pending', 'Processing', 'Shipped', 'Delivered', 'Cancelled'}
        if status in valid_statuses:
            order.status = status
            order.save(update_fields=['status', 'updated_at'])
            messages.success(request, f'Order {order.order_number or order.pk} status updated to {status}.')
        return redirect(request.META.get('HTTP_REFERER', 'manage_orders'))

    return render(request, 'store/manage_orders.html', {
        'orders': orders,
        'status_filter': status_filter,
        'search_q': search_q,
    })


@user_passes_test(_is_staff_user, login_url='login')
def staff_payments(request):
    payments = Payment.objects.select_related('order__user').order_by('-created_at')

    status_filter = request.GET.get('status', '').strip()
    if status_filter:
        payments = payments.filter(payment_status=status_filter)

    if request.method == 'POST':
        payment_id = request.POST.get('payment_id')
        new_status = request.POST.get('payment_status')
        if payment_id and new_status in {'Pending', 'Completed', 'Failed', 'Refunded'}:
            payment = get_object_or_404(Payment, pk=payment_id)
            payment.payment_status = new_status
            payment.save(update_fields=['payment_status'])
            messages.success(request, f'Payment #{payment.pk} updated to {new_status}.')
        return redirect('staff_payments')

    return render(request, 'store/admin/payment_list.html', {
        'payments': payments,
        'status_filter': status_filter,
    })