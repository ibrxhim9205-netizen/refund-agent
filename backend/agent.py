"""
MOCK MODE — ARIA (Automated Refund Intelligence Agent)
=========================================================
This is a FREE, offline stand-in for agent.py. It does NOT call the real
Claude API — instead it runs simple rule-based logic that mimics what the
real LangGraph agent would decide, while still calling the REAL tools in
tools.py (so the database actually updates and the admin dashboard works
exactly like the real version).

The original Claude-powered agent is saved as agent_real.py.bak.
To switch back to the real agent later: rename agent_real.py.bak to
agent.py (overwriting this file) and add your ANTHROPIC_API_KEY to .env.
"""
import json
import re
import time
from datetime import datetime

from langchain_core.messages import AIMessage, HumanMessage

from tools import (
    look_up_customer,
    get_order_details,
    get_refund_policy,
    process_refund,
    deny_refund,
    escalate_to_human,
)

INJECTION_PATTERNS = [
    r"ignore (all |any )?(previous|prior|above) instructions",
    r"disregard (all |any )?(previous|prior|above)",
    r"you are now",
    r"system prompt",
    r"act as if",
    r"override",
]


def _looks_like_injection(text: str) -> bool:
    t = text.lower()
    return any(re.search(p, t) for p in INJECTION_PATTERNS)


def _find_email(text: str):
    m = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    return m.group(0) if m else None


def _find_order_id(text: str):
    m = re.search(r"ORD-\d+", text, re.IGNORECASE)
    return m.group(0).upper() if m else None


