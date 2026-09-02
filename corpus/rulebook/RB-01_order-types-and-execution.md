---
doc_id: RB-01
doc_type: rulebook
title: Order Types and Execution Rules
---

# RB-01: Order Types and Execution Rules

Meridian Exchange recognizes the following order types for equity and derivatives trading, each with distinct execution behavior.

## Clause RB-01.1 — Market Orders
A market order executes immediately at the best available price in the order book. No price is specified by the client. Market orders carry execution-price risk in fast-moving or illiquid securities and are not permitted during the pre-open session.

## Clause RB-01.2 — Limit Orders
A limit order executes only at the client-specified price or better. Unfilled limit orders rest in the order book in price-time priority until filled, modified, cancelled, or expired at session close (3:30 PM, per RB-02.2).

## Clause RB-01.3 — Stop-Loss Orders
A stop-loss order remains dormant until the market price reaches the client-specified trigger price, at which point it converts to a market or limit order as configured. Stop-loss orders are used to cap downside risk on open positions.

## Clause RB-01.4 — Immediate-or-Cancel (IOC) Orders
An IOC order must execute immediately, in full or in part, at the time of entry; any unfilled portion is cancelled automatically rather than resting in the order book.

## Clause RB-01.5 — Order Matching Priority
Orders at the same price are matched strictly in the order they were received (price-time priority). A better-priced order always takes precedence over an earlier order at a worse price.
