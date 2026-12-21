from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from .assistant import run_budget_assistant
from .csv_import import CSVImportError, chunk_ids, parse_and_import_csv
from .forms import CSVUploadForm, ReceiptUploadForm, TransactionEditForm
from .models import Category, Receipt, Transaction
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
    return {
        "receipt": receipt,
        "transactions": transactions,
        "categories": Category.objects.filter(user=user),
        "verified_count": verified_count,
        "total_count": total_count,
        "all_verified": total_count > 0 and verified_count == total_count,
    }


@login_required
def receipt_list(request):
    receipts = Receipt.objects.filter(user=request.user).order_by("-created_at")
    return render(request, "finance/receipt_list.html", {"receipts": receipts})


@login_required
@require_http_methods(["GET", "POST"])
def receipt_upload(request):
    if request.method == "POST":
        form = ReceiptUploadForm(request.POST, request.FILES)
        if form.is_valid():
            receipt = form.save(commit=False)
            receipt.user = request.user
            receipt.currency = request.user.default_currency
            receipt.status = Receipt.Status.PENDING
            receipt.save()
            process_receipt_image.delay(str(receipt.id))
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
        return render(request, "finance/partials/receipt_review_panel.html", context)
    return render(request, "finance/receipt_detail.html", context)


@login_required
@require_http_methods(["GET", "POST"])
def transaction_edit(request, tx_id):
    tx = get_object_or_404(
        Transaction.objects.filter(user=request.user).select_related("category", "receipt"),
        pk=tx_id,
    )
    if request.method == "POST":
        form = TransactionEditForm(request.POST, instance=tx, user=request.user)
        if form.is_valid():
            updated = form.save(commit=False)
            updated.user = request.user
            updated.save()
            if _is_htmx(request):
                return render(
                    request,
                    "finance/partials/transaction_row.html",
                    {"tx": updated},
                )
            if tx.receipt_id:
                return redirect("finance:receipt_detail", receipt_id=tx.receipt_id)
            return redirect("finance:receipt_list")
        # Invalid POST: re-render inline edit form with errors
        return render(
            request,
            "finance/partials/transaction_edit_row.html",
            {"tx": tx, "form": form},
            status=422 if _is_htmx(request) else 200,
        )

    if request.GET.get("cancel") == "1" and _is_htmx(request):
        return render(request, "finance/partials/transaction_row.html", {"tx": tx})

    form = TransactionEditForm(instance=tx, user=request.user)
    return render(
        request,
        "finance/partials/transaction_edit_row.html",
        {"tx": tx, "form": form},
    )


@login_required
@require_http_methods(["DELETE", "POST"])
def transaction_delete(request, tx_id):
    tx = get_object_or_404(
        Transaction.objects.filter(user=request.user),
        pk=tx_id,
    )
    receipt_id = tx.receipt_id
    tx.delete()
    if _is_htmx(request):
        if receipt_id:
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
        return HttpResponse("")
    if receipt_id:
        return redirect("finance:receipt_detail", receipt_id=receipt_id)
    return redirect("finance:receipt_list")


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
@require_http_methods(["GET", "POST"])
def csv_import(request):
    summary = None
    if request.method == "POST":
        form = CSVUploadForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                result = parse_and_import_csv(request.user, form.cleaned_data["file"])
            except CSVImportError as exc:
                form.add_error("file", str(exc))
            else:
                batches = chunk_ids(result.imported_ids)
                for batch in batches:
                    categorize_transactions_batch.delay(request.user.id, batch)
                summary = {
                    "rows_imported": result.rows_imported,
                    "duplicates_skipped": result.duplicates_skipped,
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


@login_required
def budget_assistant(request):
    return render(request, "finance/budget_assistant.html")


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

    reply = run_budget_assistant(request.user, question)
    context = {
        "question": question,
        "answer": reply.answer,
        "tools_used": reply.tools_used,
        "error": reply.error,
    }
    if _is_htmx(request):
        return render(request, "finance/partials/chat_exchange.html", context)
    return render(request, "finance/budget_assistant.html", {"last_exchange": context})
