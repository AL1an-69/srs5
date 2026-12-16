import csv
from datetime import date
from decimal import Decimal
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from retail.models import Invoice, Market


class Command(BaseCommand):
    help = 'Import aggregated UCI Online Retail invoices from the supplied CSV'

    def add_arguments(self, parser):
        parser.add_argument('csv', type=Path)

    @transaction.atomic
    def handle(self, *args, **options):
        with options['csv'].open(encoding='utf-8', newline='') as source:
            rows = list(csv.DictReader(source))
        markets = {
            name: Market.objects.get_or_create(name=name)[0]
            for name in sorted({row['country'] for row in rows})
        }
        invoices = [
            Invoice(
                number=row['invoice'], date=date.fromisoformat(row['date']),
                market=markets[row['country']], line_count=int(row['lines']),
                units=int(row['units']), total=Decimal(row['total_gbp']),
            )
            for row in rows
        ]
        Invoice.objects.bulk_create(
            invoices, update_conflicts=True, unique_fields=['number'],
            update_fields=['date', 'market', 'line_count', 'units', 'total'],
        )
        self.stdout.write(self.style.SUCCESS(f'{len(invoices)} invoices imported.'))
