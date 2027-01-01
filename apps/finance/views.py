from datetime import date
from decimal import Decimal
import mimetypes

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods, require_POST

from .assistant import MAX_HISTORY_MESSAGES, MAX_QUESTION_LENGTH, run_budget_assistant
from .csv_import import CSVImportError, chunk_ids, parse_and_import_csv
from .forms import CategoryForm, CSVUploadForm, ReceiptUploadForm, TransactionEditForm
from .models import Category, Receipt, Transaction
from .ratelimit import is_rate_limited
from .tasks import categorize_transactions_batch, process_receipt_image


def _is_htmx(request) -> bool:
    return request.headers.get("HX-Request") == "true"


def _receipt_detail_context(user, receipt: Receipt) -> dict:
    transactions = (
        Transaction.objects.filter(user=user, receipt=receipt)
        .select_related("category")
        .order_by("id")
    )
    verified_count = sum(1 for tx in transactions if tx.is_verified)
    total_count = len(transactions)
    items_total = sum((tx.amount for tx in transactions), Decimal("0.00"))
    total_mismatch = (
        receipt.total_amount is not None and items_total != receipt.total_amount
    )
    return {
        "receipt": receipt,
        "transactions": transactions,
        "categories": Category.objects.filter(user=user),
        "verified_count": verified_count,
        "total_count": total_count,
        "all_verified": total_count > 0 and verified_count == total_count,
        "items_total": items_total,
        "total_mismatch": total_mismatch,
    }


@login_required
def receipt_list(request):
    qs = Receipt.objects.filter(user=request.user).order_by("-created_at")
    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "finance/receipt_list.html",
        {"receipts": page_obj, "page_obj": page_obj},
    )


@login_required
@require_http_methods(["GET", "POST"])
def receipt_upload(request):
    if request.method == "POST":
        if is_rate_limited("receipt_upload", request.user.id, limit=20, window_seconds=3600):
            messages.error(request, "Too many receipt uploads. Please try again later.")
            return render(
                request,
                "finance/receipt_upload.html",
                {"form": ReceiptUploadForm()},
                status=429,
            )
        form = ReceiptUploadForm(request.POST, request.FILES)
        if form.is_valid():
            receipt = form.save(commit=False)
            receipt.user = request.user
            receipt.currency = request.user.default_currency
            receipt.status = Receipt.Status.PENDING
            receipt.save()
            receipt_id = str(receipt.id)
            transaction.on_commit(lambda rid=receipt_id: process_receipt_image.delay(rid))
            messages.success(
                request,
                "Receipt uploaded and queued for AI extraction.",
            )
            return redirect("finance:receipt_detail", receipt_id=receipt.id)
    else:
        form = ReceiptUploadForm()
    return render(request, "finance/receipt_upload.html", {"form": form})


@login_required
def receipt_detail(request, receipt_id):
    receipt = get_object_or_404(
        Receipt.objects.filter(user=request.user),
        pk=receipt_id,
    )
    context = _receipt_detail_context(request.user, receipt)
    if _is_htmx(request) and request.GET.get("partial") == "status":
        context["is_polling"] = True
        return render(request, "finance/partials/receipt_review_panel.html", context)
    return render(request, "finance/receipt_detail.html", context)


_SAFE_RECEIPT_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/gif",
}


@login_required
def receipt_image(request, receipt_id):
    """Stream a receipt image only to its owning authenticated user."""
    receipt = get_object_or_404(
        Receipt.objects.filter(user=request.user),
        pk=receipt_id,
    )
    if not receipt.image:
        raise Http404("Receipt image not found.")
    try:
        fh = receipt.image.open("rb")
    except OSError as exc:
        raise Http404("Receipt image not found.") from exc
    guessed, _ = mimetypes.guess_type(receipt.image.name)
    content_type = guessed if guessed in _SAFE_RECEIPT_MIME_TYPES else "application/octet-stream"
    response = FileResponse(fh, content_type=content_type)
    response["Content-Disposition"] = "inline"
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, max-age=3600"
    return response


