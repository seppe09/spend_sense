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
from django.utils import timezone
from PIL import Image

from apps.finance.agent_tools import (
    TOOL_SCHEMAS,
    execute_tool_call,
    get_budget_status,
    get_largest_expenses,
    get_monthly_trend,
    get_spending_by_category,
)
from apps.finance.csv_import import _parse_amount
from apps.finance.llm import (
    _make_strict_schema,
    call_chat_completions,
    encode_image_as_data_uri,
)
from apps.finance.models import Category, Receipt, Transaction
from apps.finance.schemas import ReceiptExtractionSchema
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
            with (
                patch("apps.finance.views.process_receipt_image.delay") as mock_delay,
                self.captureOnCommitCallbacks(execute=True),
            ):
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
            self.assertEqual(resp["HX-Retarget"], "#transaction-table")
            self.assertEqual(resp["HX-Reswap"], "outerHTML")
            self.assertContains(resp, "6.00")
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
        with (
            patch("apps.finance.views.categorize_transactions_batch.delay") as mock_delay,
            self.captureOnCommitCallbacks(execute=True),
        ):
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
        with (
            patch("apps.finance.views.categorize_transactions_batch.delay") as mock_delay2,
            self.captureOnCommitCallbacks(execute=True),
        ):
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

    def test_storage_agnostic_encoding_and_strict_json_schema(self):
        # Raw bytes + filename
        uri = encode_image_as_data_uri(_make_png_bytes(), filename="receipt.png")
        self.assertTrue(uri.startswith("data:image/png;base64,"))

        jpeg_buf = io.BytesIO()
        Image.new("RGB", (2, 2), color="white").save(jpeg_buf, format="JPEG")
        jpeg_bytes = jpeg_buf.getvalue()

        # Storage-agnostic FieldFile-like object with no .path attribute
        class FakeFieldFile:
            name = "receipts/2026/12/sample.jpg"

            def open(self, mode="rb"):
                return io.BytesIO(jpeg_bytes)

        uri2 = encode_image_as_data_uri(FakeFieldFile())
        self.assertTrue(uri2.startswith("data:image/jpeg;base64,"))

        # Verify payload includes strict: True in json_schema
        captured = {}

        class FakeResp:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self, n=-1):
                return json.dumps({"choices": [{"message": {"content": "{}"}}]}).encode("utf-8")

        def fake_urlopen(req, timeout=None):
            captured["payload"] = json.loads(req.data.decode("utf-8"))
            return FakeResp()

        with (
            override_settings(LLM_API_KEY="test-key"),
            patch("apps.finance.llm._NO_REDIRECT_OPENER.open", side_effect=fake_urlopen),
        ):
            call_chat_completions(
                [{"role": "user", "content": "hi"}],
                response_schema=ReceiptExtractionSchema,
            )
        self.assertTrue(captured["payload"]["response_format"]["json_schema"]["strict"])

    def test_receipt_retry_preserves_verified_transactions(self):
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            receipt = Receipt.objects.create(
                user=self.alice,
                image=SimpleUploadedFile("r.png", _make_png_bytes(), content_type="image/png"),
            )
            verified_tx = Transaction.objects.create(
                user=self.alice,
                receipt=receipt,
                category=self.cat_groceries,
                description="Verified Item",
                amount=Decimal("10.00"),
                transaction_date=date(2026, 11, 1),
                is_verified=True,
            )
            unverified_tx = Transaction.objects.create(
                user=self.alice,
                receipt=receipt,
                category=self.cat_groceries,
                description="Stale Unverified",
                amount=Decimal("5.00"),
                transaction_date=date(2026, 11, 1),
                is_verified=False,
            )
            fake_json = json.dumps(
                {
                    "merchant_name": "Corner Shop",
                    "transaction_date": "2026-11-01",
                    "total_amount": "12.00",
                    "currency": "USD",
                    "items": [
                        {
                            "description": "Fresh Item",
                            "amount": "12.00",
                            "suggested_category": "Groceries",
                        }
                    ],
                }
            )
            fake_resp = {"choices": [{"message": {"content": fake_json}}]}
            with patch("apps.finance.tasks.call_chat_completions", return_value=fake_resp):
                status = process_receipt_image(str(receipt.id))

            self.assertEqual(status, Receipt.Status.PROCESSED)
            self.assertTrue(Transaction.objects.filter(pk=verified_tx.pk).exists())
            self.assertFalse(Transaction.objects.filter(pk=unverified_tx.pk).exists())
            self.assertTrue(
                Transaction.objects.filter(receipt=receipt, description="Fresh Item").exists()
            )

    def test_csv_currency_symbols_and_expenses_negative_normalization(self):
        self.assertEqual(_parse_amount("$1,234.50"), Decimal("1234.50"))
        self.assertEqual(_parse_amount("€45.20"), Decimal("45.20"))
        self.assertEqual(_parse_amount("£19.99"), Decimal("19.99"))
        self.assertEqual(_parse_amount("₹500.00"), Decimal("500.00"))
        self.assertEqual(_parse_amount("($45.00)"), Decimal("-45.00"))

        csv_bytes = (
            "date,description,amount\n"
            "2026-11-01,Payroll Deposit,2500.00\n"
            "2026-11-02,Grocery Store,($45.00)\n"
            "2026-11-03,Coffee,-€6.75\n"
        ).encode("utf-8")

        self.client.force_login(self.alice)
        with (
            patch("apps.finance.views.categorize_transactions_batch.delay") as mock_delay,
            self.captureOnCommitCallbacks(execute=True),
        ):
            resp = self.client.post(
                reverse("finance:csv_import"),
                {
                    "file": SimpleUploadedFile("bank.csv", csv_bytes, content_type="text/csv"),
                    "expenses_negative": "on",
                },
            )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Rows imported:</strong> 2")
        self.assertContains(resp, "Income/deposit rows skipped:</strong> 1")
        mock_delay.assert_called_once()
        amounts = dict(
            Transaction.objects.filter(user=self.alice).values_list("description", "amount")
        )
        self.assertEqual(amounts["Grocery Store"], Decimal("45.00"))
        self.assertEqual(amounts["Coffee"], Decimal("6.75"))
        self.assertNotIn("Payroll Deposit", amounts)

    def test_htmx_oob_header_sync_4xx_script_and_receipt_pagination(self):
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            for idx in range(22):
                Receipt.objects.create(
                    user=self.alice,
                    merchant_name=f"Store {idx}",
                    image=SimpleUploadedFile(
                        f"r{idx}.png", _make_png_bytes(), content_type="image/png"
                    ),
                )
            self.client.force_login(self.alice)
            page1 = self.client.get(reverse("finance:receipt_list"))
            self.assertEqual(page1.status_code, 200)
            self.assertContains(page1, "Page 1 of 2")
            self.assertContains(page1, "htmx:beforeSwap")

            page2 = self.client.get(reverse("finance:receipt_list") + "?page=2")
            self.assertEqual(page2.status_code, 200)
            self.assertContains(page2, "Page 2 of 2")

            receipt = Receipt.objects.filter(user=self.alice).first()
            poll = self.client.get(
                reverse("finance:receipt_detail", args=[receipt.id]) + "?partial=status",
                HTTP_HX_REQUEST="true",
            )
            self.assertEqual(poll.status_code, 200)
            self.assertContains(poll, 'id="receipt-header-title" hx-swap-oob="true"')
            self.assertContains(poll, 'id="receipt-header-status" hx-swap-oob="true"')

    def test_transactions_categories_and_signup_flows_and_isolation(self):
        tx_alice = Transaction.objects.create(
            user=self.alice,
            category=self.cat_dining,
            description="Sushi Bar",
            amount=Decimal("64.00"),
            transaction_date=date(2026, 12, 2),
            is_verified=True,
        )
        tx_alice_uncat = Transaction.objects.create(
            user=self.alice,
            category=None,
            description="Hardware Store",
            amount=Decimal("22.00"),
            transaction_date=date(2026, 11, 20),
            is_verified=False,
        )
        Transaction.objects.create(
            user=self.bob,
            category=self.cat_bob,
            description="Bob Private Expense",
            amount=Decimal("555.00"),
            transaction_date=date(2026, 12, 2),
        )

        # Transactions list & filters
        self.client.force_login(self.alice)
        resp = self.client.get(reverse("finance:transaction_list"))
        self.assertContains(resp, "Sushi Bar")
        self.assertContains(resp, "Hardware Store")
        self.assertNotContains(resp, "Bob Private Expense")

        filtered = self.client.get(
            reverse("finance:transaction_list"),
            {"q": "sushi", "status": "verified", "category": self.cat_dining.id},
        )
        self.assertContains(filtered, "Sushi Bar")
        self.assertNotContains(filtered, "Hardware Store")

        # Delete via list context returns empty body (removes row in place)
        del_resp = self.client.delete(
            reverse("finance:transaction_delete", args=[tx_alice_uncat.id]) + "?context=list",
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(del_resp.status_code, 200)
        self.assertEqual(del_resp.content, b"")
        self.assertFalse(Transaction.objects.filter(pk=tx_alice_uncat.pk).exists())

        # Categories CRUD (HTMX)
        cat_page = self.client.get(reverse("finance:category_list"))
        self.assertContains(cat_page, "Dining")
        create_resp = self.client.post(
            reverse("finance:category_create"),
            {"name": "Travel", "monthly_budget": "350.00"},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(create_resp.status_code, 200)
        travel = Category.objects.get(user=self.alice, name="Travel")
        self.assertEqual(travel.monthly_budget, Decimal("350.00"))

        edit_resp = self.client.post(
            reverse("finance:category_edit", args=[travel.id]),
            {"name": "Flights", "monthly_budget": "500.00"},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(edit_resp.status_code, 200)
        travel.refresh_from_db()
        self.assertEqual(travel.name, "Flights")

        # Cross-user isolation on categories & transactions
        self.client.force_login(self.bob)
        self.assertEqual(
            self.client.get(reverse("finance:category_edit", args=[travel.id])).status_code,
            404,
        )
        self.assertEqual(
            self.client.delete(reverse("finance:category_delete", args=[travel.id])).status_code,
            404,
        )
        bob_txs = self.client.get(reverse("finance:transaction_list"))
        self.assertNotContains(bob_txs, "Sushi Bar")
        self.assertContains(bob_txs, "Bob Private Expense")

        # Delete own category back as Alice
        self.client.force_login(self.alice)
        self.assertEqual(
            self.client.delete(
                reverse("finance:category_delete", args=[travel.id]),
                HTTP_HX_REQUEST="true",
            ).status_code,
            200,
        )
        self.assertFalse(Category.objects.filter(pk=travel.pk).exists())
        self.assertTrue(Transaction.objects.filter(pk=tx_alice.pk).exists())

        # Sign-Up flow creates custom User, logs in, and redirects
        self.client.logout()
        signup_resp = self.client.post(
            reverse("signup"),
            {
                "username": "carol",
                "email": "carol@example.com",
                "default_currency": "EUR",
                "password1": "Str0ngPass!123",
                "password2": "Str0ngPass!123",
            },
        )
        self.assertRedirects(signup_resp, reverse("finance:receipt_list"))
        carol = User.objects.get(username="carol")
        self.assertEqual(carol.email, "carol@example.com")
        self.assertEqual(carol.default_currency, "EUR")
        self.assertEqual(int(self.client.session["_auth_user_id"]), carol.id)

    def test_final_edge_case_fixes(self):
        # 1. OpenAI strict JSON schema requires every property on all object nodes
        schema = _make_strict_schema(ReceiptExtractionSchema)

        def _assert_all_required(node):
            if isinstance(node, dict):
                if node.get("type") == "object" and "properties" in node:
                    self.assertEqual(
                        set(node.get("required", [])),
                        set(node["properties"].keys()),
                    )
                    self.assertFalse(node.get("additionalProperties", True))
                for val in node.values():
                    _assert_all_required(val)
            elif isinstance(node, list):
                for item in node:
                    _assert_all_required(item)

        _assert_all_required(schema)

        # 2. Invalid date query params on /transactions/ return HTTP 200 without crashing
        self.client.force_login(self.alice)
        resp = self.client.get(
            reverse("finance:transaction_list"),
            {"start_date": "not-a-date", "end_date": "2026-99-99"},
        )
        self.assertEqual(resp.status_code, 200)

        # 3. Case-insensitive category uniqueness prevents "dining" when "Dining" exists
        dup_resp = self.client.post(
            reverse("finance:category_create"),
            {"name": "dining", "monthly_budget": "100.00"},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(dup_resp.status_code, 422)
        self.assertContains(
            dup_resp,
            "You already have a category with this name.",
            status_code=422,
        )
        self.assertEqual(
            Category.objects.filter(user=self.alice, name__iexact="dining").count(),
            1,
        )

    def test_placeholder_receipt_date_uses_fallback_date(self):
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            receipt = Receipt.objects.create(
                user=self.alice,
                image=SimpleUploadedFile("r.png", _make_png_bytes(), content_type="image/png"),
            )
            fake_json = json.dumps(
                {
                    "merchant_name": "Template Cafe",
                    "transaction_date": "MM/DD/YYYY",
                    "total_amount": "14.25",
                    "currency": "USD",
                    "items": [
                        {
                            "description": "Espresso",
                            "amount": "4.25",
                            "suggested_category": "Dining",
                        },
                        {
                            "description": "Pastry",
                            "amount": "10.00",
                            "suggested_category": "Dining",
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
            self.assertIsNone(receipt.transaction_date)

            txs = list(Transaction.objects.filter(receipt=receipt))
            self.assertEqual(len(txs), 2)
            today = timezone.localdate()
            for tx in txs:
                self.assertEqual(tx.transaction_date, today)

    def test_receipt_extraction_captures_tax_and_reconciles_total(self):
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            receipt = Receipt.objects.create(
                user=self.alice,
                image=SimpleUploadedFile("r.png", _make_png_bytes(), content_type="image/png"),
            )
            fake_json = json.dumps(
                {
                    "merchant_name": "Corner Market",
                    "transaction_date": "2026-12-10",
                    "total_amount": "15.65",
                    "tax_amount": "1.25",
                    "tip_amount": "0.00",
                    "currency": "USD",
                    "items": [
                        {
                            "description": "Sparkling Water",
                            "amount": "2.15",
                            "suggested_category": "Groceries",
                        },
                        {
                            "description": "Sandwich",
                            "amount": "8.75",
                            "suggested_category": "Dining",
                        },
                        {
                            "description": "Cookies",
                            "amount": "3.50",
                            "suggested_category": "Groceries",
                        },
                    ],
                }
            )
            fake_resp = {"choices": [{"message": {"content": fake_json}}]}
            with patch("apps.finance.tasks.call_chat_completions", return_value=fake_resp):
                result = process_receipt_image(str(receipt.id))

            receipt.refresh_from_db()
            self.assertEqual(result, Receipt.Status.PROCESSED)
            self.assertEqual(receipt.total_amount, Decimal("15.65"))

            txs = list(Transaction.objects.filter(receipt=receipt).order_by("id"))
            self.assertEqual(len(txs), 4)
            self.assertEqual(
                [tx.amount for tx in txs],
                [Decimal("2.15"), Decimal("8.75"), Decimal("3.50"), Decimal("1.25")],
            )
            self.assertEqual(sum(tx.amount for tx in txs), Decimal("15.65"))
            self.assertEqual(txs[-1].description, "Tax")

    def test_failed_receipt_list_label(self):
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            Receipt.objects.create(
                user=self.alice,
                image=SimpleUploadedFile("f.png", _make_png_bytes(), content_type="image/png"),
                merchant_name="",
                status=Receipt.Status.FAILED,
            )
            Receipt.objects.create(
                user=self.alice,
                image=SimpleUploadedFile("p.png", _make_png_bytes(), content_type="image/png"),
                merchant_name="",
                status=Receipt.Status.PENDING,
            )
            self.client.force_login(self.alice)
            resp = self.client.get(reverse("finance:receipt_list"))
            self.assertEqual(resp.status_code, 200)
            self.assertContains(resp, "Extraction failed")
            self.assertContains(resp, "Processing...")

    def test_tax_and_tip_word_boundary_matching(self):
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            receipt = Receipt.objects.create(
                user=self.alice,
                image=SimpleUploadedFile("r2.png", _make_png_bytes(), content_type="image/png"),
            )
            fake_json = json.dumps(
                {
                    "merchant_name": "City Travel & Shop",
                    "transaction_date": "2026-12-12",
                    "total_amount": "33.00",
                    "tax_amount": "2.00",
                    "tip_amount": "3.00",
                    "currency": "USD",
                    "items": [
                        {
                            "description": "Taxi fare",
                            "amount": "18.00",
                            "suggested_category": "Transport",
                        },
                        {
                            "description": "Multiple pack socks",
                            "amount": "10.00",
                            "suggested_category": "Shopping",
                        },
                    ],
                }
            )
            fake_resp = {"choices": [{"message": {"content": fake_json}}]}
            with patch("apps.finance.tasks.call_chat_completions", return_value=fake_resp):
                result = process_receipt_image(str(receipt.id))

            self.assertEqual(result, Receipt.Status.PROCESSED)
            descs = list(
                Transaction.objects.filter(receipt=receipt)
                .order_by("id")
                .values_list("description", flat=True)
            )
            self.assertEqual(descs, ["Taxi fare", "Multiple pack socks", "Tax", "Tip"])

    def test_monthly_trend_excludes_future_transactions(self):
        from datetime import timedelta
        from apps.finance.agent_tools import get_monthly_trend

        today = timezone.localdate()
        future_date = today + timedelta(days=45)
        Transaction.objects.create(
            user=self.alice,
            category=self.cat_dining,
            description="Current Lunch",
            amount=Decimal("20.00"),
            transaction_date=today,
        )
        Transaction.objects.create(
            user=self.alice,
            category=self.cat_dining,
            description="Future OCR Error",
            amount=Decimal("99.00"),
            transaction_date=future_date,
        )
        rows = get_monthly_trend(self.alice, months=3)
        months = [r["month"] for r in rows]
        self.assertIn(today.strftime("%Y-%m"), months)
        self.assertNotIn(future_date.strftime("%Y-%m"), months)

    def test_transaction_toggle_verify_for_csv_and_receipt(self):
        csv_tx = Transaction.objects.create(
            user=self.alice,
            receipt=None,
            category=self.cat_dining,
            description="Bank Coffee",
            amount=Decimal("4.50"),
            transaction_date=date(2026, 12, 1),
            is_verified=False,
            import_hash="abc123",
        )
        self.client.force_login(self.alice)
        url = reverse("finance:transaction_toggle_verify", args=[csv_tx.id])
        resp = self.client.post(f"{url}?context=list", HTTP_HX_REQUEST="true")
        self.assertEqual(resp.status_code, 200)
        csv_tx.refresh_from_db()
        self.assertTrue(csv_tx.is_verified)

        # Toggle back to unverified
        resp = self.client.post(f"{url}?context=list", HTTP_HX_REQUEST="true")
        self.assertEqual(resp.status_code, 200)
        csv_tx.refresh_from_db()
        self.assertFalse(csv_tx.is_verified)

        # Bob cannot toggle Alice's transaction
        self.client.force_login(self.bob)
        self.assertEqual(self.client.post(url).status_code, 404)

    def test_transaction_edit_date(self):
        tx = Transaction.objects.create(
            user=self.alice,
            category=self.cat_dining,
            description="Mistyped Date Lunch",
            amount=Decimal("12.00"),
            transaction_date=date(2026, 12, 1),
        )
        self.client.force_login(self.alice)
        resp = self.client.post(
            reverse("finance:transaction_edit", args=[tx.id]) + "?context=list",
            {
                "context": "list",
                "transaction_date": "2026-11-28",
                "description": "Corrected Lunch",
                "amount": "12.00",
                "category": self.cat_dining.id,
            },
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(resp.status_code, 200)
        tx.refresh_from_db()
        self.assertEqual(tx.transaction_date, date(2026, 11, 28))
        self.assertEqual(tx.description, "Corrected Lunch")

    def test_multi_currency_tracking_and_aggregation(self):
        from apps.finance.agent_tools import get_budget_status, get_monthly_trend

        today = timezone.localdate()
        Transaction.objects.create(
            user=self.alice,
            category=self.cat_dining,
            description="US Dinner",
            amount=Decimal("50.00"),
            currency="USD",
            transaction_date=today,
        )
        Transaction.objects.create(
            user=self.alice,
            category=self.cat_dining,
            description="Paris Cafe",
            amount=Decimal("30.00"),
            currency="EUR",
            transaction_date=today,
        )
        by_cat = get_spending_by_category(self.alice, today.isoformat(), today.isoformat())
        self.assertEqual(
            {(r["category"], r["currency"]): r["total_spent"] for r in by_cat},
            {("Dining", "USD"): "50.00", ("Dining", "EUR"): "30.00"},
        )
        trend = get_monthly_trend(self.alice, months=1)
        self.assertEqual(
            {(r["month"], r["currency"]): r["total_spent"] for r in trend},
            {
                (today.strftime("%Y-%m"), "USD"): "50.00",
                (today.strftime("%Y-%m"), "EUR"): "30.00",
            },
        )
        budget = {
            r["category"]: r
            for r in get_budget_status(self.alice, year=today.year, month=today.month)
        }
        self.assertEqual(budget["Dining"]["currency"], "USD")
        self.assertEqual(budget["Dining"]["spent"], "50.00")
        self.assertEqual(budget["Dining"]["other_currencies_excluded"], {"EUR": "30.00"})

        self.client.force_login(self.alice)
        resp = self.client.get(reverse("finance:transaction_list"))
        self.assertContains(resp, "EUR 30.00")
        self.assertContains(resp, "USD 50.00")

    def test_receipt_retry_delete_and_transient_error(self):
        import os
        from apps.finance.llm import TransientLLMError

        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            receipt = Receipt.objects.create(
                user=self.alice,
                image=SimpleUploadedFile("retry.png", _make_png_bytes(), content_type="image/png"),
                status=Receipt.Status.FAILED,
            )
            image_path = receipt.image.path

            # Transient error during a direct call marks FAILED after no Celery task ID
            with patch(
                "apps.finance.tasks.call_chat_completions",
                side_effect=TransientLLMError("HTTP 503"),
            ):
                status = process_receipt_image(str(receipt.id))
            self.assertEqual(status, Receipt.Status.FAILED)

            # UI retry re-queues FAILED receipt and switches status to PENDING
            self.client.force_login(self.alice)
            with (
                patch("apps.finance.views.process_receipt_image.delay") as mock_delay,
                self.captureOnCommitCallbacks(execute=True),
            ):
                resp = self.client.post(reverse("finance:receipt_retry", args=[receipt.id]))
            self.assertEqual(resp.status_code, 302)
            receipt.refresh_from_db()
            self.assertEqual(receipt.status, Receipt.Status.PENDING)
            mock_delay.assert_called_once_with(str(receipt.id))

            # Bob cannot retry or delete Alice's receipt
            self.client.force_login(self.bob)
            self.assertEqual(
                self.client.post(reverse("finance:receipt_retry", args=[receipt.id])).status_code,
                404,
            )
            self.assertEqual(
                self.client.delete(reverse("finance:receipt_delete", args=[receipt.id])).status_code,
                404,
            )

            # Alice deletes receipt and stored image is cleaned up
            self.client.force_login(self.alice)
            with self.captureOnCommitCallbacks(execute=True):
                resp = self.client.post(
                    reverse("finance:receipt_delete", args=[receipt.id]),
                    HTTP_HX_REQUEST="true",
                )
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp["HX-Redirect"], reverse("finance:receipt_list"))
            self.assertFalse(Receipt.objects.filter(pk=receipt.id).exists())
            self.assertFalse(os.path.exists(image_path))

    def test_budget_assistant_multi_turn_history(self):
        captured_messages: list[list[dict]] = []

        def fake_call(messages, **kwargs):
            captured_messages.append(list(messages))
            idx = len(captured_messages)
            return {"choices": [{"message": {"content": f"Reply {idx}"}}]}

        self.client.force_login(self.alice)
        with patch("apps.finance.assistant.call_chat_completions", side_effect=fake_call):
            r1 = self.client.post(
                reverse("finance:budget_assistant_ask"),
                {"question": "How much on dining?"},
                HTTP_HX_REQUEST="true",
            )
            r2 = self.client.post(
                reverse("finance:budget_assistant_ask"),
                {"question": "What about the month before?"},
                HTTP_HX_REQUEST="true",
            )
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r2.status_code, 200)
        # Second LLM call includes prior user + assistant turn
        self.assertEqual(
            [(m["role"], m["content"]) for m in captured_messages[1][1:]],
            [
                ("user", "How much on dining?"),
                ("assistant", "Reply 1"),
                ("user", "What about the month before?"),
            ],
        )

        # Page reload shows persisted history
        page = self.client.get(reverse("finance:budget_assistant"))
        self.assertContains(page, "How much on dining?")
        self.assertContains(page, "Reply 1")

        # Clear resets session history
        clear_resp = self.client.post(reverse("finance:budget_assistant_clear"))
        self.assertEqual(clear_resp.status_code, 302)
        page_after = self.client.get(reverse("finance:budget_assistant"))
        self.assertNotContains(page_after, "How much on dining?")








