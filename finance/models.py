from django.conf import settings
from django.db import models


class Category(models.Model):
    """Spending/earning category (Groceries, Salary, Rent…)."""

    KIND_CHOICES = [("income", "Income"), ("expense", "Expense")]

    name = models.CharField(max_length=64)
    kind = models.CharField(max_length=8, choices=KIND_CHOICES, default="expense")

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.kind})"


class Account(models.Model):
    """A user's financial account. Balance is never stored — it's derived from
    transactions (annotated) so it can't drift out of sync."""

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="accounts")
    name = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} — {self.owner}"


class Transaction(models.Model):
    """A single money movement. Positive amount = money in, negative = money out.
    Insert-only in spirit: we never mutate amounts, we post corrections."""

    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="transactions")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="transactions")
    amount = models.DecimalField(max_digits=12, decimal_places=2, help_text="Positive = inflow, negative = outflow")
    description = models.CharField(max_length=200, blank=True)
    occurred_on = models.DateField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-occurred_on", "-id"]
        indexes = [models.Index(fields=["account", "occurred_on"])]

    def __str__(self) -> str:
        return f"{self.occurred_on} {self.amount} {self.description}".strip()
