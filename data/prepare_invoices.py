"""Aggregate UCI Online Retail lines for October and November 2011."""
import argparse
import csv
from collections import Counter
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workbook', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    book = load_workbook(args.workbook, read_only=True, data_only=True)
    records = {}
    counts = Counter()
    try:
        values = iter(book.active.values)
        assert tuple(next(values)) == (
            'InvoiceNo', 'StockCode', 'Description', 'Quantity', 'InvoiceDate',
            'UnitPrice', 'CustomerID', 'Country',
        )
        for invoice, _, _, qty, timestamp, price, _, country in values:
            if not isinstance(timestamp, datetime) or (timestamp.year, timestamp.month) not in ((2011, 10), (2011, 11)):
                continue
            counts['period'] += 1
            if not str(invoice).isdigit() or qty is None or qty <= 0 or price is None or price <= 0 or not country:
                counts['excluded'] += 1
                continue
            day = timestamp.date().isoformat()
            row = records.setdefault(str(invoice), [day, country, 0, 0, Decimal(0)])
            if row[:2] != [day, country]:
                raise ValueError(f'Inconsistent date or country for invoice {invoice}')
            row[2] += 1
            row[3] += qty
            row[4] += Decimal(str(price)) * qty
            counts['retained'] += 1
    finally:
        book.close()
    with args.output.open('w', encoding='utf-8', newline='') as target:
        writer = csv.writer(target)
        writer.writerow(['invoice', 'date', 'country', 'lines', 'units', 'total_gbp'])
        for number, (day, country, lines, units, total) in sorted(records.items()):
            writer.writerow([number, day, country, lines, units, total.quantize(Decimal('.01'))])
    print(dict(counts), 'invoices:', len(records))


if __name__ == '__main__':
    main()
