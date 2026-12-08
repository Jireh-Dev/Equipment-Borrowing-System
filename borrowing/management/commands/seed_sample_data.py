from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from borrowing.models import BorrowRecord, EquipmentItem


class Command(BaseCommand):
    help = 'Idempotently seed sample University of the Assumption (UA) lab equipment and borrow records.'

    @transaction.atomic
    def handle(self, *args, **options):
        today = timezone.localdate()
        admin_user = User.objects.filter(username='admin').first()

        equipment_specs = [
            {
                'item_code': 'UA-AV-001',
                'name': 'LCD Projector',
                'category': 'Audio/Visual',
                'total_quantity': 4,
                'available_quantity': 3,
                'condition': EquipmentItem.CONDITION_GOOD,
                'location': 'CCS Audio-Visual Room',
            },
            {
                'item_code': 'UA-CBL-002',
                'name': 'HDMI Cable 2m',
                'category': 'Cables & Adapters',
                'total_quantity': 12,
                'available_quantity': 12,
                'condition': EquipmentItem.CONDITION_GOOD,
                'location': 'CCS Tech Cabinet A',
            },
            {
                'item_code': 'UA-LPT-003',
                'name': 'Lab Laptop',
                'category': 'Computing',
                'total_quantity': 6,
                'available_quantity': 4,
                'condition': EquipmentItem.CONDITION_GOOD,
                'location': 'IT Lab 204',
            },
            {
                'item_code': 'UA-CAM-004',
                'name': 'DSLR Camera',
                'category': 'Media Production',
                'total_quantity': 3,
                'available_quantity': 3,
                'condition': EquipmentItem.CONDITION_FAIR,
                'location': 'Multimedia Studio',
            },
            {
                'item_code': 'UA-NET-005',
                'name': 'RJ45 Crimping Tool',
                'category': 'Networking',
                'total_quantity': 8,
                'available_quantity': 8,
                'condition': EquipmentItem.CONDITION_GOOD,
                'location': 'Cisco Networking Lab',
            },
        ]

        equipment_map = {}
        created_equipment = 0
        for spec in equipment_specs:
            item, created = EquipmentItem.objects.get_or_create(
                item_code=spec['item_code'],
                defaults=spec,
            )
            equipment_map[spec['item_code']] = item
            if created:
                created_equipment += 1

        borrow_specs = [
            {
                'equipment': equipment_map['UA-LPT-003'],
                'borrower_name': 'Maria Santos',
                'borrower_id': 'UA-2024-1012',
                'borrower_email': 'maria.santos@ua.edu.ph',
                'quantity': 2,
                'borrow_date': today - timedelta(days=1),
                'due_date': today + timedelta(days=3),
                'return_date': None,
                'status': BorrowRecord.STATUS_BORROWED,
                'notes': 'C-PEITEL2B Web Development lab session',
                'processed_by': admin_user,
            },
            {
                'equipment': equipment_map['UA-AV-001'],
                'borrower_name': 'Juan Dela Cruz',
                'borrower_id': 'UA-2023-0487',
                'borrower_email': 'juan.delacruz@ua.edu.ph',
                'quantity': 1,
                'borrow_date': today - timedelta(days=7),
                'due_date': today - timedelta(days=2),
                'return_date': None,
                'status': BorrowRecord.STATUS_BORROWED,
                'notes': 'Capstone defense room presentation',
                'processed_by': admin_user,
            },
            {
                'equipment': equipment_map['UA-CAM-004'],
                'borrower_name': 'Angela Reyes',
                'borrower_id': 'UA-2024-0891',
                'borrower_email': 'angela.reyes@ua.edu.ph',
                'quantity': 1,
                'borrow_date': today - timedelta(days=10),
                'due_date': today - timedelta(days=5),
                'return_date': today - timedelta(days=6),
                'status': BorrowRecord.STATUS_RETURNED,
                'notes': 'Campus event documentation',
                'processed_by': admin_user,
            },
        ]

        created_borrows = 0
        for spec in borrow_specs:
            _, created = BorrowRecord.objects.get_or_create(
                equipment=spec['equipment'],
                borrower_id=spec['borrower_id'],
                borrow_date=spec['borrow_date'],
                defaults=spec,
            )
            if created:
                created_borrows += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Sample data seed complete: {created_equipment} equipment item(s) added, '
                f'{created_borrows} borrow record(s) added.'
            )
        )

