from rest_framework import serializers

from .models import Account, Category, Transaction


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "kind"]


class TransactionSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = Transaction
        fields = [
            "id", "account", "category", "category_name",
            "amount", "description", "occurred_on", "created_at",
        ]
        read_only_fields = ["created_at"]

    def validate_account(self, account):
        # A user may only post transactions to their own accounts.
        if account.owner_id != self.context["request"].user.id:
            raise serializers.ValidationError("Not your account.")
        return account


class AccountSerializer(serializers.ModelSerializer):
    # Balance is derived (annotated in the queryset), never stored.
    balance = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = Account
        fields = ["id", "name", "balance", "created_at"]
        read_only_fields = ["created_at", "balance"]
