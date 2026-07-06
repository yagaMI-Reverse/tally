"""Celery tasks.

`recompute_health_scores` is the kind of scheduled rollup you'd wire to Celery
Beat (nightly): it recomputes each account's savings-rate health score in the
database with a single aggregate() per account, and returns a compact report.
CELERY_TASK_ALWAYS_EAGER makes it runnable inline for the demo (no broker).
"""
from decimal import Decimal

from celery import shared_task
from django.db.models import Sum, Q

from .models import Account


@shared_task
def recompute_health_scores() -> dict:
    report = {}
    for account in Account.objects.all():
        agg = account.transactions.aggregate(
            income=Sum("amount", filter=Q(amount__gt=0)),
            expenses=Sum("amount", filter=Q(amount__lt=0)),
        )
        income = agg["income"] or Decimal("0")
        expenses = abs(agg["expenses"] or Decimal("0"))
        rate = float((income - expenses) / income) if income > 0 else 0.0
        report[account.name] = max(0, min(100, round(rate * 100)))
    return {"accounts": len(report), "scores": report}
