# AgriTrace System Architecture & Database Design

## 1. High-Level Architecture Overview
AgriTrace connects four authenticated enterprise roles (Admin, Farmer, Shop Manager, Rider) and public, zero-login consumers via a unified cryptographic ledger backend.

```
FARMER
  ↓ [Registers Crop, uploads photo, auto-generates CROP-YYYY-####]
CROP REGISTRATION
  ↓ [Haversine distance calculation to eligible shops]
NEARBY SHOP BROADCAST
  ↓ [Targeted shop requests]
SHOP ACCEPTANCE
  ↓ [Partial quantity validation: sum(allocations) <= original_quantity]
TRANSPORT REQUEST
  ↓ [Broadcast to regional fleet]
RIDER ASSIGNMENT
  ↓ [First-Rider-Wins atomic concurrency locking]
PICKUP → IN_TRANSIT → NEAR_SHOP → SHOP DELIVERY
  ↓ [Delivery status update]
AUTOMATIC SHOP INVENTORY RESTOCK
  ↓
CUSTOMER PUBLIC TRACE (ZERO LOGIN)
  ↓
SELECT SHOP → SEE DELIVERED PRODUCE → SELECT CROP → SCAN/PRINT QR → FULL VERIFIED AUDIT
```

## 2. Database Schema (SQLite + SQLAlchemy ORM)
All models reside in `backend/models.py`:
- `users`: Authenticated user accounts with bcrypt hashed passwords and role enforcement.
- `farmers`: Certified farmer profiles linked to users.
- `farms`: Agricultural plots with acreage, GPS coordinates, and village/district boundaries.
- `shops`: 6 seeded retail outlets (SHOP-001 through SHOP-006).
- `riders`: Authorized couriers with vehicle license numbers.
- `crops`: Sequential identifiers `CROP-YYYY-####`, varieties, original/remaining volume balances.
- `crop_allocations`: Multi-shop partial acceptance records ensuring `sum(accepted) <= original`.
- `transport_requests`: Cold-chain transport records protected by atomic concurrency.
- `transport_updates`: Milestone checkpoints (ASSIGNED, PICKED_UP, IN_TRANSIT, NEAR_SHOP, DELIVERED).
- `inventory`: Live retail inventory automatically populated upon transport completion.
- `qr_records`: Unique QR code records per Crop + Shop allocation.
- `trace_events`: Immutable audit trail of every status transition.
- `notifications`: Role-targeted alert notifications.
