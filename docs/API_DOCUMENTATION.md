# AgriTrace REST API Documentation

## Base URL
`http://localhost:8000`

---

## 1. Authentication
### `POST /api/auth/login`
- **Request**: `{ "email": "admin@agritrace.local", "password": "Admin@123" }`
- **Response**: JWT-compatible bearer token, role, and profile metadata.

### `GET /api/auth/me`
- **Headers**: `Authorization: Bearer <token>`
- **Response**: Current user profile.

---

## 2. Crops & Farms
### `GET /api/crops`
- Filterable by `farmer_id`, `crop_name`, `status_filter`.

### `POST /api/crops`
- Automatically generates sequential `CROP-YYYY-####`.
- Dispatches requests to nearby shops using Haversine distance.

### `POST /api/crops/upload-photo`
- Validates file format (JPG, PNG, WebP) and maximum 5MB size.

---

## 3. Shops & Allocations
### `GET /api/shops`
- Returns all 6 shops with location, address, and live available crops count.

### `GET /api/shops/nearby?latitude=...&longitude=...`
- Returns shops ranked by distance in kilometers.

### `POST /api/shop-requests/{id}/accept`
- Accepts a specified quantity.
- Strictly validates: `accepted_quantity <= remaining_quantity` and `total_accepted <= original_quantity`.
- Spawns transport request and generates individual QR code.

---

## 4. Transport & Concurrency
### `GET /api/transport?available_only=true`
- Lists open transport dispatches.

### `POST /api/transport/{id}/accept`
- Atomic First-Rider-Wins assignment.
- Returns HTTP 409 Conflict if claimed by another courier.

### `POST /api/transport/{id}/status`
- Transitions: `PICKED_UP` → `IN_TRANSIT` → `NEAR_SHOP` → `DELIVERED`.
- Upon `DELIVERED`, automatically restocks Shop Inventory.

---

## 5. Public Customer Endpoints (Zero Login Required)
### `GET /api/public/shops`
- Lists all retail shops.

### `GET /api/public/shops/{shop_id}/crops`
- Lists all delivered crops for the chosen shop (e.g. Tomato, Onion, Potato with real photos).

### `GET /api/trace/{product_id}`
- Public, read-only product trace by unique crop/product ID.
- Returns the product, farmer and farm origin, every shop allocation, transport requests and updates, chronological timeline, available pricing fields, and verification status.
- Does not expose login credentials or private contact details. Transaction and prediction prices are reported as unavailable until stored in the database.

### `GET /api/public/trace/{crop_id}/{shop_id}` (legacy)
- Returns the existing allocation-specific trace response for older clients.

---

## 6. QR Code Generation
### `GET /api/qr/{crop_id}/{shop_id}`: QR code metadata. The encoded link opens the complete `/trace/{crop_id}` product journey.
### `GET /api/qr/{crop_id}/{shop_id}/image`: Serves real PNG image.
### `GET /api/qr/{crop_id}/{shop_id}/download`: Downloads PNG attachment.

### `GET /trace/{product_id}`
- Opens the public traceability page for the complete product journey.
