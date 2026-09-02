---
doc_id: RB-02
doc_type: rulebook
title: Trading Session Timings and Market Phases
---

# RB-02: Trading Session Timings and Market Phases

Meridian Exchange divides the trading day into distinct phases, each with different order-handling rules.

## Clause RB-02.1 — Pre-Open Session
The pre-open session runs from 9:00 AM to 9:15 AM, immediately before normal trading begins. Orders are collected but not matched; the exchange computes a single equilibrium opening price from the collected order book at the end of this window.

## Clause RB-02.2 — Normal Trading Session
The normal trading session runs continuously from 9:15 AM (market open) to 3:30 PM (market close). Orders are matched in real time on a price-time priority basis throughout this window.

## Clause RB-02.3 — Closing Session and Closing Price
The closing price is computed as the volume-weighted average price of trades between 3:15 PM and 3:30 PM (the final 15 minutes of the normal session). A separate closing session from 3:30 PM to 3:40 PM follows, during which orders may be placed only at the computed closing price.

## Clause RB-02.4 — After-Market Orders (AMO)
After-market orders may be placed from 3:40 PM onward, once the closing session ends. AMOs are queued and released into the 9:00 AM pre-open session of the next trading day; they are not executed on the day they are placed.
