from django.contrib import admin

from .models import BorrowRecord, EquipmentItem


@admin.register(EquipmentItem)
class EquipmentItemAdmin(admin.ModelAdmin):
    list_display = (
        'item_code',
        'name',
        'category',
        'total_quantity',
        'available_quantity',
        'condition',
        'location',
        'created_at',
    )
    list_filter = ('category', 'condition')
    search_fields = ('item_code', 'name', 'category', 'location')


@admin.register(BorrowRecord)
class BorrowRecordAdmin(admin.ModelAdmin):
    list_display = (
        'equipment',
        'borrower_name',
        'borrower_id',
        'quantity',
        'borrow_date',
        'due_date',
        'return_date',
        'status',
        'processed_by',
    )
    list_filter = ('status', 'borrow_date', 'due_date')
    search_fields = ('borrower_name', 'borrower_id', 'borrower_email', 'equipment__name', 'equipment__item_code')
