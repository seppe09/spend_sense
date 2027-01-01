"""Bank statement CSV parsing, deduplication, and import helpers."""

import csv
import hashlib
import io
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from django.db import transaction

from .models import Transaction

REQUIRED_COLUMNS = ("date", "description", "amount")
DATE_FORMATS = ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%Y/%m/%d")
CATEGORIZATION_BATCH_SIZE = 25
MAX_CSV_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_CSV_ROWS = 5000
MAX_AMOUNT_ABS = Decimal("10000000000")


class CSVImportError(ValueError):
    """Raised when an uploaded CSV file cannot be parsed."""


@dataclass
class CSVImportResult:
    rows_imported: int
    duplicates_skipped: int
    rows_queued: int
    imported_ids: list[int]
    errors: list[str]
    income_skipped: int = 0


def compute_import_hash(
    user_id: int,
    tx_date: date,
    amount: Decimal,
    description: str,
) -> str:
    """Return deterministic SHA-256 hash for user_id + date + amount + description."""
    normalized_amount = f"{amount.quantize(Decimal('0.01'))}"
    normalized_desc = " ".join(description.strip().split()).lower()
    raw = f"{user_id}|{tx_date.isoformat()}|{normalized_amount}|{normalized_desc}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _parse_date(value: str) -> date:
    text = value.strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return date.fromisoformat(text)


def _parse_amount(value: str) -> Decimal:
    cleaned = value.strip()
    is_accounting_negative = cleaned.startswith("(") and cleaned.endswith(")")
    if is_accounting_negative:
        cleaned = cleaned[1:-1].strip()

    for token in (",", "$", "€", "£", "₹", " "):
        cleaned = cleaned.replace(token, "")
    if not cleaned:
        raise InvalidOperation("Empty amount")

    amount = Decimal(cleaned)
    if not amount.is_finite():
        raise InvalidOperation("Non-finite amount")
    if abs(amount) >= MAX_AMOUNT_ABS:
        raise InvalidOperation("Amount out of range")
    amount = amount.quantize(Decimal("0.01"))
    if is_accounting_negative and amount > 0:
        amount = -amount
    return amount


def parse_and_import_csv(
    user,
    uploaded_file,
    *,
    expenses_negative: bool = False,
) -> CSVImportResult:
    """Parse a bank CSV file, skip duplicates by SHA-256 import_hash, and insert new rows."""
    raw_bytes = uploaded_file.read(MAX_CSV_BYTES + 1)
    if len(raw_bytes) > MAX_CSV_BYTES:
        raise CSVImportError("CSV file exceeds maximum allowed size of 5 MB.")
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw_bytes.decode("latin-1")

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise CSVImportError("The uploaded CSV file is empty or missing headers.")

    normalized_headers = {name.strip().lower(): name for name in reader.fieldnames if name}
    missing = [col for col in REQUIRED_COLUMNS if col not in normalized_headers]
    if missing:
        raise CSVImportError(
            f"Missing required CSV column(s): {', '.join(missing)}. "
            "Expected headers: date, description, amount."
        )

    date_col = normalized_headers["date"]
    desc_col = normalized_headers["description"]
    amount_col = normalized_headers["amount"]

    candidates: list[tuple[str, date, str, Decimal]] = []
    seen_in_file: set[str] = set()
    duplicates_skipped = 0
    income_skipped = 0
    errors: list[str] = []

    for row_num, row in enumerate(reader, start=2):
        if row_num - 1 > MAX_CSV_ROWS:
            raise CSVImportError(f"CSV file exceeds maximum allowed limit of {MAX_CSV_ROWS} rows.")
        raw_date = (row.get(date_col) or "").strip()
        raw_desc = (row.get(desc_col) or "").strip()
        raw_amount = (row.get(amount_col) or "").strip()

        if not raw_date and not raw_desc and not raw_amount:
            continue

        if not raw_desc:
            errors.append(f"Row {row_num}: missing description.")
            continue

        try:
            tx_date = _parse_date(raw_date)
        except ValueError:
            errors.append(f"Row {row_num}: invalid date '{raw_date}'.")
            continue

        try:
            amount = _parse_amount(raw_amount)
        except (InvalidOperation, ValueError):
            errors.append(f"Row {row_num}: invalid amount '{raw_amount}'.")
            continue

        if expenses_negative:
            if amount > 0:
                income_skipped += 1
                continue
            amount = abs(amount)

        desc = raw_desc[:255]
        row_hash = compute_import_hash(user.id, tx_date, amount, desc)
        if row_hash in seen_in_file:
            duplicates_skipped += 1
            continue
        seen_in_file.add(row_hash)
        candidates.append((row_hash, tx_date, desc, amount))

    if not candidates:
        return CSVImportResult(
            rows_imported=0,
            duplicates_skipped=duplicates_skipped,
            rows_queued=0,
            imported_ids=[],
            errors=errors,
            income_skipped=income_skipped,
        )

    candidate_hashes = [item[0] for item in candidates]
    existing_hashes = set(
        Transaction.objects.filter(
            user=user,
            import_hash__in=candidate_hashes,
        ).values_list("import_hash", flat=True)
    )

    default_currency = (getattr(user, "default_currency", "USD") or "USD").upper()[:3]
    to_create: list[Transaction] = []
    for row_hash, tx_date, desc, amount in candidates:
        if row_hash in existing_hashes:
            duplicates_skipped += 1
            continue
        to_create.append(
            Transaction(
                user=user,
                receipt=None,
                category=None,
                description=desc,
                amount=amount,
                currency=default_currency,
                transaction_date=tx_date,
                is_verified=False,
                import_hash=row_hash,
            )
        )

    imported_ids: list[int] = []
    if to_create:
        new_hashes = [obj.import_hash for obj in to_create]
        with transaction.atomic():
            Transaction.objects.bulk_create(to_create, ignore_conflicts=True)
            imported_ids = list(
                Transaction.objects.filter(
                    user=user,
                    import_hash__in=new_hashes,
                ).values_list("id", flat=True)
            )
        # Any hash dropped due to a concurrent upload counts as a duplicate skipped
        conflicts = len(to_create) - len(imported_ids)
        if conflicts > 0:
            duplicates_skipped += conflicts

    return CSVImportResult(
        rows_imported=len(imported_ids),
        duplicates_skipped=duplicates_skipped,
        rows_queued=len(imported_ids),
        imported_ids=imported_ids,
        errors=errors,
        income_skipped=income_skipped,
    )


def chunk_ids(ids: list[int], batch_size: int = CATEGORIZATION_BATCH_SIZE) -> list[list[int]]:
    """Split a list of transaction IDs into fixed-size batches."""
    return [ids[i : i + batch_size] for i in range(0, len(ids), batch_size)]
