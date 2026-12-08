from django import forms
from django.utils import timezone

from .models import BorrowRecord, EquipmentItem


class EquipmentItemForm(forms.ModelForm):
    """ModelForm for creating and updating EquipmentItem records."""

    class Meta:
        model = EquipmentItem
        fields = [
            'item_code',
            'name',
            'category',
            'total_quantity',
            'available_quantity',
            'condition',
            'location',
        ]
        widgets = {
            'item_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., EQ-001'}),
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Digital Projector'}),
            'category': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Audio/Visual'}),
            'total_quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'available_quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'condition': forms.Select(attrs={'class': 'form-select'}),
            'location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Room 204 Storage'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        total_qty = cleaned_data.get('total_quantity')
        avail_qty = cleaned_data.get('available_quantity')

        if total_qty is not None and avail_qty is not None and avail_qty > total_qty:
            self.add_error(
                'available_quantity',
                'Available quantity cannot exceed total quantity.',
            )
        return cleaned_data


class BorrowRecordForm(forms.ModelForm):
    """ModelForm for creating a BorrowRecord with stock and date validation."""

    class Meta:
        model = BorrowRecord
        fields = [
            'equipment',
            'borrower_name',
            'borrower_id',
            'borrower_email',
            'quantity',
            'borrow_date',
            'due_date',
            'notes',
        ]
        widgets = {
            'equipment': forms.Select(attrs={'class': 'form-select'}),
            'borrower_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Full name'}),
            'borrower_id': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Student / Employee ID'}),
            'borrower_email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'name@example.com'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'borrow_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'due_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Optional notes'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['equipment'].queryset = EquipmentItem.objects.filter(available_quantity__gt=0)
        if not self.initial.get('borrow_date'):
            self.initial['borrow_date'] = timezone.localdate()

    def clean_quantity(self):
        quantity = self.cleaned_data.get('quantity')
        if quantity is None or quantity < 1:
            raise forms.ValidationError('Quantity must be at least 1.')
        return quantity

    def clean(self):
        cleaned_data = super().clean()
        equipment = cleaned_data.get('equipment')
        quantity = cleaned_data.get('quantity')
        borrow_date = cleaned_data.get('borrow_date')
        due_date = cleaned_data.get('due_date')

        if equipment and quantity is not None:
            if quantity > equipment.available_quantity:
                self.add_error(
                    'quantity',
                    f'Requested quantity ({quantity}) exceeds available stock ({equipment.available_quantity}).',
                )

        if borrow_date and due_date and due_date < borrow_date:
            self.add_error(
                'due_date',
                'Due date cannot be earlier than the borrow date.',
            )

        return cleaned_data

