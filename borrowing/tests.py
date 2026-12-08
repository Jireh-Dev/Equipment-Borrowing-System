import json
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import BorrowRecordForm, EquipmentItemForm
from .models import BorrowRecord, EquipmentItem


class EquipmentBorrowingSystemTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='staff1', password='password123')
        self.equipment = EquipmentItem.objects.create(
            item_code='EQ-100',
            name='Epson Projector',
            category='Audio/Visual',
            total_quantity=5,
            available_quantity=5,
            condition=EquipmentItem.CONDITION_GOOD,
            location='AVR Storage',
        )

    def test_model_str_and_form_validation(self):
        self.assertEqual(str(self.equipment), 'EQ-100 - Epson Projector')

        eq_form = EquipmentItemForm(
            data={
                'item_code': 'EQ-999',
                'name': 'Speaker',
                'category': 'Audio',
                'total_quantity': 2,
                'available_quantity': 3,
                'condition': EquipmentItem.CONDITION_GOOD,
                'location': 'Room 101',
            }
        )
        self.assertFalse(eq_form.is_valid())
        self.assertIn('available_quantity', eq_form.errors)

        today = timezone.localdate()
        borrow_form = BorrowRecordForm(
            data={
                'equipment': self.equipment.pk,
                'borrower_name': 'Alex Cruz',
                'borrower_id': '2026-0002',
                'borrower_email': 'alex@example.com',
                'quantity': 0,
                'borrow_date': today.isoformat(),
                'due_date': today.isoformat(),
            }
        )
        self.assertFalse(borrow_form.is_valid())
        self.assertIn('quantity', borrow_form.errors)

    def test_login_logout_and_access_control(self):
        for url_name in ('dashboard', 'equipment_list', 'equipment_create', 'borrow_list', 'borrow_create'):
            response = self.client.get(reverse(url_name))
            self.assertEqual(response.status_code, 302)
            self.assertIn('/login/', response.url)

        login_res = self.client.post(
            reverse('login'),
            {'username': 'staff1', 'password': 'password123'},
        )
        self.assertRedirects(login_res, reverse('dashboard'))

        dash_res = self.client.get(reverse('dashboard'))
        self.assertEqual(dash_res.status_code, 200)

        logout_res = self.client.post(reverse('logout'))
        self.assertRedirects(logout_res, reverse('login'))

        after_logout = self.client.get(reverse('dashboard'))
        self.assertEqual(after_logout.status_code, 302)
        self.assertIn('/login/', after_logout.url)

    def test_dashboard_empty_database_returns_zero_metrics(self):
        EquipmentItem.objects.all().delete()
        self.client.login(username='staff1', password='password123')

        res = self.client.get(reverse('dashboard'))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.context['total_items'], 0)
        self.assertEqual(res.context['total_available_units'], 0)
        self.assertEqual(res.context['active_borrows'], 0)
        self.assertEqual(res.context['overdue_items'], 0)

    def test_api_requires_authentication_and_method_checks(self):
        res_eq = self.client.get(reverse('api_equipment_list'))
        self.assertEqual(res_eq.status_code, 401)

        res_create = self.client.post(
            reverse('api_equipment_create'),
            data=json.dumps({'item_code': 'EQ-200'}),
            content_type='application/json',
        )
        self.assertEqual(res_create.status_code, 401)

        res_borrows = self.client.get(reverse('api_borrow_list'))
        self.assertEqual(res_borrows.status_code, 401)

        self.client.login(username='staff1', password='password123')
        res_wrong_method = self.client.get(reverse('api_equipment_create'))
        self.assertEqual(res_wrong_method.status_code, 405)

    def test_equipment_crud_and_404(self):
        self.client.login(username='staff1', password='password123')

        self.assertEqual(self.client.get(reverse('equipment_update', args=[99999])).status_code, 404)
        self.assertEqual(self.client.get(reverse('equipment_delete', args=[99999])).status_code, 404)

        good_res = self.client.post(
            reverse('equipment_create'),
            {
                'item_code': 'EQ-101',
                'name': 'HDMI Cable',
                'category': 'Cables',
                'total_quantity': 10,
                'available_quantity': 10,
                'condition': 'Good',
                'location': 'Lab 1',
            },
        )
        self.assertRedirects(good_res, reverse('equipment_list'))
        created = EquipmentItem.objects.get(item_code='EQ-101')

        upd_res = self.client.post(
            reverse('equipment_update', args=[created.pk]),
            {
                'item_code': 'EQ-101',
                'name': 'HDMI Cable 2m',
                'category': 'Cables',
                'total_quantity': 10,
                'available_quantity': 8,
                'condition': 'Fair',
                'location': 'Lab 2',
            },
        )
        self.assertRedirects(upd_res, reverse('equipment_list'))
        created.refresh_from_db()
        self.assertEqual(created.name, 'HDMI Cable 2m')
        self.assertEqual(created.available_quantity, 8)

        del_res = self.client.post(reverse('equipment_delete', args=[created.pk]))
        self.assertRedirects(del_res, reverse('equipment_list'))
        self.assertFalse(EquipmentItem.objects.filter(pk=created.pk).exists())

    def test_borrow_and_return_workflow_and_double_return_safety(self):
        self.client.login(username='staff1', password='password123')
        today = timezone.localdate()

        bad_date_res = self.client.post(
            reverse('borrow_create'),
            {
                'equipment': self.equipment.pk,
                'borrower_name': 'Jane Doe',
                'borrower_id': '2026-0001',
                'borrower_email': 'jane@example.com',
                'quantity': 2,
                'borrow_date': today.isoformat(),
                'due_date': (today - timedelta(days=1)).isoformat(),
                'notes': '',
            },
        )
        self.assertEqual(bad_date_res.status_code, 200)
        self.assertEqual(BorrowRecord.objects.count(), 0)

        res = self.client.post(
            reverse('borrow_create'),
            {
                'equipment': self.equipment.pk,
                'borrower_name': 'Jane Doe',
                'borrower_id': '2026-0001',
                'borrower_email': 'jane@example.com',
                'quantity': 2,
                'borrow_date': today.isoformat(),
                'due_date': (today + timedelta(days=3)).isoformat(),
                'notes': 'Class presentation',
            },
        )
        self.assertRedirects(res, reverse('borrow_list'))
        self.equipment.refresh_from_db()
        self.assertEqual(self.equipment.available_quantity, 3)

        record = BorrowRecord.objects.first()
        self.assertEqual(record.status, BorrowRecord.STATUS_BORROWED)
        self.assertEqual(record.processed_by, self.user)

        ret_res = self.client.post(reverse('borrow_return', args=[record.pk]))
        self.assertRedirects(ret_res, reverse('borrow_list'))
        self.equipment.refresh_from_db()
        record.refresh_from_db()
        self.assertEqual(self.equipment.available_quantity, 5)
        self.assertEqual(record.status, BorrowRecord.STATUS_RETURNED)
        self.assertEqual(record.return_date, today)

        # Returning an already-returned record should not increment available_quantity again
        second_ret = self.client.post(reverse('borrow_return', args=[record.pk]))
        self.assertRedirects(second_ret, reverse('borrow_list'))
        self.equipment.refresh_from_db()
        self.assertEqual(self.equipment.available_quantity, 5)

    def test_json_api_endpoints(self):
        self.client.login(username='staff1', password='password123')

        res_get = self.client.get(reverse('api_equipment_list'), {'q': 'Epson'})
        self.assertEqual(res_get.status_code, 200)
        data = res_get.json()
        self.assertEqual(data['count'], 1)
        self.assertEqual(data['items'][0]['item_code'], 'EQ-100')

        res_bad_json = self.client.post(
            reverse('api_equipment_create'),
            data='{not-valid-json',
            content_type='application/json',
        )
        self.assertEqual(res_bad_json.status_code, 400)

        res_bad = self.client.post(
            reverse('api_equipment_create'),
            data=json.dumps({
                'item_code': 'EQ-300',
                'name': 'Tripod',
                'category': 'Camera',
                'total_quantity': 1,
                'available_quantity': 5,
                'condition': 'Good',
                'location': 'Studio',
            }),
            content_type='application/json',
        )
        self.assertEqual(res_bad.status_code, 400)

        res_ok = self.client.post(
            reverse('api_equipment_create'),
            data=json.dumps({
                'item_code': 'EQ-300',
                'name': 'Tripod',
                'category': 'Camera',
                'total_quantity': 3,
                'available_quantity': 3,
                'condition': 'Good',
                'location': 'Studio',
            }),
            content_type='application/json',
        )
        self.assertEqual(res_ok.status_code, 201)
        self.assertEqual(res_ok.json()['item']['item_code'], 'EQ-300')

        res_borrows = self.client.get(reverse('api_borrow_list'))
        self.assertEqual(res_borrows.status_code, 200)
        self.assertEqual(res_borrows.json()['count'], 0)

    def test_is_overdue_property_and_seed_command_idempotency(self):
        today = timezone.localdate()
        overdue_record = BorrowRecord.objects.create(
            equipment=self.equipment,
            borrower_name='Past Due Student',
            borrower_id='UA-2026-0099',
            borrower_email='pastdue@ua.edu.ph',
            quantity=1,
            borrow_date=today - timedelta(days=5),
            due_date=today - timedelta(days=1),
            status=BorrowRecord.STATUS_BORROWED,
        )
        self.assertTrue(overdue_record.is_overdue)

        returned_record = BorrowRecord.objects.create(
            equipment=self.equipment,
            borrower_name='Returned Student',
            borrower_id='UA-2026-0100',
            borrower_email='returned@ua.edu.ph',
            quantity=1,
            borrow_date=today - timedelta(days=5),
            due_date=today - timedelta(days=1),
            return_date=today - timedelta(days=2),
            status=BorrowRecord.STATUS_RETURNED,
        )
        self.assertFalse(returned_record.is_overdue)

        # Run seed_sample_data twice and verify idempotency
        call_command('seed_sample_data')
        eq_count_after_first = EquipmentItem.objects.count()
        br_count_after_first = BorrowRecord.objects.count()

        call_command('seed_sample_data')
        self.assertEqual(EquipmentItem.objects.count(), eq_count_after_first)
        self.assertEqual(BorrowRecord.objects.count(), br_count_after_first)
        self.assertTrue(EquipmentItem.objects.filter(item_code='UA-AV-001').exists())
