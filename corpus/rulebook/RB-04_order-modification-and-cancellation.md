---
doc_id: RB-04
doc_type: rulebook
title: Order Modification and Cancellation Rules
---

# RB-04: Order Modification and Cancellation Rules

## Clause RB-04.1 — Modification Re-Queues Priority
Modifying the price of a resting order, or increasing its quantity, cancels its existing time priority and re-queues it as a new order at the current timestamp. Reducing quantity alone does not affect time priority.

## Clause RB-04.2 — Cancellation Window
Orders may be cancelled at any point during the normal trading session up to 5 minutes before session close (i.e. by 3:25 PM, per RB-02.2). Cancellation requests inside that final 5-minute window are queued and applied only if the order remains unfilled.

## Clause RB-04.3 — No Cancellation During Price Discovery
Orders entered during the pre-open session cannot be modified or cancelled during the final minute of that session, which is reserved for order matching and price discovery.

## Clause RB-04.4 — Bulk Cancellation on Risk Event
Meridian Exchange or Northbridge Securities' risk system may cancel all of a client's resting orders in a security without prior notice if a circuit breaker (RB-03) or trading halt (RB-06) is triggered for that security.
