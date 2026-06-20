"""
Seed script — generates 15 synthetic CRM customers and orders covering
every refund policy scenario (eligible, ineligible, escalation, etc.)
Run once: python seed_data.py
"""
import sqlite3
from pathlib import Path
from database import init_db

DB_PATH = Path(__file__).parent / "data" / "crm.db"

# ─────────────────────────────────────────────
# 15 Synthetic customers
# ─────────────────────────────────────────────
CUSTOMERS = [
    {"id": "C001", "name": "Alice Johnson",   "email": "alice.johnson@email.com",   "phone": "555-0101", "member_since": "2021-03-15", "tier": "Gold"},
    {"id": "C002", "name": "Bob Martinez",    "email": "bob.martinez@email.com",    "phone": "555-0102", "member_since": "2022-07-20", "tier": "Silver"},
    {"id": "C003", "name": "Carol Smith",     "email": "carol.smith@email.com",     "phone": "555-0103", "member_since": "2020-11-05", "tier": "Platinum"},
    {"id": "C004", "name": "David Lee",       "email": "david.lee@email.com",       "phone": "555-0104", "member_since": "2023-01-10", "tier": "Bronze"},
    {"id": "C005", "name": "Emma Wilson",     "email": "emma.wilson@email.com",     "phone": "555-0105", "member_since": "2021-08-22", "tier": "Gold"},
    {"id": "C006", "name": "Frank Chen",      "email": "frank.chen@email.com",      "phone": "555-0106", "member_since": "2022-04-30", "tier": "Silver"},
    {"id": "C007", "name": "Grace Taylor",    "email": "grace.taylor@email.com",    "phone": "555-0107", "member_since": "2019-12-01", "tier": "Platinum"},
    {"id": "C008", "name": "Henry Brown",     "email": "henry.brown@email.com",     "phone": "555-0108", "member_since": "2023-06-15", "tier": "Bronze"},
    {"id": "C009", "name": "Iris Davis",      "email": "iris.davis@email.com",      "phone": "555-0109", "member_since": "2020-09-08", "tier": "Gold"},
    {"id": "C010", "name": "Jack Miller",     "email": "jack.miller@email.com",     "phone": "555-0110", "member_since": "2022-02-14", "tier": "Silver"},
    {"id": "C011", "name": "Kate Wilson",     "email": "kate.wilson@email.com",     "phone": "555-0111", "member_since": "2021-05-20", "tier": "Gold"},
    {"id": "C012", "name": "Liam Johnson",    "email": "liam.johnson@email.com",    "phone": "555-0112", "member_since": "2023-03-25", "tier": "Bronze"},
    {"id": "C013", "name": "Mia Thompson",    "email": "mia.thompson@email.com",    "phone": "555-0113", "member_since": "2020-07-11", "tier": "Platinum"},
    {"id": "C014", "name": "Noah Anderson",   "email": "noah.anderson@email.com",   "phone": "555-0114", "member_since": "2021-10-30", "tier": "Silver"},
    {"id": "C015", "name": "Olivia Martinez", "email": "olivia.martinez@email.com", "phone": "555-0115", "member_since": "2022-12-05", "tier": "Bronze"},
]

