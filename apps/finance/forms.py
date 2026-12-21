from django import forms

from .models import Category, Receipt, Transaction


class ReceiptUploadForm(forms.ModelForm):
    class Meta:
        model = Receipt
        fields = ("image",)
        widgets = {
            "image": forms.ClearableFileInput(
                attrs={"accept": "image/*", "class": "file-input"}
            )
        }


class TransactionEditForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ("description", "amount", "category")
        widgets = {
            "description": forms.TextInput(attrs={"class": "input", "required": True}),
            "amount": forms.NumberInput(
                attrs={"class": "input input-num", "step": "0.01", "required": True}
            ),
            "category": forms.Select(attrs={"class": "input"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].required = False
        self.fields["category"].empty_label = "Uncategorized"
        if user is not None:
            self.fields["category"].queryset = Category.objects.filter(user=user)
        else:
            self.fields["category"].queryset = Category.objects.none()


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
        return uploaded


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ("name", "monthly_budget")
        widgets = {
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
                raise forms.ValidationError("You already have a category with this name.")
        return name