@login_required
@require_http_methods(["GET", "POST"])
def transaction_edit(request, tx_id):
    tx = get_object_or_404(
        Transaction.objects.filter(user=request.user).select_related("category", "receipt"),
        pk=tx_id,
    )
    list_context = (request.GET.get("context") or request.POST.get("context")) == "list"
    row_ctx = {"tx": tx, "show_meta": list_context}

    if request.method == "POST":
        form = TransactionEditForm(request.POST, instance=tx, user=request.user)
        if form.is_valid():
            updated = form.save(commit=False)
            updated.user = request.user
            updated.save()
            if _is_htmx(request):
                if not list_context and tx.receipt_id:
                    receipt = get_object_or_404(
                        Receipt.objects.filter(user=request.user),
                        pk=tx.receipt_id,
                    )
                    response = render(
                        request,
                        "finance/partials/transaction_table.html",
                        _receipt_detail_context(request.user, receipt),
                    )
                    response["HX-Retarget"] = "#transaction-table"
                    response["HX-Reswap"] = "outerHTML"
                    return response
                return render(
                    request,
                    "finance/partials/transaction_row.html",
                    {"tx": updated, "show_meta": list_context},
                )
            if list_context:
                return redirect("finance:transaction_list")
            if tx.receipt_id:
                return redirect("finance:receipt_detail", receipt_id=tx.receipt_id)
            return redirect("finance:transaction_list")
        # Invalid POST: re-render inline edit form with errors
        return render(
            request,
            "finance/partials/transaction_edit_row.html",
            {"tx": tx, "form": form, "show_meta": list_context},
            status=422 if _is_htmx(request) else 200,
        )

    if request.GET.get("cancel") == "1" and _is_htmx(request):
        return render(request, "finance/partials/transaction_row.html", row_ctx)

    form = TransactionEditForm(instance=tx, user=request.user)
    return render(
        request,
        "finance/partials/transaction_edit_row.html",
        {"tx": tx, "form": form, "show_meta": list_context},
    )


@login_required
@require_http_methods(["DELETE", "POST"])
def transaction_delete(request, tx_id):
    tx = get_object_or_404(
        Transaction.objects.filter(user=request.user),
        pk=tx_id,
    )
    list_context = (request.GET.get("context") or request.POST.get("context")) == "list"
    receipt_id = tx.receipt_id
    tx.delete()
    if _is_htmx(request):
        if list_context or not receipt_id:
            return HttpResponse("")
        receipt = get_object_or_404(
            Receipt.objects.filter(user=request.user),
            pk=receipt_id,
        )
        context = _receipt_detail_context(request.user, receipt)
        return render(
            request,
            "finance/partials/transaction_table.html",
            context,
        )
    if list_context:
        return redirect("finance:transaction_list")
    if receipt_id:
        return redirect("finance:receipt_detail", receipt_id=receipt_id)
    return redirect("finance:transaction_list")


@login_required
@require_POST
def transaction_toggle_verify(request, tx_id):
    tx = get_object_or_404(
        Transaction.objects.filter(user=request.user).select_related("category", "receipt"),
        pk=tx_id,
    )
    list_context = (request.GET.get("context") or request.POST.get("context")) == "list"
    tx.is_verified = not tx.is_verified
    tx.save(update_fields=["is_verified"])
    if _is_htmx(request):
        if not list_context and tx.receipt_id:
            receipt = get_object_or_404(
                Receipt.objects.filter(user=request.user),
                pk=tx.receipt_id,
            )
            response = render(
                request,
                "finance/partials/transaction_table.html",
                _receipt_detail_context(request.user, receipt),
            )
            response["HX-Retarget"] = "#transaction-table"
            response["HX-Reswap"] = "outerHTML"
            return response
        return render(
            request,
            "finance/partials/transaction_row.html",
            {"tx": tx, "show_meta": list_context},
        )
    if list_context or not tx.receipt_id:
        return redirect("finance:transaction_list")
    return redirect("finance:receipt_detail", receipt_id=tx.receipt_id)


