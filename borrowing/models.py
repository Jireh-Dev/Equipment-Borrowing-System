from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class EquipmentItem(models.Model):
    """Represents a borrowable piece of equipment in inventory."""

    CONDITION_GOOD = 'Good'
    CONDITION_FAIR = 'Fair'
    CONDITION_NEEDS_REPAIR = 'Needs Repair'
    CONDITION_CHOICES = [
        (CONDITION_GOOD, 'Good'),
        (CONDITION_FAIR, 'Fair'),
        (CONDITION_NEEDS_REPAIR, 'Needs Repair'),
    ]

    item_code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=150)
    category = models.CharField(max_length=100)
    total_quantity = models.PositiveIntegerField(default=1)
    available_quantity = models.PositiveIntegerField(default=1)
    condition = models.CharField(
        max_length=20,
        choices=CONDITION_CHOICES,
        default=CONDITION_GOOD,
    )
    location = models.CharField(max_length=150)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name', 'item_code']

    def __str__(self):
        return f'{self.item_code} - {self.name}'


class BorrowRecord(models.Model):
    """Represents a borrowing transaction linked to an EquipmentItem."""

    STATUS_BORROWED = 'Borrowed'
    STATUS_RETURNED = 'Returned'
    STATUS_OVERDUE = 'Overdue'
    STATUS_CHOICES = [
        (STATUS_BORROWED, 'Borrowed'),
        (STATUS_RETURNED, 'Returned'),
        (STATUS_OVERDUE, 'Overdue'),
    ]

    equipment = models.ForeignKey(
        EquipmentItem,
        on_delete=models.CASCADE,
        related_name='borrow_records',
    )
    borrower_name = models.CharField(max_length=150)
    borrower_id = models.CharField(max_length=50)
    borrower_email = models.EmailField()
    quantity = models.PositiveIntegerField(default=1)
    borrow_date = models.DateField()
    due_date = models.DateField()
    return_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_BORROWED,
    )
    notes = models.TextField(blank=True)
    processed_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='processed_borrows',
    )

    class Meta:
        ordering = ['-borrow_date', '-id']

    @property
    def is_overdue(self):
        """Return True if the record is Overdue or still Borrowed past its due_date."""
        if self.status == self.STATUS_OVERDUE:
            return True
        return (
            self.status == self.STATUS_BORROWED
            and self.due_date is not None
            and self.due_date < timezone.localdate()
        )

    def __str__(self):
        return f'{self.borrower_name} borrowed {self.quantity}x {self.equipment.name} ({self.status})'
