from django import forms
from .models import InventoryItem



class InventoryForm(forms.ModelForm):
    class Meta:
        model = InventoryItem
        fields = '__all__'
        widgets = {
            'date_of_bill': forms.DateInput(attrs={'type': 'date'}),
        }
class BillingForm(forms.Form):
    item = forms.CharField(max_length=100, label="Item")
    weight_quantity = forms.CharField(max_length=50, label="Weight / Quantity")
    date_of_bill = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}), label="Date of bill")
