from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import Category, Jersey, Order, Payment, ProductSize, UserProfile

User = get_user_model()


class RegistrationForm(UserCreationForm):
    username = forms.CharField(
        min_length=8,
        required=True,
        widget=forms.TextInput(attrs={
            'autocomplete': 'username',
            'placeholder': 'Minimum 8 characters',
            'minlength': '8',
            'class': 'form-input',
        }),
        error_messages={
            'required': 'Username is required.',
            'min_length': 'Username must be at least 8 characters long.',
        },
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'autocomplete': 'email',
            'placeholder': 'you@example.com',
            'class': 'form-input',
        }),
        error_messages={
            'required': 'Email address is required.',
            'invalid': 'Please enter a valid email address.',
        },
    )
    password1 = forms.CharField(
        min_length=8,
        strip=False,
        widget=forms.PasswordInput(attrs={
            'autocomplete': 'new-password',
            'placeholder': 'Minimum 8 characters',
            'minlength': '8',
            'class': 'form-input',
        }),
        error_messages={
            'required': 'Password is required.',
            'min_length': 'Password must be at least 8 characters long.',
        },
    )
    password2 = forms.CharField(
        min_length=8,
        strip=False,
        widget=forms.PasswordInput(attrs={
            'autocomplete': 'new-password',
            'placeholder': 'Confirm your password',
            'minlength': '8',
            'class': 'form-input',
        }),
        error_messages={
            'required': 'Please confirm your password.',
            'min_length': 'Password confirmation must be at least 8 characters long.',
        },
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email')

    def clean_username(self):
        username = self.cleaned_data.get('username', '').strip()
        if len(username) < 8:
            raise forms.ValidationError('Username must be at least 8 characters long.')
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError('This username is already taken.')
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email address already exists.')
        return email

    def clean_password1(self):
        password1 = self.cleaned_data.get('password1')
        if password1 and len(password1) < 8:
            raise forms.ValidationError('Password must be at least 8 characters long.')
        return password1

    def clean_password2(self):
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError('Passwords do not match.')
        return password2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data.get('email', '')
        if commit:
            user.save()
            UserProfile.objects.create(user=user, role='Customer', user_type='Customer')
        return user


class UserProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=50, required=False, widget=forms.TextInput(attrs={'class': 'form-input'}))
    last_name = forms.CharField(max_length=50, required=False, widget=forms.TextInput(attrs={'class': 'form-input'}))

    class Meta:
        model = UserProfile
        fields = ('phone', 'shipping_address')
        widgets = {
            'phone': forms.TextInput(attrs={'class': 'form-input', 'placeholder': '+91 98765 43210'}),
            'shipping_address': forms.Textarea(attrs={'class': 'form-input', 'rows': 4, 'placeholder': 'Full street address, city, state, postal code'}),
        }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ('name', 'slug', 'description', 'is_active')
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Football'}),
            'slug': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. football'}),
            'description': forms.Textarea(attrs={'class': 'form-input', 'rows': 3}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        }


class JerseyForm(forms.ModelForm):
    class Meta:
        model = Jersey
        fields = ('name', 'team', 'category_record', 'price', 'description', 'image_url', 'is_active')
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Home Kit 2026/27'}),
            'team': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Real Madrid'}),
            'category_record': forms.Select(attrs={'class': 'form-input'}),
            'price': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01'}),
            'description': forms.Textarea(attrs={'class': 'form-input', 'rows': 4}),
            'image_url': forms.URLInput(attrs={'class': 'form-input', 'placeholder': 'https://...'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        }


class ProductSizeForm(forms.ModelForm):
    class Meta:
        model = ProductSize
        fields = ('size', 'stock')
        widgets = {
            'size': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'S, M, L, XL, XXL'}),
            'stock': forms.NumberInput(attrs={'class': 'form-input', 'min': 0}),
        }


class OrderStatusForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ('status',)
        widgets = {
            'status': forms.Select(attrs={'class': 'form-input'}),
        }


class PaymentStatusForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ('payment_status',)
        widgets = {
            'payment_status': forms.Select(attrs={'class': 'form-input'}),
        }