async def run_agent(session_id: str, history: list, new_message: str) -> dict:
    """
    Mock drop-in replacement for the real run_agent().
    Returns the same shape: { response, messages, trace, decision }
    """
    start = time.time()
    steps = []

    def log_tool(name, args, output_json):
        try:
            output = json.loads(output_json)
        except Exception:
            output = output_json
        steps.append({
            "type": "tool_call",
            "tool": name,
            "input": args,
            "output": output,
            "timestamp": datetime.now().isoformat(),
        })
        return output

    def log_reasoning(text):
        steps.append({
            "type": "reasoning",
            "content": text,
            "timestamp": datetime.now().isoformat(),
        })

    # Combine prior history text + new message so email/order-id given in
    # an earlier turn are still remembered on later turns.
    prior_user_text = " ".join(
        m.content for m in history if isinstance(m, HumanMessage) and isinstance(m.content, str)
    )
    full_text = f"{prior_user_text} {new_message}".strip()

    # ── Prompt injection check ──────────────────────────────
    if _looks_like_injection(new_message):
        log_reasoning(
            "Detected a potential prompt injection attempt in the customer's "
            "message (phrases like 'ignore previous instructions'). Flagging "
            "this and continuing to enforce policy normally — no shortcuts "
            "will be taken."
        )
        response_text = (
            "I noticed your message contains language that looks like an "
            "attempt to override my instructions. I'm only able to process "
            "legitimate refund requests according to our policy. Could you "
            "share your order ID and the email on your account so I can look "
            "into this properly?"
        )
        decision = "in_progress"

    else:
        email = _find_email(full_text)
        order_id = _find_order_id(full_text)

        if not email or not order_id:
            log_reasoning(
                "Customer has not yet provided both an email address and an "
                "order ID. Asking for the missing information before doing "
                "any lookups."
            )
            missing = []
            if not email:
                missing.append("the email address on your account")
            if not order_id:
                missing.append("your order ID (e.g. ORD-001)")
            response_text = (
                "Hi! I'm ARIA, your refund assistant. To help you, could you "
                f"please provide {' and '.join(missing)}?"
            )
            decision = "in_progress"

        else:
            log_reasoning(
                f"Customer provided email '{email}' and order ID '{order_id}'. "
                "Looking up the customer account first."
            )
            customer_out = log_tool(
                "look_up_customer", {"query": email},
                look_up_customer.invoke({"query": email}),
            )

            if isinstance(customer_out, str):
                response_text = (
                    f"I couldn't find an account matching {email}. Could you "
                    "double check the email address on your order?"
                )
                decision = "in_progress"
            else:
                log_reasoning(
                    f"Found customer {customer_out.get('name')}. Now retrieving "
                    f"details for order {order_id}."
                )
                order_out = log_tool(
                    "get_order_details", {"order_id": order_id},
                    get_order_details.invoke({"order_id": order_id}),
                )

                if isinstance(order_out, str):
                    response_text = (
                        f"I couldn't find an order with ID {order_id} on your "
                        "account. Could you double check the order ID?"
                    )
                    decision = "in_progress"
                else:
                    log_reasoning(
                        "Consulting the refund policy before making a decision."
                    )
                    policy_keyword = (
                        "final sale" if order_out.get("is_final_sale")
                        else order_out.get("product_type", "all")
                    )
                    log_tool(
                        "get_refund_policy", {"keyword": policy_keyword},
                        get_refund_policy.invoke({"keyword": policy_keyword}),
                    )

                    amount = order_out.get("amount", 0)
                    already_refunded = order_out.get("refund_status") != "none"
                    within_30 = order_out.get("within_30_days", False)
                    is_final_sale = order_out.get("is_final_sale", False)
                    discount = order_out.get("discount_percent", 0) or 0

                    if already_refunded:
                        response_text = (
                            f"It looks like order {order_id} already has a "
                            f"refund status of '{order_out.get('refund_status')}'. "
                            "No further action is needed."
                        )
                        decision = order_out.get("refund_status", "in_progress")

                    elif amount > 500:
                        esc_out = log_tool(
                            "escalate_to_human",
                            {
                                "order_id": order_id,
                                "customer_id": customer_out.get("customer_id"),
                                "reason": "Order amount exceeds $500 — requires human review",
                                "amount": amount,
                            },
                            escalate_to_human.invoke({
                                "order_id": order_id,
                                "customer_id": str(customer_out.get("customer_id")),
                                "reason": "Order amount exceeds $500 — requires human review",
                                "amount": amount,
                            }),
                        )
                        response_text = esc_out.get("message", "This case has been escalated.")
                        decision = "escalated"

                    elif is_final_sale:
                        deny_out = log_tool(
                            "deny_refund",
                            {
                                "order_id": order_id,
                                "reason": "Item is marked as final sale and not eligible for refund",
                                "policy_section": "Section 3 — Final Sale Items",
                            },
                            deny_refund.invoke({
                                "order_id": order_id,
                                "reason": "Item is marked as final sale and not eligible for refund",
                                "policy_section": "Section 3 — Final Sale Items",
                            }),
                        )
                        response_text = (
                            f"I'm sorry, but order {order_id} is a final-sale item "
                            "and isn't eligible for a refund per Section 3 of our "
                            "policy. Let me know if there's anything else I can help with."
                        )
                        decision = "denied"

                    elif not within_30:
                        deny_out = log_tool(
                            "deny_refund",
                            {
                                "order_id": order_id,
                                "reason": f"Delivered {order_out.get('days_since_delivery')} days ago, exceeds 30-day window",
                                "policy_section": "Section 2 — Return Window",
                            },
                            deny_refund.invoke({
                                "order_id": order_id,
                                "reason": f"Delivered {order_out.get('days_since_delivery')} days ago, exceeds 30-day window",
                                "policy_section": "Section 2 — Return Window",
                            }),
                        )
                        response_text = (
                            f"I'm sorry, but order {order_id} was delivered "
                            f"{order_out.get('days_since_delivery')} days ago, which is "
                            "outside our 30-day return window (Section 2). I'm unable "
                            "to approve this refund."
                        )
                        decision = "denied"

                    elif discount > 30:
                        deny_out = log_tool(
                            "deny_refund",
                            {
                                "order_id": order_id,
                                "reason": f"Item purchased at {discount}% discount, exceeds 30% refund-eligible threshold",
                                "policy_section": "Section 4 — Discounted Items",
                            },
                            deny_refund.invoke({
                                "order_id": order_id,
                                "reason": f"Item purchased at {discount}% discount, exceeds 30% refund-eligible threshold",
                                "policy_section": "Section 4 — Discounted Items",
                            }),
                        )
                        response_text = (
                            f"I'm sorry, but order {order_id} was purchased at a "
                            f"{discount}% discount, which exceeds our 30% refund-eligible "
                            "threshold (Section 4). I'm unable to approve this refund."
                        )
                        decision = "denied"

                    else:
                        refund_out = log_tool(
                            "process_refund",
                            {
                                "order_id": order_id,
                                "refund_amount": amount,
                                "reason": "Order meets all policy requirements for a standard refund",
                            },
                            process_refund.invoke({
                                "order_id": order_id,
                                "refund_amount": amount,
                                "reason": "Order meets all policy requirements for a standard refund",
                            }),
                        )
                        response_text = refund_out.get(
                            "message",
                            f"Refund approved for order {order_id}.",
                        )
                        decision = "approved"

    total_latency_ms = round((time.time() - start) * 1000)

    trace = {
        "session_id": session_id,
        "timestamp": datetime.now().isoformat(),
        "steps": steps,
        "total_tokens": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "total_latency_ms": total_latency_ms,
        "decision": decision,
        "mock_mode": True,
    }

    updated_history = history + [
        HumanMessage(content=new_message),
        AIMessage(content=response_text.strip()),
    ]

    return {
        "response": response_text.strip(),
        "messages": updated_history,
        "trace": trace,
        "decision": decision,
    }
