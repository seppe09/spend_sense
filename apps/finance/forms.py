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

    def clean_file(self):
        uploaded = self.cleaned_data["file"]
        if not uploaded.name.lower().endswith(".csv"):
            raise forms.ValidationError("Please upload a .csv file.")
        return uploaded
