
"""expenses.py: reading, checking, saving and adding up expenses."""

from __future__ import annotations

import csv
import math
from datetime import datetime
from pathlib import Path

FIELDS = ['date', 'category', 'amount', 'note']

CATEGORIES = [
    'Bills', 'Entertainment', 'Food', 'Groceries',
    'Health', 'Rent', 'Shopping', 'Travel'
]

CATEGORY_FIXES = {
    'bill': 'Bills',
    'utilities': 'Bills',
    'entertainmnt': 'Entertainment',
    'fod': 'Food',
    'grocery': 'Groceries',
    'grocries': 'Groceries',
    'medical': 'Health',
    'shoping': 'Shopping',
    'transport': 'Travel',
    'travl': 'Travel',
}

DATE_FORMATS = ['%Y-%m-%d', '%d/%m/%Y', '%d %b %Y']


# TODO 1: AMOUNT VALIDATION

def parse_amount(text: str) -> float:
    if text is None or not text.strip():
        raise ValueError('amount is blank')

    value = text.strip()

    # Remove Rs and commas
    value = value.replace('Rs', '').replace('rs', '')
    value = value.replace(',', '').strip()

    try:
        amount = float(value)
    except ValueError:
        raise ValueError(f"amount '{text.strip()}' is not a number")

    if not math.isfinite(amount) or amount <= 0:
        raise ValueError('amount must be more than 0')

    return round(amount, 2)


# TODO 2: DATE VALIDATION

def parse_date(text: str) -> str:
    value = (text or '').strip()

    for date_format in DATE_FORMATS:
        try:
            result = datetime.strptime(value, date_format)
            return result.strftime('%Y-%m-%d')
        except ValueError:
            continue

    raise ValueError(
        f"date '{value}' is not a date in a known format"
    )


# TODO 3: CATEGORY CLEANING

def clean_category(text: str) -> str:
    value = (text or '').strip().lower()

    for category in CATEGORIES:
        if value == category.lower():
            return category

    if value in CATEGORY_FIXES:
        return CATEGORY_FIXES[value]

    original = (text or '').strip()
    raise ValueError(
        f"category '{original}' is not one of the categories"
    )


def check_row(row: dict) -> dict:
    return {
        'date': parse_date(row.get('date')),
        'category': clean_category(row.get('category')),
        'amount': parse_amount(row.get('amount')),
        'note': (row.get('note') or '').strip()
    }


def copy_key(expense: dict) -> tuple:
    return (
        expense['date'],
        expense['category'],
        round(expense['amount'], 2),
        expense['note'].lower()
    )


# TODO 4: SAVE EXPENSE

def save_expense(path: Path, expense: dict):
    path.parent.mkdir(parents=True, exist_ok=True)

    write_header = not path.exists() or path.stat().st_size == 0

    with path.open('a', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)

        if write_header:
            writer.writeheader()

        writer.writerow({
            'date': expense['date'],
            'category': expense['category'],
            'amount': f"{expense['amount']:.2f}",
            'note': expense['note']
        })


# TODO 4: LOAD EXPENSES

def load_expenses(path: Path) -> list[dict]:
    if not path.exists():
        return []

    expenses = []

    with path.open('r', newline='', encoding='utf-8-sig') as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames or not set(FIELDS).issubset(reader.fieldnames):
            return []

        for row in reader:
            try:
                expense = check_row(row)
                expenses.append(expense)
            except (ValueError, TypeError, AttributeError):
                continue

    return expenses


# TODO 5: CATEGORY TOTALS

def totals_by_category(expenses: list[dict]) -> dict[str, float]:
    totals = {}

    for expense in expenses:
        category = expense['category']

        if category not in totals:
            totals[category] = 0

        totals[category] += expense['amount']

    totals = {
        category: round(amount, 2)
        for category, amount in totals.items()
    }

    return dict(
        sorted(totals.items(), key=lambda item: item[1], reverse=True)
    )


# TODO 5: MONTHLY TOTALS

def totals_by_month(expenses: list[dict]) -> dict[str, float]:
    totals = {}

    for expense in expenses:
        month = expense['date'][:7]

        if month not in totals:
            totals[month] = 0

        totals[month] += expense['amount']

    return {
        month: round(amount, 2)
        for month, amount in sorted(totals.items())
    }


# TODO 6: IMPORT MESSY CSV

def import_rows(
    path: Path,
    existing: list[dict]
) -> tuple[list[dict], list[tuple[int, str]]]:

    new = []
    skipped = []

    # Store existing expenses to detect duplicates
    seen = set()

    for expense in existing:
        seen.add(copy_key(expense))

    if not path.is_file():
        return new, [(0, 'file not found')]

    with path.open('r', newline='', encoding='utf-8-sig') as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames or not set(FIELDS).issubset(reader.fieldnames):
            return new, [(1, 'missing or incorrect CSV headers')]

        for line_number, row in enumerate(reader, start=2):

            try:
                expense = check_row(row)

            except (ValueError, TypeError, AttributeError) as error:
                skipped.append((line_number, str(error)))
                continue

            key = copy_key(expense)

            if key in seen:
                if any(copy_key(item) == key for item in existing):
                    reason = 'already in the expenses file'
                else:
                    reason = 'copy of an earlier row'

                skipped.append((line_number, reason))
                continue

            new.append(expense)
            seen.add(key)

    return new, skipped
