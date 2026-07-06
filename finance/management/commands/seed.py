"""Seed a demo user, account, categories and ~6 months of transactions so the
aggregation endpoints return meaningful data out of the box.

    python manage.py seed
"""
import datetime as dt
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from rest_framework.authtoken.models import Token

from finance.models import Account, Category, Transaction

User = get_user_model()

CATS = [
    ("Salary", "income"),
    ("Freelance", "income"),
    ("Rent", "expense"),
    ("Groceries", "expense"),
    ("Transport", "expense"),
    ("Dining", "expense"),
    ("Utilities", "expense"),
    ("Savings", "expense"),
]

# (category, amount, day-of-month) applied to each of the last 6 months.
MONTHLY = [
    ("Salary", Decimal("4200.00"), 1),
    ("Freelance", Decimal("650.00"), 12),
    ("Rent", Decimal("-1500.00"), 3),
    ("Groceries", Decimal("-430.00"), 6),
    ("Groceries", Decimal("-380.00"), 20),
    ("Transport", Decimal("-120.00"), 8),
    ("Dining", Decimal("-210.00"), 15),
    ("Utilities", Decimal("-160.00"), 10),
    ("Savings", Decimal("-500.00"), 2),
]


class Command(BaseCommand):
    help = "Seed a demo user + 6 months of transactions."

    def handle(self, *args, **opts):
        user, created = User.objects.get_or_create(
            username="demo", defaults={"email": "demo@tally.dev"}
        )
        if created:
            user.set_password("demopass123")
            user.save()
        token, _ = Token.objects.get_or_create(user=user)

        cats = {name: Category.objects.get_or_create(name=name, kind=kind)[0] for name, kind in CATS}
        account, _ = Account.objects.get_or_create(owner=user, name="Everyday Checking")

        # Rebuild transactions idempotently.
        account.transactions.all().delete()
        today = dt.date(2026, 7, 1)  # fixed anchor so the demo is deterministic
        made = 0
        for m in range(6):
            # month = today minus m months (naive but fine for demo data)
            year = today.year
            month = today.month - m
            while month <= 0:
                month += 12
                year -= 1
            for cat_name, amount, day in MONTHLY:
                Transaction.objects.create(
                    account=account,
                    category=cats[cat_name],
                    amount=amount,
                    description=f"{cat_name} — {year}-{month:02d}",
                    occurred_on=dt.date(year, month, min(day, 28)),
                )
                made += 1

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {made} transactions across 6 months.\n"
            f"User: demo / demopass123\nAPI token: {token.key}"
        ))
