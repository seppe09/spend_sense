import io
import json
import tempfile
from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from apps.finance.agent_tools import (
    TOOL_SCHEMAS,
    execute_tool_call,
    get_budget_status,
    get_largest_expenses,
    get_monthly_trend,
    get_spending_by_category,
)
from apps.finance.models import Category, Receipt, Transaction
from apps.finance.tasks import categorize_transactions_batch, process_receipt_image

User = get_user_model()


def _make_png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (2, 2), color="white").save(buf, format="PNG")
    return buf.getvalue()


@override_settings(ALLOWED_HOSTS=["testserver", "localhost"])
class SpendSenseEndToEndTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(
            username="alice", email="alice@example.com", password="pw"
        )
        self.bob = User.objects.create_user(
            username="bob", email="bob@example.com", password="pw"
        )
        self.cat_dining = Category.objects.create(
            user=self.alice, name="Dining", monthly_budget=Decimal("200.00")
        )
        self.cat_groceries = Category.objects.create(
            user=self.alice, name="Groceries", monthly_budget=Decimal("400.00")
        )
        self.cat_bob = Category.objects.create(
            user=self.bob, name="Dining", monthly_budget=Decimal("500.00")
        )
        self.client = Client()

    def test_custom_user_defaults(self):
        self.assertEqual(self.alice.default_currency, "USD")
        self.assertEqual(self.alice.email, "alice@example.com")

    def test_receipt_extraction_atomic_success_and_failure(self):
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            receipt = Receipt.objects.create(
                user=self.alice,
                image=SimpleUploadedFile("r.png", _make_png_bytes(), content_type="image/png"),
            )
            fake_json = json.dumps(
                {
                    "merchant_name": "Fresh Market",
                    "transaction_date": "2026-11-15",
                    "total_amount": "35.50",
                    "currency": "USD",
                    "items": [
                        {
                            "description": "Apples",
                            "amount": "5.50",
                            "suggested_category": "groceries",
                        },
                        {
                            "description": "Steak",
                            "amount": "30.00",
                            "suggested_category": "Butcher",
                        },
                    ],
                }
            )
            fake_resp = {"choices": [{"message": {"content": fake_json}}]}
            with patch("apps.finance.tasks.call_chat_completions", return_value=fake_resp):
                result = process_receipt_image(str(receipt.id))

            receipt.refresh_from_db()
            self.assertEqual(result, Receipt.Status.PROCESSED)
            self.assertEqual(receipt.status, Receipt.Status.PROCESSED)
            self.assertEqual(receipt.merchant_name, "Fresh Market")
            self.assertEqual(Transaction.objects.filter(receipt=receipt).count(), 2)
            self.assertTrue(
                all(not t.is_verified for t in Transaction.objects.filter(receipt=receipt))
            )
            self.assertTrue(Category.objects.filter(user=self.alice, name="Butcher").exists())

            # Failure inside atomic block rolls back cleanly and sets FAILED
            receipt_fail = Receipt.objects.create(
                user=self.alice,
                image=SimpleUploadedFile("r2.png", _make_png_bytes(), content_type="image/png"),
            )
            with (
                patch("apps.finance.tasks.call_chat_completions", return_value=fake_resp),
                patch(
                    "apps.finance.tasks.Transaction.objects.bulk_create",
                    side_effect=RuntimeError("DB error"),
                ),
            ):
                result_fail = process_receipt_image(str(receipt_fail.id))

            receipt_fail.refresh_from_db()
            self.assertEqual(result_fail, Receipt.Status.FAILED)
            self.assertEqual(receipt_fail.status, Receipt.Status.FAILED)
            self.assertEqual(Transaction.objects.filter(receipt=receipt_fail).count(), 0)

    def test_upload_review_htmx_and_user_isolation(self):
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            self.client.force_login(self.alice)
            with patch("apps.finance.views.process_receipt_image.delay") as mock_delay:
                resp = self.client.post(
                    reverse("finance:receipt_upload"),
                    {
                        "image": SimpleUploadedFile(
                            "r.png", _make_png_bytes(), content_type="image/png"
                        )
                    },
                )
            self.assertEqual(resp.status_code, 302)
            receipt = Receipt.objects.get(user=self.alice)
            mock_delay.assert_called_once_with(str(receipt.id))

            tx1 = Transaction.objects.create(
                user=self.alice,
                receipt=receipt,
                category=self.cat_groceries,
                description="Milk",
                amount=Decimal("4.50"),
                transaction_date=date(2026, 12, 1),
            )
            tx2 = Transaction.objects.create(
                user=self.alice,
                receipt=receipt,
                category=None,
                description="Fee",
                amount=Decimal("1.00"),
                transaction_date=date(2026, 12, 1),
            )

            # Inline edit
            resp = self.client.post(
                reverse("finance:transaction_edit", args=[tx1.id]),
                {"description": "Oat Milk", "amount": "5.00", "category": self.cat_dining.id},
                HTTP_HX_REQUEST="true",
            )
            self.assertEqual(resp.status_code, 200)
            tx1.refresh_from_db()
            self.assertEqual(tx1.description, "Oat Milk")
            self.assertEqual(tx1.category, self.cat_dining)

            # Cross-user category injection blocked
            resp = self.client.post(
                reverse("finance:transaction_edit", args=[tx1.id]),
                {"description": "Bad", "amount": "5.00", "category": self.cat_bob.id},
                HTTP_HX_REQUEST="true",
            )
            self.assertEqual(resp.status_code, 422)

            # Delete & verify all
            resp = self.client.delete(
                reverse("finance:transaction_delete", args=[tx2.id]),
                HTTP_HX_REQUEST="true",
            )
            self.assertEqual(resp.status_code, 200)
            self.assertFalse(Transaction.objects.filter(pk=tx2.id).exists())

            resp = self.client.post(
                reverse("finance:receipt_verify_all", args=[receipt.id]),
                HTTP_HX_REQUEST="true",
            )
            self.assertEqual(resp.status_code, 200)
            tx1.refresh_from_db()
            self.assertTrue(tx1.is_verified)

            # Bob cannot access Alice's receipt or transactions
            self.client.force_login(self.bob)
            self.assertEqual(
                self.client.get(reverse("finance:receipt_detail", args=[receipt.id])).status_code,
                404,
            )
            self.assertEqual(
                self.client.get(reverse("finance:transaction_edit", args=[tx1.id])).status_code,
                404,
            )
            self.assertEqual(
                self.client.delete(reverse("finance:transaction_delete", args=[tx1.id])).status_code,
                404,
            )

    def test_csv_import_deduplication_and_batch_categorization(self):
        csv_bytes = (
            "date,description,amount\n"
            "2026-11-05,Cafe Latte,7.50\n"
            "2026-11-06,Whole Foods,88.10\n"
            "2026-11-06,Whole Foods,88.10\n"
        ).encode("utf-8")

        self.client.force_login(self.alice)
        with patch("apps.finance.views.categorize_transactions_batch.delay") as mock_delay:
            resp = self.client.post(
                reverse("finance:csv_import"),
                {"file": SimpleUploadedFile("stmt.csv", csv_bytes, content_type="text/csv")},
            )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Rows imported:</strong> 2")
        self.assertContains(resp, "Duplicates skipped:</strong> 1")
        queued_ids = mock_delay.call_args.args[1]
        self.assertEqual(len(queued_ids), 2)

        # Re-upload skips everything
        with patch("apps.finance.views.categorize_transactions_batch.delay") as mock_delay2:
            resp2 = self.client.post(
                reverse("finance:csv_import"),
                {"file": SimpleUploadedFile("stmt.csv", csv_bytes, content_type="text/csv")},
            )
        self.assertContains(resp2, "Rows imported:</strong> 0")
        self.assertContains(resp2, "Duplicates skipped:</strong> 3")
        mock_delay2.assert_not_called()

        txs = {t.description: t for t in Transaction.objects.filter(user=self.alice)}
        fake_json = json.dumps(
            {
                "assignments": [
                    {"transaction_id": txs["Cafe Latte"].id, "category_name": "Dining"},
                    {"transaction_id": txs["Whole Foods"].id, "category_name": "Uncategorized"},
                ]
            }
        )
        with patch(
            "apps.finance.tasks.call_chat_completions",
            return_value={"choices": [{"message": {"content": fake_json}}]},
        ):
            updated = categorize_transactions_batch(self.alice.id, queued_ids)
        self.assertEqual(updated, 1)
        txs["Cafe Latte"].refresh_from_db()
        txs["Whole Foods"].refresh_from_db()
        self.assertEqual(txs["Cafe Latte"].category, self.cat_dining)
        self.assertIsNone(txs["Whole Foods"].category)

    def test_agent_tools_schema_and_isolation(self):
        # Verify user/user_id is NEVER exposed in any LLM tool schema
        for schema in TOOL_SCHEMAS:
            props = schema["function"]["parameters"].get("properties", {})
            self.assertNotIn("user", props)
            self.assertNotIn("user_id", props)

        Transaction.objects.create(
            user=self.alice,
            category=self.cat_dining,
            description="Bistro",
            amount=Decimal("120.00"),
            transaction_date=date(2026, 11, 10),
        )
        Transaction.objects.create(
            user=self.alice,
            category=self.cat_groceries,
            description="Market",
            amount=Decimal("90.00"),
            transaction_date=date(2026, 12, 5),
        )
        # Bob's huge dining charge must never leak to Alice
        Transaction.objects.create(
            user=self.bob,
            category=self.cat_bob,
            description="Bob Yacht Dinner",
            amount=Decimal("9999.00"),
            transaction_date=date(2026, 11, 10),
        )

        by_cat = get_spending_by_category(self.alice, "2026-11-01", "2026-11-30")
        self.assertEqual(len(by_cat), 1)
        self.assertEqual(by_cat[0]["category"], "Dining")
        self.assertEqual(by_cat[0]["total_spent"], "120.00")

        trend = get_monthly_trend(self.alice, months=6)
        self.assertEqual({r["month"]: r["total_spent"] for r in trend}, {
            "2026-11": "120.00",
            "2026-12": "90.00",
        })

        largest = get_largest_expenses(self.alice, limit=5)
        self.assertEqual(len(largest), 2)
        self.assertEqual(largest[0]["description"], "Bistro")

        budget = {
            r["category"]: r for r in get_budget_status(self.alice, year=2026, month=11)
        }
        self.assertEqual(budget["Dining"]["spent"], "120.00")
        self.assertEqual(budget["Dining"]["remaining"], "80.00")
        self.assertFalse(budget["Dining"]["over_budget"])

        # Attempting to pass user_id via tool arguments is ignored; server injects Alice
        spoofed = execute_tool_call(
            self.alice,
            "get_largest_expenses",
            json.dumps({"user_id": self.bob.id, "limit": 5}),
        )
        self.assertTrue(all("Bob" not in row["description"] for row in spoofed))

    def test_budget_assistant_htmx_tool_calling_loop(self):
        Transaction.objects.create(
            user=self.alice,
            category=self.cat_dining,
            description="Pasta Place",
            amount=Decimal("150.00"),
            transaction_date=date(2026, 11, 12),
        )

        first_response = {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "",
                        "tool_calls": [
                            {
                                "id": "call_1",
                                "type": "function",
                                "function": {
                                    "name": "get_budget_status",
                                    "arguments": json.dumps({"year": 2026, "month": 11}),
                                },
                            }
                        ],
                    }
                }
            ]
        }
        second_response = {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "You spent $150.00 on Dining in November 2026 out of your $200.00 budget ($50.00 remaining).",
                    }
                }
            ]
        }

        self.client.force_login(self.alice)
        with patch(
            "apps.finance.assistant.call_chat_completions",
            side_effect=[first_response, second_response],
        ) as mock_llm:
            resp = self.client.post(
                reverse("finance:budget_assistant_ask"),
                {"question": "How much did I spend on dining last month compared to my budget?"},
                HTTP_HX_REQUEST="true",
            )

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "$150.00")
        self.assertContains(resp, "get_budget_status")
        self.assertEqual(mock_llm.call_count, 2)