@login_required
def transaction_list(request):
    qs = (
        Transaction.objects.filter(user=request.user)
        .select_related("category", "receipt")
        .order_by("-transaction_date", "-created_at")
    )

    q = (request.GET.get("q") or "").strip()
    category_param = (request.GET.get("category") or "").strip()
    start_date = (request.GET.get("start_date") or "").strip()
    end_date = (request.GET.get("end_date") or "").strip()
    status_param = (request.GET.get("status") or "").strip()

    if q:
        qs = qs.filter(
            Q(description__icontains=q) | Q(receipt__merchant_name__icontains=q)
        )
    if category_param == "uncategorized":
        qs = qs.filter(category__isnull=True)
    elif category_param.isdigit() and len(category_param) <= 18:
        qs = qs.filter(category_id=int(category_param), category__user=request.user)
    elif category_param:
        qs = qs.none()
    if start_date:
        try:
            qs = qs.filter(transaction_date__gte=date.fromisoformat(start_date))
        except ValueError:
            pass
    if end_date:
        try:
            qs = qs.filter(transaction_date__lte=date.fromisoformat(end_date))
        except ValueError:
            pass
    if status_param == "verified":
        qs = qs.filter(is_verified=True)
    elif status_param == "unverified":
        qs = qs.filter(is_verified=False)

    paginator = Paginator(qs, 25)
    page_obj = paginator.get_page(request.GET.get("page"))

    query_params = request.GET.copy()
    query_params.pop("page", None)

    return render(
        request,
        "finance/transaction_list.html",
        {
            "transactions": page_obj,
            "page_obj": page_obj,
            "categories": Category.objects.filter(user=request.user),
            "filters": {
                "q": q,
                "category": category_param,
                "start_date": start_date,
                "end_date": end_date,
                "status": status_param,
            },
            "querystring": query_params.urlencode(),
        },
    )


def _category_table_context(user) -> dict:
    return {"categories": Category.objects.filter(user=user).order_by("name")}


@login_required
def category_list(request):
    return render(
        request,
        "finance/category_list.html",
        {
            **_category_table_context(request.user),
            "form": CategoryForm(user=request.user),
        },
    )


@login_required
@require_POST
def category_create(request):
    form = CategoryForm(request.POST, user=request.user)
    if form.is_valid():
        category = form.save(commit=False)
        category.user = request.user
        try:
            with transaction.atomic():
                category.save()
        except IntegrityError:
            form.add_error("name", "You already have a category with this name.")
        else:
            if _is_htmx(request):
                return render(
                    request,
                    "finance/partials/category_table.html",
                    _category_table_context(request.user),
                )
            messages.success(request, f"Category '{category.name}' created.")
            return redirect("finance:category_list")

    if _is_htmx(request):
        return render(
            request,
            "finance/partials/category_table.html",
            {**_category_table_context(request.user), "create_error": form.errors},
            status=422,
        )
    return render(
        request,
        "finance/category_list.html",
        {**_category_table_context(request.user), "form": form},
    )


@login_required
@require_http_methods(["GET", "POST"])
def category_edit(request, category_id):
    category = get_object_or_404(
        Category.objects.filter(user=request.user),
        pk=category_id,
    )
    if request.method == "POST":
        form = CategoryForm(request.POST, instance=category, user=request.user)
        if form.is_valid():
            updated = form.save(commit=False)
            updated.user = request.user
            try:
                with transaction.atomic():
                    updated.save()
            except IntegrityError:
                form.add_error("name", "You already have a category with this name.")
            else:
                if _is_htmx(request):
                    return render(
                        request,
                        "finance/partials/category_row.html",
                        {"category": updated},
                    )
                return redirect("finance:category_list")
        return render(
            request,
            "finance/partials/category_edit_row.html",
            {"category": category, "form": form},
            status=422 if _is_htmx(request) else 200,
        )

    if request.GET.get("cancel") == "1" and _is_htmx(request):
        return render(
            request,
            "finance/partials/category_row.html",
            {"category": category},
        )

    form = CategoryForm(instance=category, user=request.user)
    return render(
        request,
        "finance/partials/category_edit_row.html",
        {"category": category, "form": form},
    )


