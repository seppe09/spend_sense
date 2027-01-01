from django.urls import path

from . import views

app_name = "finance"

urlpatterns = [
    path("", views.receipt_list, name="receipt_list"),
    path("receipts/upload/", views.receipt_upload, name="receipt_upload"),
    path("receipts/<uuid:receipt_id>/", views.receipt_detail, name="receipt_detail"),
    path("receipts/<uuid:receipt_id>/image/", views.receipt_image, name="receipt_image"),
    path(
        "receipts/<uuid:receipt_id>/verify-all/",
        views.receipt_verify_all,
        name="receipt_verify_all",
    ),
    path(
        "receipts/<uuid:receipt_id>/retry/",
        views.receipt_retry,
        name="receipt_retry",
    ),
    path(
        "receipts/<uuid:receipt_id>/delete/",
        views.receipt_delete,
        name="receipt_delete",
    ),
    path("transactions/", views.transaction_list, name="transaction_list"),
    path("transactions/<int:tx_id>/edit/", views.transaction_edit, name="transaction_edit"),
    path(
        "transactions/<int:tx_id>/toggle-verify/",
        views.transaction_toggle_verify,
        name="transaction_toggle_verify",
    ),
    path(
        "transactions/<int:tx_id>/delete/",
        views.transaction_delete,
        name="transaction_delete",
    ),
    path("categories/", views.category_list, name="category_list"),
    path("categories/create/", views.category_create, name="category_create"),
    path(
        "categories/<int:category_id>/edit/",
        views.category_edit,
        name="category_edit",
    ),
    path(
        "categories/<int:category_id>/delete/",
        views.category_delete,
        name="category_delete",
    ),
    path("imports/csv/", views.csv_import, name="csv_import"),
    path("assistant/", views.budget_assistant, name="budget_assistant"),
    path("assistant/ask/", views.budget_assistant_ask, name="budget_assistant_ask"),
    path("assistant/clear/", views.budget_assistant_clear, name="budget_assistant_clear"),
]
