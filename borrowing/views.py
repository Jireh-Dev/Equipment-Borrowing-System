import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, F, Q, Sum
from django.db.models.functions import Coalesce, Least
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from .forms import BorrowRecordForm, EquipmentItemForm
from .models import BorrowRecord, EquipmentItem


def _require_json_method_and_auth(request, allowed_method):
    """Validate HTTP method and session authentication for JSON API endpoints."""
    if request.method != allowed_method:
        return JsonResponse({'error': 'Method not allowed.'}, status=405)
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required.'}, status=401)
    return None


def _sync_overdue_records():
    """Mark active borrow records past their due date as Overdue."""
    today = timezone.localdate()
    BorrowRecord.objects.filter(
        status=BorrowRecord.STATUS_BORROWED,
        due_date__lt=today,
    ).update(status=BorrowRecord.STATUS_OVERDUE)


def _filter_equipment_queryset(query, category):
    """Filter EquipmentItem queryset by search term and category."""
    items = EquipmentItem.objects.all()
    if query:
        items = items.filter(
            Q(item_code__icontains=query)
            | Q(name__icontains=query)
            | Q(category__icontains=query)
            | Q(location__icontains=query)
        )
    if category:
        items = items.filter(category__iexact=category)
    return items


def _serialize_equipment(item):
    """Convert an EquipmentItem instance into a JSON-serializable dict."""
    return {
        'id': item.id,
        'item_code': item.item_code,
        'name': item.name,
        'category': item.category,
        'total_quantity': item.total_quantity,
        'available_quantity': item.available_quantity,
        'condition': item.condition,
        'location': item.location,
        'created_at': item.created_at.isoformat(),
        'update_url': reverse('equipment_update', args=[item.id]),
        'delete_url': reverse('equipment_delete', args=[item.id]),
    }


def _serialize_borrow(record):
    """Convert a BorrowRecord instance into a JSON-serializable dict."""
    return {
        'id': record.id,
        'equipment_id': record.equipment_id,
        'equipment_code': record.equipment.item_code,
        'equipment_name': record.equipment.name,
        'borrower_name': record.borrower_name,
        'borrower_id': record.borrower_id,
        'borrower_email': record.borrower_email,
        'quantity': record.quantity,
        'borrow_date': record.borrow_date.isoformat(),
        'due_date': record.due_date.isoformat(),
        'return_date': record.return_date.isoformat() if record.return_date else None,
        'status': record.status,
        'is_overdue': record.is_overdue,
        'notes': record.notes,
        'processed_by': record.processed_by.username if record.processed_by else None,
    }


@login_required
def dashboard(request):
    """Display live inventory and borrowing analytics from SQLite."""
    _sync_overdue_records()
    today = timezone.localdate()

    total_items = EquipmentItem.objects.count()
    total_available_units = (
        EquipmentItem.objects.aggregate(total=Sum('available_quantity'))['total'] or 0
    )
    active_borrows = BorrowRecord.objects.filter(
        status__in=[BorrowRecord.STATUS_BORROWED, BorrowRecord.STATUS_OVERDUE]
    ).count()
    overdue_items = BorrowRecord.objects.filter(
        Q(status=BorrowRecord.STATUS_OVERDUE)
        | Q(status=BorrowRecord.STATUS_BORROWED, due_date__lt=today)
    ).count()

    category_breakdown = (
        EquipmentItem.objects.values('category')
        .annotate(
            total=Count('id'),
            available_units=Coalesce(Sum('available_quantity'), 0),
        )
        .order_by('category')
    )
    recent_borrows = BorrowRecord.objects.select_related('equipment', 'processed_by')[:8]

    context = {
        'total_items': total_items,
        'total_available_units': total_available_units,
        'active_borrows': active_borrows,
        'overdue_items': overdue_items,
        'category_breakdown': category_breakdown,
        'recent_borrows': recent_borrows,
    }
    return render(request, 'borrowing/dashboard.html', context)


@login_required
def equipment_list(request):
    """List all equipment items with search and category filtering."""
    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    items = _filter_equipment_queryset(query, category)
    categories = (
        EquipmentItem.objects.values_list('category', flat=True)
        .distinct()
        .order_by('category')
    )

    context = {
        'items': items,
        'categories': categories,
        'query': query,
        'selected_category': category,
        'quick_add_form': EquipmentItemForm(),
    }
    return render(request, 'borrowing/equipment_list.html', context)


@login_required
def equipment_create(request):
    """Create a new equipment item."""
    if request.method == 'POST':
        form = EquipmentItemForm(request.POST)
        if form.is_valid():
            item = form.save()
            messages.success(request, f'Equipment "{item.name}" ({item.item_code}) added successfully.')
            return redirect('equipment_list')
    else:
        form = EquipmentItemForm()

    return render(
        request,
        'borrowing/equipment_form.html',
        {'form': form, 'page_title': 'Add Equipment Item', 'submit_label': 'Save Equipment'},
    )


