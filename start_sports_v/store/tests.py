from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .forms import RegistrationForm
from .models import Cart, CartItem, Category, Jersey, Order, OrderItem, Payment, ProductSize, UserProfile, WishlistItem


class RegistrationFormTests(TestCase):
    def test_login_page_renders_cleanly(self):
        response = self.client.get('/login/')
        self.assertEqual(response.status_code, 200)

    def test_registration_page_uses_styled_form_and_displays_field_errors(self):
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'auth-form-card')
        self.assertContains(response, 'form-input')
        self.assertContains(response, 'btn-primary')

        response = self.client.post(reverse('register'), {
            'username': 'short',
            'email': 'invalid-email',
            'password1': 'short',
            'password2': 'short',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Username must be at least 8 characters long.')
        self.assertContains(response, 'Please enter a valid email address.')
        self.assertContains(response, 'Password must be at least 8 characters long.')

        response = self.client.post(reverse('register'), {
            'username': 'validuser2',
            'email': 'valid2@example.com',
            'password1': 'StrongPass123!',
            'password2': 'DifferentPass456!',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Passwords do not match.')

    def test_customer_can_log_out(self):
        user = get_user_model().objects.create_user(username='logoutuser1', password='StrongPass123!')
        self.client.force_login(user)

        response = self.client.post('/logout/')
        self.assertEqual(response.status_code, 302)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_valid_registration_saves_user_and_profile(self):
        form = RegistrationForm(data={
            'username': 'validuser1',
            'email': 'validuser1@example.com',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })

        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()

        self.assertTrue(get_user_model().objects.filter(username='validuser1').exists())
        self.assertEqual(user.email, 'validuser1@example.com')
        self.assertTrue(UserProfile.objects.filter(user=user).exists())

    def test_username_must_be_at_least_8_characters(self):
        form = RegistrationForm(data={
            'username': 'short',
            'email': 'valid@example.com',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })

        self.assertFalse(form.is_valid())
        self.assertIn('at least 8 characters', form.errors['username'][0].lower())

    def test_username_duplicate_error(self):
        get_user_model().objects.create_user(username='existinguser', email='existing@example.com', password='password123')
        form = RegistrationForm(data={
            'username': 'existinguser',
            'email': 'new@example.com',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('already taken', form.errors['username'][0].lower())

    def test_email_required_and_invalid_format(self):
        form_missing = RegistrationForm(data={
            'username': 'validuser2',
            'email': '',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })
        self.assertFalse(form_missing.is_valid())
        self.assertIn('email address is required', form_missing.errors['email'][0].lower())

        form_invalid = RegistrationForm(data={
            'username': 'validuser2',
            'email': 'not-an-email',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })
        self.assertFalse(form_invalid.is_valid())
        self.assertIn('enter a valid email address', form_invalid.errors['email'][0].lower())

    def test_email_duplicate_error(self):
        get_user_model().objects.create_user(username='user1', email='duplicate@example.com', password='password123')
        form = RegistrationForm(data={
            'username': 'user2_unique',
            'email': 'duplicate@example.com',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('already exists', form.errors['email'][0].lower())

    def test_password_must_be_at_least_8_characters(self):
        form = RegistrationForm(data={
            'username': 'validuser1',
            'email': 'valid@example.com',
            'password1': 'short',
            'password2': 'short',
        })

        self.assertFalse(form.is_valid())
        self.assertIn('at least 8 characters', form.errors['password1'][0].lower())

    def test_password_mismatch_error(self):
        form = RegistrationForm(data={
            'username': 'validuser1',
            'email': 'valid@example.com',
            'password1': 'StrongPass123!',
            'password2': 'DifferentPass123!',
        })

        self.assertFalse(form.is_valid())
        self.assertIn('do not match', form.errors['password2'][0].lower())


class ShoppingFlowTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='shopper001', email='shopper@example.com', password='StrongPass123!'
        )
        self.category = Category.objects.create(name='Football', slug='football')
        self.jersey = Jersey.objects.create(
            name='Home Kit', team='Test FC', sport='Football', category_record=self.category,
            size='M', price=Decimal('50.00'), stock_quantity=8,
        )
        self.size = ProductSize.objects.create(jersey=self.jersey, size='M', stock=3)

    def test_add_cart_rejects_unavailable_size(self):
        response = self.client.post(reverse('add_to_cart', args=[self.jersey.pk]), {
            'size': 'XL', 'quantity': '1',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(CartItem.objects.count(), 0)

    def test_add_cart_rejects_quantity_above_available_size_stock(self):
        self.client.post(reverse('add_to_cart', args=[self.jersey.pk]), {
            'size': 'M', 'quantity': '4',
        })
        self.assertEqual(CartItem.objects.count(), 0)

    def test_checkout_creates_order_payment_and_decrements_size_stock(self):
        cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=cart, jersey=self.jersey, size='M', quantity=2, unit_price=Decimal('45.00'))
        self.client.force_login(self.user)

        response = self.client.post(reverse('checkout'), {
            'shipping_address': '42 Test Street', 'payment_method': 'Cash on delivery',
        })

        order = Order.objects.get(user=self.user)
        item = OrderItem.objects.get(order=order)
        payment = Payment.objects.get(order=order)
        self.assertRedirects(response, reverse('order_detail', args=[order.pk]))
        self.assertEqual(order.total_amount, Decimal('100.00'))
        self.assertEqual(item.price, Decimal('50.00'))
        self.assertEqual(item.size, 'M')
        self.assertEqual(payment.payment_status, 'Pending')
        self.assertTrue(payment.transaction_id.startswith('TXN-'))
        self.size.refresh_from_db()
        self.assertEqual(self.size.stock, 1)
        self.assertFalse(cart.items.exists())

    def test_customer_cannot_view_another_users_order(self):
        other_user = get_user_model().objects.create_user(username='another001', password='StrongPass123!')
        order = Order.objects.create(user=other_user, total_amount=Decimal('10.00'), total_cost=Decimal('10.00'))
        self.client.force_login(self.user)

        response = self.client.get(reverse('order_detail', args=[order.pk]))
        self.assertEqual(response.status_code, 404)

    def test_customer_can_add_and_remove_jersey_from_wishlist(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse('toggle_wishlist', args=[self.jersey.pk]), {
            'next': reverse('catalogue'),
        })
        self.assertRedirects(response, reverse('catalogue'))
        self.assertTrue(WishlistItem.objects.filter(user=self.user, jersey=self.jersey).exists())

        response = self.client.post(reverse('toggle_wishlist', args=[self.jersey.pk]), {
            'next': reverse('catalogue'),
        })
        self.assertRedirects(response, reverse('catalogue'))
        self.assertFalse(WishlistItem.objects.filter(user=self.user, jersey=self.jersey).exists())

    def test_wishlist_requires_login_and_displays_saved_jerseys(self):
        response = self.client.get(reverse('wishlist'))
        self.assertRedirects(response, f'{reverse("login")}?next={reverse("wishlist")}')

        WishlistItem.objects.create(user=self.user, jersey=self.jersey)
        self.client.force_login(self.user)
        response = self.client.get(reverse('wishlist'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.jersey.name)

    def test_wishlist_form_uses_a_fresh_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)

        response = client.get(reverse('wishlist'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('no-store', response['Cache-Control'])
        token = response.context['csrf_token']

        post_response = client.post(
            reverse('toggle_wishlist', args=[self.jersey.pk]),
            {'csrfmiddlewaretoken': token, 'next': reverse('wishlist')},
        )

        self.assertEqual(post_response.status_code, 302)
        self.assertTrue(WishlistItem.objects.filter(user=self.user, jersey=self.jersey).exists())

    def test_guest_wishlist_star_opens_login_or_register_landing_page(self):
        response = self.client.get(reverse('catalogue'))

        self.assertContains(response, f'href="{reverse("guest_landing")}"')
        guest_response = self.client.get(reverse('guest_landing'))
        self.assertEqual(guest_response.status_code, 200)
        self.assertContains(guest_response, f'href="{reverse("login")}"')
        self.assertContains(guest_response, f'href="{reverse("register")}"')
        self.assertNotContains(guest_response, f'href="{reverse("catalogue")}"')

    def test_csrf_cookie_is_set_on_pages_without_forms(self):
        client = Client(enforce_csrf_checks=True)

        response = client.get(reverse('guest_landing'))

        self.assertEqual(response.status_code, 200)
        self.assertIn('csrftoken', response.cookies)

    def test_wishlist_redirect_rejects_external_next_url(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse('toggle_wishlist', args=[self.jersey.pk]), {
            'next': 'https://example.com',
        })

        self.assertRedirects(response, reverse('wishlist'))

    def test_staff_can_open_order_management(self):
        staff = get_user_model().objects.create_user(
            username='staffuser001', password='StrongPass123!', is_staff=True,
        )
        self.client.force_login(staff)

        response = self.client.get(reverse('manage_orders'))
        self.assertEqual(response.status_code, 200)

    def test_guest_cart_merges_into_customer_cart_after_login(self):
        guest_response = self.client.post(reverse('add_to_cart', args=[self.jersey.pk]), {
            'size': 'M', 'quantity': '1',
        })
        self.assertEqual(guest_response.status_code, 302)
        response = self.client.post(reverse('login'), {
            'username': self.user.username, 'password': 'StrongPass123!',
        })

        self.assertEqual(response.status_code, 302)
        cart = Cart.objects.get(user=self.user)
        self.assertEqual(cart.items.get().quantity, 1)
        self.assertFalse(Cart.objects.filter(user=None).exists())


class AdminPortalTests(TestCase):
    def setUp(self):
        self.staff_user = get_user_model().objects.create_user(
            username='adminstaff', email='admin@star.com', password='StrongPass123!', is_staff=True
        )
        UserProfile.objects.create(user=self.staff_user, role='Admin')

        self.customer_user = get_user_model().objects.create_user(
            username='regularcust', email='cust@star.com', password='StrongPass123!'
        )
        UserProfile.objects.create(user=self.customer_user, role='Customer')

        self.category = Category.objects.create(name='Football', slug='football')
        self.jersey = Jersey.objects.create(
            name='Away Kit', team='Madrid', category_record=self.category,
            price=Decimal('70.00'), stock_quantity=10,
        )
        self.size = ProductSize.objects.create(jersey=self.jersey, size='L', stock=10)

    def test_non_staff_redirected_from_staff_dashboard(self):
        self.client.force_login(self.customer_user)
        response = self.client.get(reverse('staff_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response['Location'])

    def test_staff_can_view_dashboard(self):
        self.client.force_login(self.staff_user)
        response = self.client.get(reverse('staff_dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Operations Dashboard')
        self.assertNotContains(response, 'My Orders')
        self.assertNotContains(response, 'Wishlist')

    def test_staff_can_view_and_create_categories(self):
        self.client.force_login(self.staff_user)
        response = self.client.get(reverse('staff_categories'))
        self.assertEqual(response.status_code, 200)

        post_res = self.client.post(reverse('staff_categories'), {
            'name': 'Basketball',
            'slug': 'basketball',
            'description': 'NBA kits',
            'is_active': True,
        })
        self.assertEqual(post_res.status_code, 302)
        self.assertTrue(Category.objects.filter(slug='basketball').exists())

    def test_staff_can_update_stock_in_matrix(self):
        self.client.force_login(self.staff_user)
        response = self.client.post(reverse('staff_stock'), {
            'size_id': self.size.pk,
            'stock': 25,
        })
        self.assertEqual(response.status_code, 302)
        self.size.refresh_from_db()
        self.assertEqual(self.size.stock, 25)

    def test_staff_can_update_payment_status(self):
        order = Order.objects.create(
            user=self.customer_user,
            total_amount=Decimal('70.00'),
            shipping_address='123 Test St',
        )
        payment = Payment.objects.create(
            order=order,
            amount=Decimal('70.00'),
            payment_method='Cash on delivery',
            payment_status='Pending',
        )

        self.client.force_login(self.staff_user)
        response = self.client.post(reverse('staff_payments'), {
            'payment_id': payment.pk,
            'payment_status': 'Completed',
        })
        self.assertEqual(response.status_code, 302)
        payment.refresh_from_db()
        self.assertEqual(payment.payment_status, 'Completed')

    def test_catalogue_browsing_and_filtering(self):
        response = self.client.get(reverse('catalogue') + '?q=Madrid')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Madrid')
