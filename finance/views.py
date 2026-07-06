"""API views for Tally.

The interesting endpoints aren't CRUD — they're the reporting ones, where the
work happens in the database via the ORM (annotate / aggregate / values +
conditional aggregation), not by pulling rows into Python and looping. Every
queryset is also scoped to the authenticated user, so one tenant can never read
another's data.
"""
from decimal import Decimal

from django.db.models import Sum, Count, Q, Value, DecimalField
from django.db.models.functions import TruncMonth, Coalesce
from rest_framework import viewsets, mixins
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Account, Category, Transaction
from .serializers import AccountSerializer, CategorySerializer, TransactionSerializer

ZERO = Value(Decimal("0.00"), output_field=DecimalField(max_digits=14, decimal_places=2))


class CategoryViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class AccountViewSet(viewsets.ModelViewSet):
    serializer_class = AccountSerializer

    def get_queryset(self):
        # Balance derived in-DB: SUM(transactions.amount) per account.
        return (
            Account.objects.filter(owner=self.request.user)
            .annotate(balance=Coalesce(Sum("transactions__amount"), ZERO))
            .order_by("name")
        )

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class TransactionViewSet(viewsets.ModelViewSet):
    serializer_class = TransactionSerializer

    def get_queryset(self):
        qs = Transaction.objects.filter(account__owner=self.request.user).select_related("category", "account")
        account_id = self.request.query_params.get("account")
        if account_id:
            qs = qs.filter(account_id=account_id)
        return qs

    # --- reporting endpoints (aggregations) ---------------------------------

    @action(detail=False, methods=["get"])
    def monthly(self, request):
        """Monthly cash flow: income, expenses and net, grouped by month —
        one grouped query with conditional aggregation (SUM FILTER)."""
        rows = (
            self.get_queryset()
            .annotate(month=TruncMonth("occurred_on"))
            .values("month")
            .annotate(
                income=Coalesce(Sum("amount", filter=Q(amount__gt=0)), ZERO),
                expenses=Coalesce(Sum("amount", filter=Q(amount__lt=0)), ZERO),
                net=Coalesce(Sum("amount"), ZERO),
                count=Count("id"),
            )
            .order_by("month")
        )
        return Response(list(rows))

    @action(detail=False, methods=["get"])
    def by_category(self, request):
        """Spend breakdown by category (outflows only), largest first."""
        rows = (
            self.get_queryset()
            .filter(amount__lt=0)
            .values("category__name", "category__kind")
            .annotate(total=Sum("amount"), count=Count("id"))
            .order_by("total")  # most negative = biggest spend first
        )
        return Response(list(rows))

    @action(detail=False, methods=["get"])
    def summary(self, request):
        """Dashboard summary in a single aggregate() round-trip + a lightweight
        health score derived from savings rate."""
        agg = self.get_queryset().aggregate(
            income=Coalesce(Sum("amount", filter=Q(amount__gt=0)), ZERO),
            expenses=Coalesce(Sum("amount", filter=Q(amount__lt=0)), ZERO),
            net=Coalesce(Sum("amount"), ZERO),
            transactions=Count("id"),
        )
        income = agg["income"] or Decimal("0")
        expenses = abs(agg["expenses"] or Decimal("0"))
        savings_rate = float((income - expenses) / income) if income > 0 else 0.0
        # 0–100 health score: savings rate is the dominant signal, clamped.
        health = max(0, min(100, round(savings_rate * 100)))
        return Response(
            {
                **agg,
                "savings_rate": round(savings_rate, 3),
                "health_score": health,
            }
        )