@login_required
def equipment_update(request, pk):
    """Update an existing equipment item."""
    item = get_object_or_404(EquipmentItem, pk=pk)
    if request.method == 'POST':
        form = EquipmentItemForm(request.POST, instance=item)
        if form.is_valid():
            updated_item = form.save()
            messages.success(request, f'Equipment "{updated_item.name}" updated successfully.')
            return redirect('equipment_list')
    else:
        form = EquipmentItemForm(instance=item)

    return render(
        request,
        'borrowing/equipment_form.html',
        {
            'form': form,
            'item': item,
            'page_title': f'Edit Equipment: {item.name}',
            'submit_label': 'Update Equipment',
        },
    )


@login_required
def equipment_delete(request, pk):
    """Confirm and delete an equipment item."""
    item = get_object_or_404(EquipmentItem, pk=pk)
    if request.method == 'POST':
        item_name = item.name
        item.delete()
        messages.success(request, f'Equipment "{item_name}" deleted successfully.')
        return redirect('equipment_list')

    return render(request, 'borrowing/equipment_confirm_delete.html', {'item': item})


@login_required
def borrow_list(request):
    """List all borrow records with optional status filtering."""
    _sync_overdue_records()
    status_filter = request.GET.get('status', '').strip()
    records = BorrowRecord.objects.select_related('equipment', 'processed_by')
    if status_filter:
        records = records.filter(status=status_filter)

    context = {
        'records': records,
        'selected_status': status_filter,
        'status_choices': BorrowRecord.STATUS_CHOICES,
    }
    return render(request, 'borrowing/borrow_list.html', context)


@login_required
def borrow_create(request):
    """Create a borrow record and decrement available equipment quantity."""
    if request.method == 'POST':
        form = BorrowRecordForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                record = form.save(commit=False)
                updated_rows = EquipmentItem.objects.filter(
                    pk=record.equipment_id,
                    available_quantity__gte=record.quantity,
                ).update(available_quantity=F('available_quantity') - record.quantity)

                if updated_rows == 0:
                    equipment = EquipmentItem.objects.get(pk=record.equipment_id)
                    form.add_error(
                        'quantity',
                        f'Only {equipment.available_quantity} unit(s) available right now.',
                    )
                else:
                    record.processed_by = request.user
                    record.status = (
                        BorrowRecord.STATUS_OVERDUE
                        if record.due_date < timezone.localdate()
                        else BorrowRecord.STATUS_BORROWED
                    )
                    record.save()
                    messages.success(
                        request,
                        f'Recorded borrow of {record.quantity}x {record.equipment.name} for {record.borrower_name}.',
                    )
                    return redirect('borrow_list')
    else:
        form = BorrowRecordForm()

    return render(request, 'borrowing/borrow_form.html', {'form': form})


@login_required
def borrow_return(request, pk):
    """Mark a borrow record as Returned and restore available equipment quantity."""
    record = get_object_or_404(BorrowRecord.objects.select_related('equipment'), pk=pk)

    if request.method != 'POST':
        return redirect('borrow_list')

    if record.status == BorrowRecord.STATUS_RETURNED:
        messages.info(request, 'This borrow record has already been returned.')
        return redirect('borrow_list')

    with transaction.atomic():
        updated_records = (
            BorrowRecord.objects.filter(pk=record.pk)
            .exclude(status=BorrowRecord.STATUS_RETURNED)
            .update(
                status=BorrowRecord.STATUS_RETURNED,
                return_date=timezone.localdate(),
            )
        )
        if updated_records == 0:
            messages.info(request, 'This borrow record has already been returned.')
            return redirect('borrow_list')

        EquipmentItem.objects.filter(pk=record.equipment_id).update(
            available_quantity=Least(
                F('total_quantity'),
                F('available_quantity') + record.quantity,
            )
        )

    messages.success(
        request,
        f'Returned {record.quantity}x {record.equipment.name} from {record.borrower_name}.',
    )
    return redirect('borrow_list')


def api_equipment_list(request):
    """GET /api/equipment/ - Return JSON list of equipment items."""
    error_response = _require_json_method_and_auth(request, 'GET')
    if error_response:
        return error_response

    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    items = _filter_equipment_queryset(query, category)
    data = [_serialize_equipment(item) for item in items]
    return JsonResponse({'count': len(data), 'items': data}, status=200)


def api_equipment_create(request):
    """POST /api/equipment/create/ - Create an equipment item from JSON payload."""
    error_response = _require_json_method_and_auth(request, 'POST')
    if error_response:
        return error_response

    try:
        payload = json.loads(request.body.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({'error': 'Invalid JSON payload.'}, status=400)

    if not isinstance(payload, dict):
        return JsonResponse({'error': 'JSON body must be an object.'}, status=400)

    form = EquipmentItemForm(payload)
    if form.is_valid():
        item = form.save()
        return JsonResponse(
            {
                'message': 'Equipment item created successfully.',
                'item': _serialize_equipment(item),
            },
            status=201,
        )

    return JsonResponse({'error': 'Validation failed.', 'errors': form.errors}, status=400)


def api_borrow_list(request):
    """GET /api/borrows/ - Return JSON list of borrow records."""
    error_response = _require_json_method_and_auth(request, 'GET')
    if error_response:
        return error_response

    _sync_overdue_records()
    records = BorrowRecord.objects.select_related('equipment', 'processed_by')
    data = [_serialize_borrow(record) for record in records]
    return JsonResponse({'count': len(data), 'records': data}, status=200)
