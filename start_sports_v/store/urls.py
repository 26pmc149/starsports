from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    # Customer / Catalogue Routes
    path('', views.home, name='home'),
    path('guest/', views.guest_landing, name='guest_landing'),
    path('catalogue/', views.catalogue, name='catalogue'),
    path('category/<slug:sport>/', views.category, name='category'),
    path('jersey/<int:jersey_id>/', views.jersey_detail, name='jersey_detail'),
    path('wishlist/', views.wishlist, name='wishlist'),
    path('wishlist/toggle/<int:jersey_id>/', views.toggle_wishlist, name='toggle_wishlist'),

    # Shopping Cart & Checkout
    path('cart/', views.cart, name='cart'),
    path('cart/add/<int:jersey_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/update/<int:item_id>/', views.update_cart, name='update_cart'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('checkout/', views.checkout, name='checkout'),

    # Customer Account & Orders
    path('orders/', views.order_list, name='order_list'),
    path('orders/<int:order_id>/', views.order_detail, name='order_detail'),
    path('orders/<int:order_id>/invoice/', views.order_invoice, name='order_invoice'),
    path('profile/', views.profile_view, name='profile'),
    path('login/', views.StoreLoginView.as_view(), name='login'),
    path('register/', views.register, name='register'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    # Staff / Admin Portal Routes
    path('staff/', views.staff_dashboard, name='staff_dashboard'),
    path('staff/orders/', views.manage_orders, name='manage_orders'),
    path('staff/categories/', views.staff_categories, name='staff_categories'),
    path('staff/categories/<int:category_id>/edit/', views.staff_category_edit, name='staff_category_edit'),
    path('staff/categories/<int:category_id>/delete/', views.staff_category_delete, name='staff_category_delete'),
    path('staff/jerseys/', views.staff_jerseys, name='staff_jerseys'),
    path('staff/jerseys/new/', views.staff_jersey_add, name='staff_jersey_add'),
    path('staff/jerseys/<int:jersey_id>/edit/', views.staff_jersey_edit, name='staff_jersey_edit'),
    path('staff/jerseys/<int:jersey_id>/toggle/', views.staff_jersey_toggle, name='staff_jersey_toggle'),
    path('staff/jerseys/<int:jersey_id>/delete/', views.staff_jersey_delete, name='staff_jersey_delete'),
    path('staff/stock/', views.staff_stock, name='staff_stock'),
    path('staff/payments/', views.staff_payments, name='staff_payments'),
]