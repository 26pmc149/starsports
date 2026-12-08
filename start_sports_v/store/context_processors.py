from django.db.models import Sum

from .models import Cart, Category


def cart_context(request):
    if request.user.is_authenticated:
        cart = getattr(request.user, 'cart', None)
        count = cart.items.aggregate(total=Sum('quantity'))['total'] if cart else 0
        is_staff_user = (
            request.user.is_staff
            or request.user.is_superuser
            or (hasattr(request.user, 'userprofile') and request.user.userprofile.role == 'Admin')
        )
    else:
        session_key = request.session.session_key
        cart = Cart.objects.filter(session_key=session_key, user=None).first() if session_key else None
        count = cart.items.aggregate(total=Sum('quantity'))['total'] if cart else sum(request.session.get('cart', {}).values())
        is_staff_user = False

    active_categories = Category.objects.filter(is_active=True).order_by('name')[:6]

    return {
        'cart_count': count or 0,
        'nav_categories': active_categories,
        'is_store_staff': is_staff_user,
    }