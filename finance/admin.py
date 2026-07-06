from django.contrib import admin

from .models import Account, Category, Transaction


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "kind"]
    list_filter = ["kind"]
    search_fields = ["name"]


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ["name", "owner", "created_at"]
    search_fields = ["name", "owner__username"]


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ["occurred_on", "account", "category", "amount", "description"]
    list_filter = ["category", "occurred_on"]
    search_fields = ["description"]
    date_hierarchy = "occurred_on"
    autocomplete_fields = ["account"]
