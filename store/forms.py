
from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from django.utils.text import slugify

from .models import CustomerProfile, CustomerAddress


class RegistrationForm(UserCreationForm):

    first_name = forms.CharField(
        max_length=150,
        required=True,
        label="Your Name / Display Name",
        widget=forms.TextInput(attrs={
            "placeholder": "Enter your full name or preferred name",
            "class": "form-control"
        })
    )

    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            "placeholder": "Enter your email address",
            "class": "form-control"
        })
    )

    class Meta:
        model = User
        fields = ["first_name", "email", "password1", "password2"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields.pop("username", None)

        self.fields["password1"].widget.attrs.update({
            "placeholder": "Create a password",
            "class": "form-control",
            "autocomplete": "new-password"
        })

        self.fields["password2"].widget.attrs.update({
            "placeholder": "Confirm your password",
            "class": "form-control",
            "autocomplete": "new-password"
        })

    def clean_email(self):
        email = self.cleaned_data.get("email")

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "An account with this email already exists."
            )

        return email

    def save(self, commit=True):
        user = super().save(commit=False)

        base_username = slugify(user.first_name) or "customer"
        username = base_username[:150]
        counter = 1

        while User.objects.filter(username=username).exists():
            suffix = f"-{counter}"
            username = f"{base_username[:150 - len(suffix)]}{suffix}"
            counter += 1

        user.username = username
        user.email = self.cleaned_data["email"]

        if commit:
            user.save()
            self.save_m2m()

        return user


class LoginForm(AuthenticationForm):

    email = forms.EmailField(
        label="Email Address",
        widget=forms.EmailInput(attrs={
            "placeholder": "Enter your registered email address",
            "class": "form-control",
            "autocomplete": "email"
        })
    )

    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={
            "placeholder": "Enter your password",
            "class": "form-control",
            "autocomplete": "current-password"
        })
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields.pop("username")
        self.order_fields(["email", "password"])

    def clean(self):
        email = self.cleaned_data.get("email")

        if email:
            matching_users = User.objects.filter(email__iexact=email)

            if matching_users.count() == 1:
                self.cleaned_data["username"] = (
                    matching_users.first().username
                )

        return super().clean()


# MY ACCOUNT FORMS

class ProfileForm(forms.ModelForm):

    class Meta:
        model = User
        fields = ["first_name", "email"]

        widgets = {
            "first_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter your name"
            }),
            "email": forms.EmailInput(attrs={
                "class": "form-control",
                "placeholder": "Enter your email address"
            }),
        }

    def clean_email(self):
        email = self.cleaned_data.get("email")

        if User.objects.filter(email__iexact=email).exclude(
            pk=self.instance.pk
        ).exists():
            raise forms.ValidationError(
                "This email address is already associated with another account."
            )

        return email


class CustomerProfileForm(forms.ModelForm):

    class Meta:
        model = CustomerProfile
        fields = ["phone"]

        widgets = {
            "phone": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter your phone number",
                "maxlength": "15"
            }),
        }


class CustomerAddressForm(forms.ModelForm):

    class Meta:
        model = CustomerAddress
        fields = [
            "label",
            "recipient_name",
            "phone",
            "address_line1",
            "address_line2",
            "city",
            "state",
            "pincode",
            "is_default",
        ]

        widgets = {
            "label": forms.Select(attrs={
                "class": "form-control"
            }),
            "recipient_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Full name"
            }),
            "phone": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Phone number",
                "maxlength": "15"
            }),
            "address_line1": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "House number, street and area"
            }),
            "address_line2": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Landmark (optional)"
            }),
            "city": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "City"
            }),
            "state": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "State"
            }),
            "pincode": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "PIN code",
                "maxlength": "10"
            }),
            "is_default": forms.CheckboxInput(attrs={
                "class": "form-check-input"
            }),
        }
