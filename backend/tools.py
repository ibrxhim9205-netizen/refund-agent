"""
Agent tools — each wraps a database query or policy lookup.
Tools are registered with the LLM via bind_tools().
"""
import json
import sqlite3
from datetime import datetime, date
from pathlib import Path

from langchain_core.tools import tool

DB_PATH = Path(__file__).parent / "data" / "crm.db"
POLICY_PATH = Path(__file__).parent / "data" / "refund_policy.txt"


# ──────────────────────────────────────────────────────────
# Helper
# ──────────────────────────────────────────────────────────
def _conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


# ──────────────────────────────────────────────────────────
# Tool 1 — Customer lookup
# ──────────────────────────────────────────────────────────
@tool
def look_up_customer(query: str) -> str:
    """
    Look up a customer account by email address or full name.
    Returns the customer profile including their ID, name, email, phone,
    membership tier, and a summary of all associated orders.
    Use this as the first step in any refund request.
    """
    conn = _conn()
    cur = conn.cursor()

    cur.execute(
        "SELECT * FROM customers WHERE LOWER(email)=LOWER(?) OR LOWER(name) LIKE LOWER(?)",
        (query.strip(), f"%{query.strip()}%"),
    )
    customer = cur.fetchone()

    if not customer:
        conn.close()
        return (
            f"No customer found matching '{query}'. "
            "Please double-check the email address or full name and try again."
        )

    cur.execute(
        "SELECT id, product_name, amount, status, refund_status FROM orders WHERE customer_id=?",
        (customer["id"],),
    )
    orders = [dict(r) for r in cur.fetchall()]
    conn.close()

    return json.dumps({
        "customer_id":   customer["id"],
        "name":          customer["name"],
        "email":         customer["email"],
        "phone":         customer["phone"],
        "member_since":  customer["member_since"],
        "tier":          customer["tier"],
        "total_orders":  len(orders),
        "orders":        orders,
    }, indent=2)


# ──────────────────────────────────────────────────────────
# Tool 2 — Order details
# ──────────────────────────────────────────────────────────
@tool
def get_order_details(order_id: str) -> str:
    """
    Retrieve full details of a specific order by its Order ID (e.g. ORD-001).
    Returns product name, type (physical/digital/subscription), purchase amount,
    discount percentage, whether it is a final-sale item, order and delivery dates,
    days since delivery, and current refund status.
    Always call this before making any refund decision.
    """
    conn = _conn()
    cur = conn.cursor()

    cur.execute(
        """SELECT o.*, c.name AS customer_name, c.email AS customer_email
           FROM orders o JOIN customers c ON o.customer_id = c.id
           WHERE o.id = ?""",
        (order_id.strip().upper(),),
    )
    order = cur.fetchone()
    conn.close()

    if not order:
        return (
            f"No order found with ID '{order_id}'. "
            "Please verify the order ID with the customer."
        )

    delivery = datetime.strptime(order["delivery_date"], "%Y-%m-%d").date()
    days_since = (date.today() - delivery).days

    return json.dumps({
        "order_id":          order["id"],
        "customer_id":       order["customer_id"],
        "customer_name":     order["customer_name"],
        "product_name":      order["product_name"],
        "product_type":      order["product_type"],
        "amount":            order["amount"],
        "discount_percent":  order["discount_percent"],
        "is_final_sale":     bool(order["is_final_sale"]),
        "order_date":        order["order_date"],
        "delivery_date":     order["delivery_date"],
        "days_since_delivery": days_since,
        "within_30_days":    days_since <= 30,
        "status":            order["status"],
        "refund_status":     order["refund_status"],
    }, indent=2)


# ──────────────────────────────────────────────────────────
# Tool 3 — Policy lookup
# ──────────────────────────────────────────────────────────
@tool
def get_refund_policy(keyword: str = "all") -> str:
    """
    Retrieve the company's official refund policy document.
    Pass keyword='all' to get the full policy.
    Pass a keyword such as 'digital', 'final sale', 'shipping', 'subscription',
    'escalation', or 'discount' to get the most relevant section.
    Always consult this BEFORE approving, denying, or escalating a refund.
    """
    policy = POLICY_PATH.read_text()

    if keyword.lower() == "all":
        return policy

    lines = policy.splitlines()
    relevant, capturing = [], False
    kw = keyword.lower()

    for i, line in enumerate(lines):
        if kw in line.lower():
            capturing = True
            # Grab surrounding context (section header + body)
            start = max(0, i - 1)
            for j in range(start, min(len(lines), i + 15)):
                relevant.append(lines[j])
            relevant.append("")

    return "\n".join(relevant) if relevant else policy