@login_required
@require_http_methods(["DELETE", "POST"])
def category_delete(request, category_id):
    category = get_object_or_404(
        Category.objects.filter(user=request.user),
        pk=category_id,
    )
    category.delete()
    if _is_htmx(request):
        return render(
            request,
            "finance/partials/category_table.html",
            _category_table_context(request.user),
        )
    messages.success(request, "Category deleted.")
    return redirect("finance:category_list")


@login_required
@require_POST
def receipt_verify_all(request, receipt_id):
    receipt = get_object_or_404(
        Receipt.objects.filter(user=request.user),
        pk=receipt_id,
    )
    Transaction.objects.filter(user=request.user, receipt=receipt).update(
        is_verified=True
    )
    context = _receipt_detail_context(request.user, receipt)
    if _is_htmx(request):
        return render(request, "finance/partials/transaction_table.html", context)
    messages.success(request, "All transactions on this receipt have been verified.")
    return redirect("finance:receipt_detail", receipt_id=receipt.id)


@login_required
@require_POST
def receipt_retry(request, receipt_id):
    """Re-queue a FAILED receipt for AI extraction."""
    receipt = get_object_or_404(
        Receipt.objects.filter(user=request.user),
        pk=receipt_id,
    )
    if receipt.status == Receipt.Status.PENDING:
        messages.info(request, "This receipt is already queued for extraction.")
        return redirect("finance:receipt_detail", receipt_id=receipt.id)
    if receipt.status != Receipt.Status.FAILED:
        messages.info(request, "Only failed receipts can be retried.")
        return redirect("finance:receipt_detail", receipt_id=receipt.id)

    receipt.status = Receipt.Status.PENDING
    receipt.save(update_fields=["status"])
    rid = str(receipt.id)
    transaction.on_commit(lambda receipt_pk=rid: process_receipt_image.delay(receipt_pk))
    messages.success(request, "Receipt re-queued for AI extraction.")
    return redirect("finance:receipt_detail", receipt_id=receipt.id)


@login_required
@require_http_methods(["DELETE", "POST"])
def receipt_delete(request, receipt_id):
    """Delete a receipt, its linked transactions, and its stored image file."""
    receipt = get_object_or_404(
        Receipt.objects.filter(user=request.user),
        pk=receipt_id,
    )
    image_storage = receipt.image.storage if receipt.image else None
    image_name = receipt.image.name if receipt.image else ""
    receipt.delete()
    if image_storage and image_name:
        def _cleanup_image(storage=image_storage, name=image_name):
            try:
                storage.delete(name)
            except OSError:
                pass
        transaction.on_commit(_cleanup_image)
    messages.success(request, "Receipt deleted.")
    if _is_htmx(request):
        response = HttpResponse("")
        response["HX-Redirect"] = reverse("finance:receipt_list")
        return response
    return redirect("finance:receipt_list")


