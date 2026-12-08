import uuid
from decimal import Decimal

from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class UserProfile(models.Model):
    """
    SRS Table 1: users (extends Django User with role, phone, and shipping address)
    """
    ROLE_CHOICES = [
        ('Customer', 'Customer'),
        ('Admin', 'Admin'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='userprofile')
    role = models.CharField(max_length=20, default='Customer', choices=ROLE_CHOICES)
    user_type = models.CharField(max_length=20, default='Customer')
    phone = models.CharField(max_length=20, blank=True)
    shipping_address = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.user.username} ({self.role})"

    def save(self, *args, **kwargs):
        if not self.role and self.user_type:
            self.role = self.user_type
        elif self.role and not self.user_type:
            self.user_type = self.role
        super().save(*args, **kwargs)


class Category(models.Model):
    """
    SRS Table 2: category (organizes jerseys into sports/leagues)
    """
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=110, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'categories'

    def __str__(self):
        return self.name

    @property
    def jersey_count(self):
        return self.jerseys.filter(is_active=True).count()


class Jersey(models.Model):
    """
    SRS Table 3: jersey (catalogue items)
    """
    name = models.CharField(max_length=150)
    team = models.CharField(max_length=100)
    category_record = models.ForeignKey(
        Category, null=True, blank=True, on_delete=models.SET_NULL, related_name='jerseys'
    )
    # Legacy/compatibility fields
    sport = models.CharField(max_length=50, blank=True)
    category = models.CharField(max_length=100, blank=True)
    size = models.CharField(max_length=10, blank=True, default='M')
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock_quantity = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    image = models.CharField(max_length=500, blank=True, default='')
    image_url = models.URLField(max_length=500, blank=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at', 'name']

    def __str__(self):
        return f"{self.team} - {self.name}"

    @property
    def category_name(self):
        if self.category_record:
            return self.category_record.name
        return self.category or self.sport or 'General'

    @property
    def category_slug(self):
        if self.category_record:
            return self.category_record.slug
        return (self.category or self.sport or 'general').lower().replace(' ', '-')

    @property
    def display_image(self):
        if self.image_url:
            return self.image_url
        if self.image:
            return self.image
        cat = (self.sport or (self.category_record.name if self.category_record else '')).lower()
        if 'basket' in cat:
            return 'https://images.unsplash.com/photo-1518407613690-d9fc990e795f?auto=format&fit=crop&w=800&q=85'
        elif 'cricket' in cat:
            return 'https://images.unsplash.com/photo-1540747913346-19e32dc3e97e?auto=format&fit=crop&w=800&q=85'
        elif 'base' in cat:
            return 'https://images.unsplash.com/photo-1508344928928-7165b67de128?auto=format&fit=crop&w=800&q=85'
        return 'https://images.unsplash.com/photo-1526232761682-d26e03ac148e?auto=format&fit=crop&w=800&q=85'

    @property
    def total_stock(self):
        sizes = self.sizes.all()
        if sizes.exists():
            return sum(s.stock for s in sizes)
        return self.stock_quantity

    def save(self, *args, **kwargs):
        if self.category_record and not self.sport:
            self.sport = self.category_record.name
        if self.category_record and not self.category:
            self.category = self.category_record.name
        super().save(*args, **kwargs)


class ProductSize(models.Model):
    """
    SRS Table 4: product_size (sizes and stock per jersey)
    """
    jersey = models.ForeignKey(Jersey, related_name='sizes', on_delete=models.CASCADE)
    size = models.CharField(max_length=10)
    stock = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['size']
        constraints = [
            models.UniqueConstraint(fields=['jersey', 'size'], name='unique_jersey_product_size'),
        ]

    def __str__(self):
        return f"{self.jersey.name} - {self.size} ({self.stock} in stock)"


class Cart(models.Model):
    """
    SRS Table 5: cart (customer active shopping cart)
    """
    user = models.OneToOneField(User, null=True, blank=True, on_delete=models.CASCADE, related_name='cart')
    session_key = models.CharField(max_length=40, blank=True, db_index=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        owner = self.user.username if self.user else f"Guest ({self.session_key})"
        return f"Cart #{self.pk} - {owner}"

    @property
    def total_quantity(self):
        return sum(item.quantity for item in self.items.all())

    @property
    def total_price(self):
        return sum(item.subtotal for item in self.items.all())


class CartItem(models.Model):
    """
    SRS Table 6: cart_item (selected jerseys in cart with size and quantity)
    """
    cart = models.ForeignKey(Cart, related_name='items', on_delete=models.CASCADE)
    jersey = models.ForeignKey(Jersey, on_delete=models.CASCADE)
    size = models.CharField(max_length=10, blank=True)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    added_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['cart', 'jersey', 'size'], name='unique_cart_jersey_size'),
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name='cart_item_quantity_positive'),
        ]

    def __str__(self):
        return f"{self.quantity}x {self.jersey.name} ({self.size})"

    @property
    def subtotal(self):
        return self.unit_price * self.quantity


