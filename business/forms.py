
from django import forms
from .models import Product, Sale, Expense

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ["name", "selling_price", "stock", "reorder_level", "image"]
        labels = {
            "reorder_level": "Low-stock alert at (stock)",
        }
        help_texts = {
            "reorder_level": "When stock falls to or below this number, "
                             "the product appears in Low-stock alerts.",
        }
        
class SaleForm(forms.Form):
    product = forms.ModelChoiceField(queryset=Product.objects.none())
    quantity = forms.IntegerField(min_value=1)
    payment_method = forms.ChoiceField(choices=Sale.PAYMENT_CHOICES)
    date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))

    def __init__(self, *args, business=None, **kwargs):
        super().__init__(*args, **kwargs)
        if business is not None:
            self.fields["product"].queryset = Product.objects.filter(business=business).order_by("name")


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ["description", "category", "amount", "date"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}