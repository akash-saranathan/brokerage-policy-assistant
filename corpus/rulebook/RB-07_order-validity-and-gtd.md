---
doc_id: RB-07
doc_type: rulebook
title: Good-Till-Date and Order Validity Rules
---

# RB-07: Good-Till-Date and Order Validity Rules

## Clause RB-07.1 — Day Order Default
Unless otherwise specified, all orders are treated as Day orders and expire automatically, unfilled, at the close of the trading session in which they were placed (3:30 PM, per RB-02.2).

## Clause RB-07.2 — Good-Till-Date (GTD) Maximum Validity
A client may mark an order Good-Till-Date with an expiry of up to 30 calendar days from entry. The order remains active across trading sessions until filled, cancelled, or the GTD expiry is reached.

## Clause RB-07.3 — No Good-Till-Cancelled Orders
Meridian Exchange does not support open-ended Good-Till-Cancelled orders. Any order requiring validity beyond 30 calendar days must be re-entered as a new GTD order after expiry.

## Clause RB-07.4 — GTD Orders and Corporate Actions
A resting GTD order is automatically cancelled, rather than price-adjusted, if the underlying security undergoes a corporate action under SET-07 before the order fills; the client must re-enter the order at an adjusted price if still desired.