@login_required
@require_http_methods(["GET", "POST"])
def csv_import(request):
    summary = None
    if request.method == "POST":
        if is_rate_limited("csv_import", request.user.id, limit=10, window_seconds=3600):
            messages.error(request, "Too many CSV imports. Please try again later.")
            return render(
                request,
                "finance/csv_import.html",
                {"form": CSVUploadForm(), "summary": None},
                status=429,
            )
        form = CSVUploadForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                result = parse_and_import_csv(
                    request.user,
                    form.cleaned_data["file"],
                    expenses_negative=form.cleaned_data["expenses_negative"],
                )
            except CSVImportError as exc:
                form.add_error("file", str(exc))
            else:
                batches = chunk_ids(result.imported_ids)
                user_id = request.user.id
                for batch in batches:
                    transaction.on_commit(
                        lambda uid=user_id, b=batch: categorize_transactions_batch.delay(uid, b)
                    )
                summary = {
                    "rows_imported": result.rows_imported,
                    "duplicates_skipped": result.duplicates_skipped,
                    "income_skipped": result.income_skipped,
                    "rows_queued": result.rows_queued,
                    "batches_queued": len(batches),
                    "errors": result.errors,
                }
                form = CSVUploadForm()
    else:
        form = CSVUploadForm()

    return render(
        request,
        "finance/csv_import.html",
        {"form": form, "summary": summary},
    )


ASSISTANT_HISTORY_SESSION_KEY = "budget_assistant_history"


def _history_to_messages(exchanges: list[dict]) -> list[dict[str, str]]:
    messages: list[dict[str, str]] = []
    for ex in exchanges:
        if not isinstance(ex, dict):
            continue
        q = ex.get("question")
        a = ex.get("answer")
        if isinstance(q, str) and q.strip() and isinstance(a, str) and a.strip():
            messages.append({"role": "user", "content": q.strip()})
            messages.append({"role": "assistant", "content": a.strip()})
    return messages[-MAX_HISTORY_MESSAGES:]


@login_required
def budget_assistant(request):
    history_exchanges = request.session.get(ASSISTANT_HISTORY_SESSION_KEY, [])
    return render(
        request,
        "finance/budget_assistant.html",
        {"history_exchanges": history_exchanges},
    )


@login_required
@require_POST
def budget_assistant_clear(request):
    request.session.pop(ASSISTANT_HISTORY_SESSION_KEY, None)
    return redirect("finance:budget_assistant")


@login_required
@require_POST
def budget_assistant_ask(request):
    question = (request.POST.get("question") or "").strip()
    if not question:
        return render(
            request,
            "finance/partials/chat_exchange.html",
            {"question": "", "error": "Please enter a question."},
            status=400 if _is_htmx(request) else 200,
        )
    if len(question) > MAX_QUESTION_LENGTH:
        return render(
            request,
            "finance/partials/chat_exchange.html",
            {
                "question": "",
                "error": f"Question is too long (maximum {MAX_QUESTION_LENGTH} characters).",
            },
            status=400 if _is_htmx(request) else 200,
        )

    if is_rate_limited("assistant_ask", request.user.id, limit=20, window_seconds=600):
        return render(
            request,
            "finance/partials/chat_exchange.html",
            {
                "question": "",
                "error": "Too many assistant requests. Please wait a few minutes and try again.",
            },
            status=429,
        )

    existing_exchanges = request.session.get(ASSISTANT_HISTORY_SESSION_KEY, [])
    if not isinstance(existing_exchanges, list):
        existing_exchanges = []
    history_messages = _history_to_messages(existing_exchanges)
    reply = run_budget_assistant(request.user, question, history=history_messages)
    context = {
        "question": question,
        "answer": reply.answer,
        "tools_used": reply.tools_used,
        "error": reply.error,
    }
    if not reply.error and reply.answer:
        max_exchanges = MAX_HISTORY_MESSAGES // 2
        updated_exchanges = [*existing_exchanges, context][-max_exchanges:]
        request.session[ASSISTANT_HISTORY_SESSION_KEY] = updated_exchanges
    if _is_htmx(request):
        return render(request, "finance/partials/chat_exchange.html", context)
    return render(
        request,
        "finance/budget_assistant.html",
        {"history_exchanges": request.session.get(ASSISTANT_HISTORY_SESSION_KEY, [])},
    )