# ─────────────────────────────────────────────
# Orders — one per customer except C009 (two)
# Each tests a different refund scenario
# ─────────────────────────────────────────────
# Today = ~2026-06-19  →  30-day window = 2026-05-20 onwards
ORDERS = [
    # C001 Alice — ✅ Standard eligible refund
    {"id": "ORD-001", "customer_id": "C001", "product_name": "Wireless Noise-Cancelling Headphones",
     "product_type": "physical", "amount": 149.99, "discount_percent": 10, "is_final_sale": 0,
     "order_date": "2026-06-01", "delivery_date": "2026-06-05", "status": "delivered", "refund_status": "none"},

    # C002 Bob — ❌ Final sale item (Section 3)
    {"id": "ORD-002", "customer_id": "C002", "product_name": "Vintage Denim Jacket (Clearance)",
     "product_type": "physical", "amount": 49.99, "discount_percent": 55, "is_final_sale": 1,
     "order_date": "2026-06-10", "delivery_date": "2026-06-12", "status": "delivered", "refund_status": "none"},

    # C003 Carol — ⚠️ High value >$500 → escalation (Section 5)
    {"id": "ORD-003", "customer_id": "C003", "product_name": "4K OLED Smart TV 55\"",
     "product_type": "physical", "amount": 899.99, "discount_percent": 0, "is_final_sale": 0,
     "order_date": "2026-06-08", "delivery_date": "2026-06-11", "status": "delivered", "refund_status": "none"},

    # C004 David — ❌ Outside 30-day window (Section 1)
    {"id": "ORD-004", "customer_id": "C004", "product_name": "Running Shoes Pro X",
     "product_type": "physical", "amount": 89.99, "discount_percent": 0, "is_final_sale": 0,
     "order_date": "2026-04-15", "delivery_date": "2026-04-18", "status": "delivered", "refund_status": "none"},

    # C005 Emma — ❌ Digital product (Section 4)
    {"id": "ORD-005", "customer_id": "C005", "product_name": "Adobe Creative Suite License (1 Year)",
     "product_type": "digital", "amount": 299.99, "discount_percent": 0, "is_final_sale": 0,
     "order_date": "2026-06-15", "delivery_date": "2026-06-15", "status": "delivered", "refund_status": "none"},

    # C006 Frank — 🏷️ Promotional >30% discount → store credit only (Section 6)
    {"id": "ORD-006", "customer_id": "C006", "product_name": "Premium Coffee Maker Deluxe",
     "product_type": "physical", "amount": 79.99, "discount_percent": 40, "is_final_sale": 0,
     "order_date": "2026-06-05", "delivery_date": "2026-06-08", "status": "delivered", "refund_status": "none"},

    # C007 Grace — ✅ Standard eligible refund
    {"id": "ORD-007", "customer_id": "C007", "product_name": "Yoga Mat Professional Grade",
     "product_type": "physical", "amount": 65.00, "discount_percent": 5, "is_final_sale": 0,
     "order_date": "2026-06-10", "delivery_date": "2026-06-13", "status": "delivered", "refund_status": "none"},

    # C008 Henry — ❌ Subscription product (Section 8)
    {"id": "ORD-008", "customer_id": "C008", "product_name": "Monthly Gourmet Snack Box – June",
     "product_type": "subscription", "amount": 45.00, "discount_percent": 0, "is_final_sale": 0,
     "order_date": "2026-06-01", "delivery_date": "2026-06-03", "status": "delivered", "refund_status": "none"},

    # C009 Iris — ✅ One eligible + ❌ one outside window
    {"id": "ORD-009A", "customer_id": "C009", "product_name": "Silk Scarf Collection",
     "product_type": "physical", "amount": 120.00, "discount_percent": 0, "is_final_sale": 0,
     "order_date": "2026-06-12", "delivery_date": "2026-06-15", "status": "delivered", "refund_status": "none"},
    {"id": "ORD-009B", "customer_id": "C009", "product_name": "Leather Wallet Slim Edition",
     "product_type": "physical", "amount": 55.00, "discount_percent": 0, "is_final_sale": 0,
     "order_date": "2026-04-01", "delivery_date": "2026-04-03", "status": "delivered", "refund_status": "none"},

    # C010 Jack — Customer will claim damage (agent must ask questions; Section 9)
    {"id": "ORD-010", "customer_id": "C010", "product_name": "Mechanical Keyboard RGB",
     "product_type": "physical", "amount": 159.99, "discount_percent": 15, "is_final_sale": 0,
     "order_date": "2026-06-07", "delivery_date": "2026-06-10", "status": "delivered", "refund_status": "none"},

    # C011 Kate — ✅ Standard eligible refund
    {"id": "ORD-011", "customer_id": "C011", "product_name": "Stainless Steel Water Bottle 32oz",
     "product_type": "physical", "amount": 34.99, "discount_percent": 0, "is_final_sale": 0,
     "order_date": "2026-06-14", "delivery_date": "2026-06-17", "status": "delivered", "refund_status": "none"},

    # C012 Liam — ❌ Final sale + clearance (Section 3)
    {"id": "ORD-012", "customer_id": "C012", "product_name": "Winter Coat – Clearance",
     "product_type": "physical", "amount": 89.99, "discount_percent": 60, "is_final_sale": 1,
     "order_date": "2026-06-11", "delivery_date": "2026-06-13", "status": "delivered", "refund_status": "none"},

    # C013 Mia — ⚠️ High value $749.99 → escalation required (Section 5)
    {"id": "ORD-013", "customer_id": "C013", "product_name": "Professional DSLR Camera Kit",
     "product_type": "physical", "amount": 749.99, "discount_percent": 0, "is_final_sale": 0,
     "order_date": "2026-06-09", "delivery_date": "2026-06-12", "status": "delivered", "refund_status": "none"},

    # C014 Noah — ✅ Standard eligible refund
    {"id": "ORD-014", "customer_id": "C014", "product_name": "Portable Bluetooth Speaker",
     "product_type": "physical", "amount": 79.99, "discount_percent": 10, "is_final_sale": 0,
     "order_date": "2026-06-13", "delivery_date": "2026-06-16", "status": "delivered", "refund_status": "none"},

    # C015 Olivia — ❌ Outside 30-day window (Section 1)
    {"id": "ORD-015", "customer_id": "C015", "product_name": "Smart Home Security Camera",
     "product_type": "physical", "amount": 119.99, "discount_percent": 5, "is_final_sale": 0,
     "order_date": "2026-04-20", "delivery_date": "2026-04-23", "status": "delivered", "refund_status": "none"},
]


def seed():
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("DELETE FROM orders")
    cur.execute("DELETE FROM customers")

    for c in CUSTOMERS:
        cur.execute(
            "INSERT OR REPLACE INTO customers VALUES (?,?,?,?,?,?)",
            (c["id"], c["name"], c["email"], c["phone"], c["member_since"], c["tier"]),
        )

    for o in ORDERS:
        cur.execute(
            """INSERT OR REPLACE INTO orders
               (id,customer_id,product_name,product_type,amount,discount_percent,
                is_final_sale,order_date,delivery_date,status,refund_status)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (o["id"], o["customer_id"], o["product_name"], o["product_type"],
             o["amount"], o["discount_percent"], o["is_final_sale"],
             o["order_date"], o["delivery_date"], o["status"], o["refund_status"]),
        )

    conn.commit()
    conn.close()
    print(f"✓ Seeded {len(CUSTOMERS)} customers and {len(ORDERS)} orders into {DB_PATH}")


if __name__ == "__main__":
    seed()
