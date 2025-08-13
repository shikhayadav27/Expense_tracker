from django import forms
from .models import Expense
from .models import Budget
from .models import CategoryBudget

class BudgetForm(forms.ModelForm):
    class Meta:
        model = Budget
        fields = ['monthly_limit']  # ✅ CORRECT
        widgets = {
            'monthly_limit': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter monthly budget'}),
        }


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ['category', 'amount', 'date', 'description', ]
        widgets = {
            'category': forms.Select(attrs={'class': 'form-select'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter amount'}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Description'}),
            
        }


CATEGORY_CHOICES = [
    ('', 'Select Category'),
    ('Food', 'Food'),
    ('Travel', 'Travel'),
    ('Shopping', 'Shopping'),
    ('Utilities', 'Utilities'),
    ('Bills', 'Bills'),
    ('Other', 'Other'),
]

class CategoryBudgetForm(forms.ModelForm):
    category = forms.ChoiceField(
        choices=CATEGORY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    limit = forms.DecimalField(
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Enter budget limit'})
    )

    class Meta:
        model = CategoryBudget
        fields = ['category', 'limit'] 