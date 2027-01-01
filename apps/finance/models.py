import uuid
from pathlib import Path

from django.conf import settings
from django.db import models
from django.db.models.functions import Lower


def receipt_image_upload_to(instance, filename: str) -> str:
    """Store uploaded receipt images under random UUID filenames."""
    ext = Path(filename).suffix.lower()
    if ext not in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
        ext = ".bin"
    return f"receipts/{uuid.uuid4().hex}{ext}"


class Category(models.Model):
    """User-scoped spending category with an optional monthly budget."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="categories",
    )
    name = models.CharField(max_length=100)
    monthly_budget = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name_plural = "categories"
        unique_together = ("user", "name")
        ordering = ("name",)
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                "user",
                name="unique_user_category_name_ci",
            )
        ]

    def __str__(self) -> str:
        return self.name


class Receipt(models.Model):
    """Uploaded receipt image and AI extraction metadata."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PROCESSED = "PROCESSED", "Processed"
        FAILED = "FAILED", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="receipts",
    )
    image = models.ImageField(upload_to=receipt_image_upload_to)
    merchant_name = models.CharField(max_length=255, blank=True, default="")
    transaction_date = models.DateField(null=True, blank=True)
    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )
    currency = models.CharField(max_length=3, default="USD")
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
    )
    raw_ai_payload = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self) -> str:
        label = self.merchant_name or "Untitled Receipt"
        return f"{label} ({self.status})"


class Transaction(models.Model):
    """Individual financial transaction linked to a user and optionally a receipt/category."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="transactions",
    )
    receipt = models.ForeignKey(
        Receipt,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="transactions",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
    )
    description = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default="USD")
    transaction_date = models.DateField()
    is_verified = models.BooleanField(default=False)
    import_hash = models.CharField(
        max_length=64,
        null=True,
        blank=True,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-transaction_date", "-created_at")
        indexes = [  # noqa: RUF012
            models.Index(fields=["user", "transaction_date"]),
            models.Index(fields=["user", "category"]),
        ]
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                fields=["user", "import_hash"],
                condition=models.Q(import_hash__isnull=False),
                name="unique_user_import_hash",
            )
        ]

    def __str__(self) -> str:
        return f"{self.description} ({self.amount}) on {self.transaction_date}"
