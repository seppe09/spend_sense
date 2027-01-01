from decimal import Decimal
from pathlib import Path

from django import forms
from PIL import Image, UnidentifiedImageError

from .models import Category, Receipt, Transaction

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP", "GIF"}
MAX_RECEIPT_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_RECEIPT_IMAGE_DIMENSION = 4096
MAX_RECEIPT_IMAGE_PIXELS = 16_000_000
MAX_CSV_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB


class ReceiptUploadForm(forms.ModelForm):
    class Meta:
        model = Receipt
        fields = ("image",)
        widgets = {  # noqa: RUF012
            "image": forms.ClearableFileInput(
                attrs={"accept": "image/*", "class": "file-input"}
            )
        }

    def clean_image(self):
        uploaded = self.cleaned_data["image"]
        ext = Path(uploaded.name).suffix.lower()
        if ext not in ALLOWED_IMAGE_EXTENSIONS:
            raise forms.ValidationError(
                "Unsupported image format. Please upload a JPG, PNG, WebP, or GIF."
            )
        if uploaded.size > MAX_RECEIPT_UPLOAD_BYTES:
            raise forms.ValidationError("Image file must be 10 MB or smaller.")
        try:
            uploaded.seek(0)
            with Image.open(uploaded) as img:
                img_format = (img.format or "").upper()
                width, height = img.size
            uploaded.seek(0)
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
            raise forms.ValidationError(
                "Uploaded file is not a valid image."
            ) from exc
        if img_format not in ALLOWED_IMAGE_FORMATS:
            raise forms.ValidationError(
                "Unsupported image format. Please upload a JPG, PNG, WebP, or GIF."
            )
        if (
            width > MAX_RECEIPT_IMAGE_DIMENSION
            or height > MAX_RECEIPT_IMAGE_DIMENSION
            or width * height > MAX_RECEIPT_IMAGE_PIXELS
        ):
            raise forms.ValidationError(
                "Image dimensions are too large (maximum 4096x4096 pixels)."
            )
        return uploaded


class TransactionEditForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ("transaction_date", "description", "amount", "category")
        widgets = {  # noqa: RUF012
            "transaction_date": forms.DateInput(
                attrs={"type": "date", "class": "input", "required": True}
            ),
            "description": forms.TextInput(attrs={"class": "input", "required": True}),
            "amount": forms.NumberInput(
                attrs={"class": "input input-num", "step": "0.01", "required": True}
            ),
            "category": forms.Select(attrs={"class": "input"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["transaction_date"].required = False
        self.fields["category"].required = False
        self.fields["category"].empty_label = "Uncategorized"
        if user is not None:
            self.fields["category"].queryset = Category.objects.filter(user=user)
        else:
            self.fields["category"].queryset = Category.objects.none()

    def clean_transaction_date(self):
        tx_date = self.cleaned_data.get("transaction_date")
        if tx_date is None:
            if self.instance and self.instance.pk and self.instance.transaction_date:
                return self.instance.transaction_date
            raise forms.ValidationError("Transaction date is required.")
        return tx_date

    def clean_description(self):
        description = self.cleaned_data["description"].strip()
        if not description:
            raise forms.ValidationError("Description is required.")
        return description


class CSVUploadForm(forms.Form):
    file = forms.FileField(
        label="Bank statement CSV",
        help_text="Required columns: date, description, amount.",
        widget=forms.ClearableFileInput(
            attrs={"accept": ".csv,text/csv", "class": "file-input"}
        ),
    )
    expenses_negative = forms.BooleanField(
        required=False,
        initial=False,
        label="Expenses are negative in this CSV",
        help_text=(
            "Convert negative expense rows (e.g. -45.00 or ($45.00)) to positive "
            "spending amounts and skip positive income/deposit rows."
        ),
    )

    def clean_file(self):
        uploaded = self.cleaned_data["file"]
        if not uploaded.name.lower().endswith(".csv"):
            raise forms.ValidationError("Please upload a .csv file.")
        if uploaded.size > MAX_CSV_UPLOAD_BYTES:
            raise forms.ValidationError("CSV file must be 5 MB or smaller.")
        return uploaded


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ("name", "monthly_budget")
        widgets = {  # noqa: RUF012
            "name": forms.TextInput(
                attrs={"class": "input", "placeholder": "e.g. Dining", "required": True}
            ),
            "monthly_budget": forms.NumberInput(
                attrs={
                    "class": "input input-num",
                    "step": "0.01",
                    "min": "0",
                    "placeholder": "Optional",
                }
            ),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields["monthly_budget"].required = False

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if not name:
            raise forms.ValidationError("Category name is required.")
        if self.user is not None:
            qs = Category.objects.filter(user=self.user, name__iexact=name)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError(
                    "You already have a category with this name."
                )
        return name

    def clean_monthly_budget(self):
        budget = self.cleaned_data.get("monthly_budget")
        if budget is not None and budget < Decimal("0.00"):
            raise forms.ValidationError("Monthly budget cannot be negative.")
        return budget
