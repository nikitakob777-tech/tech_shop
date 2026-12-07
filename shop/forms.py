from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Brand, Device, Type, User

MAX_IMAGE_MB = 5


def _style(form):
    for name, field in form.fields.items():
        if isinstance(field.widget, forms.Select):
            field.widget.attrs["class"] = "form-select"
        elif isinstance(field.widget, forms.ClearableFileInput):
            field.widget.attrs["class"] = "form-control"
        else:
            field.widget.attrs["class"] = "form-control"


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style(self)
        self.fields["username"].label = "Email"
        self.fields["username"].widget.attrs.update({"placeholder": "Введите email...", "autofocus": True})
        self.fields["password"].widget.attrs.update({"placeholder": "Введите пароль..."})


class RegisterForm(UserCreationForm):
    class Meta:
        model = User
        fields = ("email",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style(self)
        self.fields["email"].widget.attrs.update({"placeholder": "Введите email..."})
        self.fields["password1"].widget.attrs.update({"placeholder": "Введите пароль..."})
        self.fields["password2"].widget.attrs.update({"placeholder": "Повторите пароль..."})

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Пользователь с таким email уже существует")
        return email


class TypeForm(forms.ModelForm):
    class Meta:
        model = Type
        fields = ("name",)
        labels = {"name": "Название типа"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style(self)


class BrandForm(forms.ModelForm):
    class Meta:
        model = Brand
        fields = ("name",)
        labels = {"name": "Название бренда"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style(self)


class DeviceForm(forms.ModelForm):
    class Meta:
        model = Device
        fields = ("name", "price", "type", "brand", "img")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style(self)
        self.fields["img"].required = True  # как в исходном проекте: без картинки товар не создаётся
        self.fields["price"].widget.attrs["min"] = 1

    def clean_img(self):
        img = self.cleaned_data["img"]
        if img and img.size > MAX_IMAGE_MB * 1024 * 1024:
            raise forms.ValidationError(f"Файл больше {MAX_IMAGE_MB} МБ")
        return img
