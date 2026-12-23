from django.contrib import admin

from .models import Category, Receipt, Transaction


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "monthly_budget")
    list_filter = ("user",)
    search_fields = ("name", "user__email", "user__username")


@admin.register(Receipt)
class ReceiptAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "merchant_name",
        "user",
        "transaction_date",
        "total_amount",
        "currency",
        "status",
        "created_at",
    )
    list_filter = ("status", "currency", "transaction_date", "created_at")
    search_fields = ("merchant_name", "user__email", "user__username", "id")
    readonly_fields = ("id", "raw_ai_payload", "created_at")


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        "description",
        "amount",
        "transaction_date",
        "category",
        "receipt",
        "user",
        "is_verified",
        "created_at",
    )
    list_filter = ("is_verified", "category", "transaction_date", "created_at")
    search_fields = (
        "description",
        "import_hash",
        "user__email",
        "user__username",
        "category__name",
        "receipt__merchant_name",
    )
    readonly_fields = ("import_hash", "created_at")