class Order(models.Model):
    """
    SRS Table 7: orders (submitted customer orders)
    """
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Processing', 'Processing'),
        ('Shipped', 'Shipped'),
        ('Delivered', 'Delivered'),
        ('Cancelled', 'Cancelled'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    order_number = models.CharField(max_length=30, unique=True, null=True, blank=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    total_cost = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    status = models.CharField(max_length=30, default='Pending', choices=STATUS_CHOICES)
    shipping_address = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Order {self.order_number or self.pk} ({self.user.username})"

    @property
    def orderitem_set(self):
        """Backward-compatibility for reverse relation"""
        return self.items

    def save(self, *args, **kwargs):
        if not self.total_amount and self.total_cost:
            self.total_amount = self.total_cost
        elif self.total_amount and not self.total_cost:
            self.total_cost = self.total_amount

        if not self.order_number:
            uid = uuid.uuid4().hex[:6].upper()
            now_str = timezone.now().strftime('%Y%m%d')
            self.order_number = f"SS-{now_str}-{uid}"
        super().save(*args, **kwargs)


class OrderItem(models.Model):
    """
    SRS Table 8: order_item (purchased jersey lines with locked purchase price)
    """
    order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE)
    jersey = models.ForeignKey(Jersey, on_delete=models.CASCADE)
    size = models.CharField(max_length=10, blank=True)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))

    def __str__(self):
        return f"{self.quantity}x {self.jersey.name} ({self.size})"

    @property
    def subtotal(self):
        rate = self.price if self.price > 0 else self.unit_price
        return rate * self.quantity

    def save(self, *args, **kwargs):
        if not self.price and self.unit_price:
            self.price = self.unit_price
        elif self.price and not self.unit_price:
            self.unit_price = self.price
        super().save(*args, **kwargs)


class Payment(models.Model):
    """
    SRS Table 9: payment (transaction records associated with orders)
    """
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Completed', 'Completed'),
        ('Failed', 'Failed'),
        ('Refunded', 'Refunded'),
    ]

    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='payment')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=50)
    transaction_id = models.CharField(max_length=100, blank=True)
    transaction_reference = models.CharField(max_length=100, blank=True)
    payment_status = models.CharField(max_length=30, default='Pending', choices=STATUS_CHOICES)
    payment_date = models.DateTimeField(default=timezone.now)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Payment #{self.pk} - {self.payment_method} ({self.payment_status})"

    def save(self, *args, **kwargs):
        if not self.transaction_id and not self.transaction_reference:
            ref = f"TXN-{uuid.uuid4().hex[:10].upper()}"
            self.transaction_id = ref
            self.transaction_reference = ref
        elif self.transaction_id and not self.transaction_reference:
            self.transaction_reference = self.transaction_id
        elif self.transaction_reference and not self.transaction_id:
            self.transaction_id = self.transaction_reference

        if not self.payment_date and self.paid_at:
            self.payment_date = self.paid_at
        elif self.payment_date and not self.paid_at:
            self.paid_at = self.payment_date

        super().save(*args, **kwargs)


class WishlistItem(models.Model):
    """
    Customer wishlist — saved jerseys for later purchase.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='wishlist_items')
    jersey = models.ForeignKey(Jersey, on_delete=models.CASCADE, related_name='wishlisted_by')
    added_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ['-added_at']
        constraints = [
            models.UniqueConstraint(fields=['user', 'jersey'], name='unique_user_wishlist_jersey'),
        ]

    def __str__(self):
        return f"{self.user.username} ♥ {self.jersey.name}"