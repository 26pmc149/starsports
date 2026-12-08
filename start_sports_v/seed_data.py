import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'start_sports.settings')
django.setup()

from decimal import Decimal
from django.contrib.auth import get_user_model
from django.utils import timezone
from store.models import Category, Jersey, ProductSize, Order, OrderItem, Payment, UserProfile, Cart

User = get_user_model()


def seed():
    print("--- Starting Star Sports Database Seed ---")

    # 1. Categories
    categories_data = [
        {
            'name': 'Football',
            'slug': 'football',
            'description': 'Official match and stadium jerseys from Europe, South America, and national teams.',
        },
        {
            'name': 'Basketball',
            'slug': 'basketball',
            'description': 'Authentic NBA Association, Icon, and City Edition hardwood jerseys.',
        },
        {
            'name': 'Cricket',
            'slug': 'cricket',
            'description': 'Official international team ODI, Test, and T20 championship match kits.',
        },
        {
            'name': 'Baseball',
            'slug': 'baseball',
            'description': 'Classic MLB home and away button-front pinstripe jerseys.',
        },
        {
            'name': 'Motorsport',
            'slug': 'motorsport',
            'description': 'Official Formula 1 and rally paddock team wear and racing jerseys.',
        },
    ]

    category_map = {}
    for c_data in categories_data:
        cat, _ = Category.objects.get_or_create(
            name=c_data['name'],
            defaults={'slug': c_data['slug'], 'description': c_data['description'], 'is_active': True}
        )
        cat.slug = c_data['slug']
        cat.description = c_data['description']
        cat.is_active = True
        cat.save()
        category_map[c_data['name']] = cat
        print(f"  Category verified: {cat.name}")

    # 2. Jerseys
    jerseys_data = [
        {
            'name': 'Home Kit 2026/27',
            'team': 'Real Madrid',
            'category': category_map['Football'],
            'sport': 'Football',
            'price': Decimal('7499.00'),
            'image_url': 'https://images.unsplash.com/photo-1526232761682-d26e03ac148e?auto=format&fit=crop&w=800&q=85',
            'description': 'Official Real Madrid Home Kit featuring AEROREADY breathable fabric, gold embroidered crest, and tailored athletic fit.',
            'sizes': {'S': 12, 'M': 25, 'L': 18, 'XL': 10, 'XXL': 5},
        },
        {
            'name': 'Away Strip 2026',
            'team': 'Manchester City',
            'category': category_map['Football'],
            'sport': 'Football',
            'price': Decimal('6999.00'),
            'image_url': 'https://images.unsplash.com/photo-1508098682722-e99c43a406b2?auto=format&fit=crop&w=800&q=85',
            'description': 'Official Manchester City Away Strip. High-stretch, moisture-wicking dryCELL technology with modern graphic tribute.',
            'sizes': {'S': 8, 'M': 20, 'L': 15, 'XL': 8, 'XXL': 3},
        },
        {
            'name': 'Blaugrana Home Kit',
            'team': 'FC Barcelona',
            'category': category_map['Football'],
            'sport': 'Football',
            'price': Decimal('7299.00'),
            'image_url': 'https://images.unsplash.com/photo-1579952363873-27f3bade9f55?auto=format&fit=crop&w=800&q=85',
            'description': 'Iconic deep red and blue stripes celebrating Catalan football heritage. Lightweight Dri-FIT ADV fabric.',
            'sizes': {'S': 10, 'M': 18, 'L': 14, 'XL': 6, 'XXL': 2},
        },
        {
            'name': 'Icon Edition Gold',
            'team': 'Los Angeles Lakers',
            'category': category_map['Basketball'],
            'sport': 'Basketball',
            'price': Decimal('7999.00'),
            'image_url': 'https://images.unsplash.com/photo-1518407613690-d9fc990e795f?auto=format&fit=crop&w=800&q=85',
            'description': 'Official Lakers Icon Edition gold jersey with Dri-FIT moisture-wicking technology and heat-applied twill details.',
            'sizes': {'S': 5, 'M': 14, 'L': 22, 'XL': 15, 'XXL': 8},
        },
        {
            'name': 'City Edition Royal',
            'team': 'Golden State Warriors',
            'category': category_map['Basketball'],
            'sport': 'Basketball',
            'price': Decimal('7799.00'),
            'image_url': 'https://images.unsplash.com/photo-1546519638-68e109498ffc?auto=format&fit=crop&w=800&q=85',
            'description': 'San Francisco commemorative City Edition jersey featuring the iconic bay cable bridge emblem.',
            'sizes': {'S': 6, 'M': 16, 'L': 19, 'XL': 10, 'XXL': 4},
        },
        {
            'name': 'ODI World Championship Jersey',
            'team': 'India National Team',
            'category': category_map['Cricket'],
            'sport': 'Cricket',
            'price': Decimal('5999.00'),
            'image_url': 'https://images.unsplash.com/photo-1540747913346-19e32dc3e97e?auto=format&fit=crop&w=800&q=85',
            'description': 'Authentic Team India blue jersey with tricolor collar accents, laser ventilation eyelets, and athletic stretch knit.',
            'sizes': {'S': 4, 'M': 10, 'L': 12, 'XL': 6, 'XXL': 2},
        },
        {
            'name': 'Baggy Green Matchday Kit',
            'team': 'Australia Cricket',
            'category': category_map['Cricket'],
            'sport': 'Cricket',
            'price': Decimal('5799.00'),
            'image_url': 'https://images.unsplash.com/photo-1531415074968-036ba1b575da?auto=format&fit=crop&w=800&q=85',
            'description': 'Australian national gold and deep green match jersey engineered for high-heat performance.',
            'sizes': {'S': 7, 'M': 15, 'L': 11, 'XL': 5, 'XXL': 2},
        },
        {
            'name': 'Classic Home Pinstripe',
            'team': 'New York Yankees',
            'category': category_map['Baseball'],
            'sport': 'Baseball',
            'price': Decimal('6499.00'),
            'image_url': 'https://images.unsplash.com/photo-1508344928928-7165b67de128?auto=format&fit=crop&w=800&q=85',
            'description': 'Timeless Yankees classic home button-down pinstripe jersey with embroidered interlocking NY crest.',
            'sizes': {'S': 3, 'M': 8, 'L': 10, 'XL': 4, 'XXL': 2},
        },
        {
            'name': 'Paddock Racing Team Jersey',
            'team': 'Red Bull Racing F1',
            'category': category_map['Motorsport'],
            'sport': 'Motorsport',
            'price': Decimal('8499.00'),
            'image_url': 'https://images.unsplash.com/photo-1568605117036-5fe5e7bab0b7?auto=format&fit=crop&w=800&q=85',
            'description': 'Official Formula 1 paddock technical jersey with sponsor heat-transfers and dynamic aerodynamic trim.',
            'sizes': {'S': 5, 'M': 12, 'L': 14, 'XL': 8, 'XXL': 3},
        },
    ]

    for j_data in jerseys_data:
        jersey, created = Jersey.objects.get_or_create(
            name=j_data['name'],
            team=j_data['team'],
            defaults={
                'category_record': j_data['category'],
                'sport': j_data['sport'],
                'category': j_data['category'].name,
                'price': j_data['price'],
                'image_url': j_data['image_url'],
                'description': j_data['description'],
                'is_active': True,
                'stock_quantity': sum(j_data['sizes'].values()),
            }
        )
        # Update existing
        jersey.category_record = j_data['category']
        jersey.sport = j_data['sport']
        jersey.price = j_data['price']
        jersey.image_url = j_data['image_url']
        jersey.description = j_data['description']
        jersey.is_active = True
        jersey.stock_quantity = sum(j_data['sizes'].values())
        jersey.save()

        # Seed sizes and stock
        for size_str, stock_qty in j_data['sizes'].items():
            ps, _ = ProductSize.objects.get_or_create(
                jersey=jersey,
                size=size_str,
                defaults={'stock': stock_qty}
            )
            ps.stock = stock_qty
            ps.save()

        print(f"  Jersey seeded: {jersey.team} - {jersey.name} ({len(j_data['sizes'])} sizes)")

    # 3. Create Sample Customer User
    customer, created = User.objects.get_or_create(
        username='john_doe',
        defaults={
            'email': 'john@example.com',
            'first_name': 'John',
            'last_name': 'Doe',
        }
    )
    customer.set_password('Customer123!')
    customer.email = 'john@example.com'
    customer.first_name = 'John'
    customer.last_name = 'Doe'
    customer.save()

    profile, _ = UserProfile.objects.get_or_create(
        user=customer,
        defaults={
            'role': 'Customer',
            'user_type': 'Customer',
            'phone': '+91 98765 43210',
            'shipping_address': 'Flat 402, High Court Enclave, M.G. Road, Bangalore, Karnataka 560001',
        }
    )
    profile.role = 'Customer'
    profile.user_type = 'Customer'
    profile.save()
    print("  Customer account ready: username='john_doe', password='Customer123!'")

    # 4. Create Sample Administrator User
    admin_user, created = User.objects.get_or_create(
        username='admin',
        defaults={
            'email': 'admin@starsports.com',
            'first_name': 'Admin',
            'last_name': 'User',
            'is_staff': True,
            'is_superuser': True,
        }
    )
    admin_user.set_password('Admin123!')
    admin_user.is_staff = True
    admin_user.is_superuser = True
    admin_user.email = 'admin@starsports.com'
    admin_user.save()

    admin_profile, _ = UserProfile.objects.get_or_create(
        user=admin_user,
        defaults={
            'role': 'Admin',
            'user_type': 'Admin',
            'phone': '+91 90000 12345',
            'shipping_address': 'Star Sports HQ, Stadium Road, Mumbai 400001',
        }
    )
    admin_profile.role = 'Admin'
    admin_profile.user_type = 'Admin'
    admin_profile.save()
    print("  Administrator account ready: username='admin', password='Admin123!'")

    # 5. Create Sample Orders and Payments
    first_jersey = Jersey.objects.filter(team='Real Madrid').first() or Jersey.objects.first()
    second_jersey = Jersey.objects.filter(team='Los Angeles Lakers').first() or Jersey.objects.last()

    if not Order.objects.filter(user=customer).exists():
        now = timezone.now()
        # Order 1: Delivered
        o1 = Order.objects.create(
            user=customer,
            total_amount=Decimal('7499.00'),
            total_cost=Decimal('7499.00'),
            status='Delivered',
            shipping_address=profile.shipping_address,
            created_at=now,
        )
        OrderItem.objects.create(
            order=o1,
            jersey=first_jersey,
            size='L',
            quantity=1,
            price=first_jersey.price,
            unit_price=first_jersey.price,
        )
        Payment.objects.create(
            order=o1,
            amount=o1.total_amount,
            payment_method='UPI / Net Banking',
            transaction_id='TXN-UPI-20261024-001',
            payment_status='Completed',
            payment_date=now,
        )

        # Order 2: Processing
        o2 = Order.objects.create(
            user=customer,
            total_amount=Decimal('7999.00'),
            total_cost=Decimal('7999.00'),
            status='Processing',
            shipping_address=profile.shipping_address,
            created_at=now,
        )
        OrderItem.objects.create(
            order=o2,
            jersey=second_jersey,
            size='M',
            quantity=1,
            price=second_jersey.price,
            unit_price=second_jersey.price,
        )
        Payment.objects.create(
            order=o2,
            amount=o2.total_amount,
            payment_method='Cash on delivery',
            transaction_id='TXN-COD-20261024-002',
            payment_status='Pending',
            payment_date=now,
        )
        print("  Sample orders and payments created.")

    print("--- Star Sports Database Seed Finished Successfully! ---")


if __name__ == '__main__':
    seed()