# ──────────────────────────────────────────────────────────
# Tool 4 — Approve refund
# ──────────────────────────────────────────────────────────
@tool
def process_refund(order_id: str, refund_amount: float, reason: str) -> str:
    """
    Process an approved refund for an order that has passed all policy checks.
    ONLY call this when the order is verified as eligible:
      - Within 30 days of delivery
      - Not a final-sale, digital, or subscription item
      - Discount ≤ 30%
      - Total amount ≤ $500 (otherwise use escalate_to_human)
    Updates the order record and returns a refund confirmation reference.
    """
    conn = _conn()
    cur = conn.cursor()

    cur.execute("SELECT amount, refund_status FROM orders WHERE id=?", (order_id,))
    row = cur.fetchone()

    if not row:
        conn.close()
        return f"Error: Order '{order_id}' not found in the database."

    if row["refund_status"] != "none":
        conn.close()
        return (
            f"Error: Order '{order_id}' already has refund status "
            f"'{row['refund_status']}'. Cannot process again."
        )

    cur.execute(
        """UPDATE orders
           SET refund_status='approved', refund_reason=?, refund_amount=?, refund_date=?
           WHERE id=?""",
        (reason, refund_amount, date.today().isoformat(), order_id),
    )
    conn.commit()
    conn.close()

    ref = f"REF-{order_id}-{date.today().strftime('%Y%m%d')}"
    return json.dumps({
        "status":        "approved",
        "order_id":      order_id,
        "refund_amount": refund_amount,
        "reference":     ref,
        "eta":           "5–7 business days",
        "message":       (
            f"Refund of ${refund_amount:.2f} approved. "
            f"Credit will be returned to the original payment method within 5–7 business days. "
            f"Reference: {ref}"
        ),
    }, indent=2)


# ──────────────────────────────────────────────────────────
# Tool 5 — Deny refund
# ──────────────────────────────────────────────────────────
@tool
def deny_refund(order_id: str, reason: str, policy_section: str) -> str:
    """
    Record a refund denial for an order that does not meet policy requirements.
    Always cite the specific policy section (e.g. 'Section 3 — Final Sale Items').
    Updates the order record with the denial reason and timestamp.
    """
    conn = _conn()
    cur = conn.cursor()

    cur.execute(
        """UPDATE orders
           SET refund_status='denied', refund_reason=?, refund_date=?
           WHERE id=?""",
        (f"{policy_section}: {reason}", date.today().isoformat(), order_id),
    )
    conn.commit()
    conn.close()

    return json.dumps({
        "status":         "denied",
        "order_id":       order_id,
        "policy_section": policy_section,
        "reason":         reason,
    }, indent=2)


# ──────────────────────────────────────────────────────────
# Tool 6 — Escalate to human
# ──────────────────────────────────────────────────────────
@tool
def escalate_to_human(
    order_id: str, customer_id: str, reason: str, amount: float
) -> str:
    """
    Escalate a refund request to the Human Review Team.
    REQUIRED for:
      - Orders with amount > $500 (Section 5)
      - Suspected fraud or manipulation attempts (Section 11)
      - Manufacturer-defective or transit-damaged items (Section 9)
    Creates an escalation ticket. Do NOT approve or deny before escalating.
    """
    conn = _conn()
    cur = conn.cursor()

    ticket = f"ESC-{order_id}-{date.today().strftime('%Y%m%d')}"

    cur.execute(
        """UPDATE orders
           SET refund_status='escalated', refund_reason=?, refund_date=?
           WHERE id=?""",
        (f"Escalated — {reason}", date.today().isoformat(), order_id),
    )
    conn.commit()
    conn.close()

    return json.dumps({
        "status":               "escalated",
        "ticket_id":            ticket,
        "order_id":             order_id,
        "customer_id":          customer_id,
        "amount":               amount,
        "reason":               reason,
        "estimated_response":   "2 business days",
        "message": (
            f"Escalation ticket {ticket} created. "
            "Our Human Review Team will contact you within 2 business days."
        ),
    }, indent=2)


# Exported list consumed by agent.py
ALL_TOOLS = [
    look_up_customer,
    get_order_details,
    get_refund_policy,
    process_refund,
    deny_refund,
    escalate_to_human,
]
