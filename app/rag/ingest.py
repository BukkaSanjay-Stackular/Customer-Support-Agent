from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List

import random

import pandas as pd
from langchain_core.documents import Document

from app.core.settings import get_settings
from app.rag.vectorstore import build_index, save_index


INDEX_NAMES = ["faq", "order_tracking", "refund", "technical_issue"]


def _load_text_documents(folder: Path, index_name: str) -> List[Document]:
    docs: List[Document] = []
    for path in sorted(folder.glob("*.txt")):
        text = path.read_text(encoding="utf-8")
        docs.append(
            Document(
                page_content=text,
                metadata={"source": str(path), "index": index_name},
            )
        )
    return docs


def build_all_indexes() -> None:
    settings = get_settings()
    docs_root = Path(settings.docs_dir)

    for index_name in INDEX_NAMES:
        folder = docs_root / index_name
        folder.mkdir(parents=True, exist_ok=True)
        docs = _load_text_documents(folder, index_name)
        if not docs:
            # Create an empty index folder by skipping build; retriever will handle empty.
            continue
        vs = build_index(index_name, docs, settings=settings)
        save_index(index_name, vs, settings=settings)
        print(f"Built FAISS index: {index_name} (docs={len(docs)})")


def generate_mock_excel(path: str) -> None:
    """Create a mock Excel workbook with multiple sheets."""

    settings = get_settings()

    now = datetime.now(timezone.utc)

    def iso(dt: datetime) -> str:
        return dt.astimezone(timezone.utc).isoformat()

    # Generate a larger, more realistic mock dataset.
    orders_rows = []
    statuses = ["processing", "shipped", "delivered", "cancelled", "delayed"]
    carriers = ["MockCarrier", "FastShip", "PostalCo"]

    rng = random.Random(7)
    orders_n = max(30, int(settings.mock_orders_count))
    refunds_n = max(15, int(settings.mock_refunds_count))
    users_n = max(40, int(settings.mock_users_count))

    def days_ago(d: int) -> datetime:
        return now.replace(microsecond=0) - timedelta(days=int(d))

    def days_from_now(d: int) -> datetime:
        return now.replace(microsecond=0) + timedelta(days=int(d))

    for i in range(1, orders_n + 1):
        order_id = f"ORD-{10000 + i}"
        user_id = f"USR-{i:04d}"
        status = statuses[i % len(statuses)]
        carrier = carriers[i % len(carriers)]
        tracking = f"TRK-{carrier[:3].upper()}-{10000 + i}" if status in {"shipped", "delivered", "delayed"} else ""

        created_at = days_ago(rng.randint(1, 35))
        last_update = days_ago(rng.randint(0, 5))
        if status == "delivered":
            eta = days_ago(rng.randint(0, 3))
        elif status == "cancelled":
            eta = created_at
        else:
            eta = days_from_now(rng.randint(1, 7))

        orders_rows.append(
            {
                "order_id": order_id,
                "user_id": user_id,
                "status": status,
                "carrier": carrier,
                "tracking_number": tracking,
                "last_update_iso": iso(last_update),
                "eta_iso": iso(eta) if tracking else "",
                "created_at_iso": iso(created_at),
                "items_count": int(rng.randint(1, 6)),
            }
        )

    # Keep your original known IDs for demos.
    orders_rows[0]["order_id"] = "ORD-10001"
    orders_rows[0]["user_id"] = "USR-0001"
    orders_rows[0]["status"] = "shipped"
    orders_rows[0]["carrier"] = "MockCarrier"
    orders_rows[0]["tracking_number"] = "TRK-555-10001"
    orders_rows[0]["last_update_iso"] = iso(now)
    orders_rows[0]["eta_iso"] = iso(now)

    orders = pd.DataFrame(orders_rows)

    refunds_rows = []
    refund_statuses = ["not_requested", "requested", "approved", "rejected", "paid"]
    reasons = ["wrong_item", "damaged", "late_delivery", "changed_mind", "duplicate_order"]
    for i in range(1, refunds_n + 1):
        order_id = f"ORD-{10000 + i}"
        st = refund_statuses[i % len(refund_statuses)]
        amount = float((i % 5) * 9.99)
        requested_at = iso(days_ago(rng.randint(0, 20))) if st in {"requested", "approved", "rejected", "paid"} else ""
        refunds_rows.append(
            {
                "order_id": order_id,
                "refund_status": st,
                "refund_amount": amount,
                "currency": "USD",
                "refund_method": "original_payment" if i % 2 == 0 else "store_credit",
                "requested_at_iso": requested_at,
                "updated_at_iso": iso(days_ago(rng.randint(0, 7))),
                "reason": reasons[i % len(reasons)],
            }
        )

    refunds = pd.DataFrame(refunds_rows)

    users_rows = []
    for i in range(1, users_n + 1):
        user_id = f"USR-{i:04d}"
        users_rows.append(
            {
                "user_id": user_id,
                "email": f"user{i}@example.com",
                "full_name": f"User {i}",
                "can_reset_password": False if i % 7 == 0 else True,
                "last_password_reset_iso": iso(days_ago(rng.randint(1, 90))) if i % 9 == 0 else "",
            }
        )

    # Preserve original demo users
    users_rows[0]["user_id"] = "USR-0001"
    users_rows[0]["email"] = "user1@example.com"
    users_rows[0]["full_name"] = "User One"
    users_rows[0]["can_reset_password"] = True
    users_rows[0]["last_password_reset_iso"] = ""

    users_rows[1]["user_id"] = "USR-0002"
    users_rows[1]["email"] = "user2@example.com"
    users_rows[1]["full_name"] = "User Two"
    users_rows[1]["can_reset_password"] = False
    users_rows[1]["last_password_reset_iso"] = iso(now)

    users = pd.DataFrame(users_rows)

    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        with pd.ExcelWriter(out, engine="openpyxl") as writer:
            orders.to_excel(writer, sheet_name="orders", index=False)
            refunds.to_excel(writer, sheet_name="refunds", index=False)
            users.to_excel(writer, sheet_name="users", index=False)
        print(f"Wrote mock workbook: {out}")
        return
    except PermissionError:
        # Common on Windows when the file is open in Excel.
        fallback = out.with_name(out.stem + ".generated" + out.suffix)
        with pd.ExcelWriter(fallback, engine="openpyxl") as writer:
            orders.to_excel(writer, sheet_name="orders", index=False)
            refunds.to_excel(writer, sheet_name="refunds", index=False)
            users.to_excel(writer, sheet_name="users", index=False)
        print(
            "Target workbook is locked (likely open in Excel). "
            f"Wrote fallback workbook instead: {fallback}"
        )


def main() -> None:
    settings = get_settings()

    generate_mock_excel(settings.excel_workbook_path)
    build_all_indexes()

    # Ensure directories exist
    Path(settings.faiss_dir).mkdir(parents=True, exist_ok=True)


if __name__ == "__main__":
    main()
