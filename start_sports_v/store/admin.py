from django.contrib import admin

from .models import (
    Cart,
    CartItem,
    Category,
    Jersey,
    Order,
    OrderItem,
    Payment,
    ProductSize,
    UserProfile,
)


class ProductSizeInline(admin.TabularInline):
    model = ProductSize
    extra = 1


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('jersey', 'size', 'quantity', 'price', 'unit_price')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'is_active', 'jersey_count')
    prepopulated_fields = {'slug': ('name',)}
    list_filter = ('is_active',)
    search_fields = ('name',)


@admin.register(Jersey)
class JerseyAdmin(admin.ModelAdmin):
    list_display = ('name', 'team', 'category_record', 'price', 'total_stock', 'is_active')
    list_filter = ('category_record', 'is_active')
    search_fields = ('name', 'team', 'description')
    inlines = (ProductSizeInline,)


@admin.register(ProductSize)
class ProductSizeAdmin(admin.ModelAdmin):
    list_display = ('jersey', 'size', 'stock')
    list_filter = ('size', 'jersey__category_record')
    search_fields = ('jersey__name', 'jersey__team')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'user', 'total_amount', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('order_number', 'user__username', 'user__email')
    readonly_fields = ('order_number', 'created_at')
    inlines = (OrderItemInline,)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('order', 'amount', 'payment_method', 'payment_status', 'transaction_id', 'payment_date')
    list_filter = ('payment_method', 'payment_status', 'payment_date')
    search_fields = ('transaction_id', 'order__order_number')
    readonly_fields = ('created_at',)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'phone', 'created_at')
    list_filter = ('role',)
    search_fields = ('user__username', 'user__email', 'phone')


admin.site.register(Cart)
admin.site.register(CartItem)
admin.site.register(OrderItem)
