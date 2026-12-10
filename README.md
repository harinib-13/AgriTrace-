# AgriTrace — Agricultural Supply-Chain Traceability Platform
> **“Farm → Shop → Customer”**

AgriTrace is a full-stack, enterprise-grade agricultural supply-chain traceability platform. It records and verifies the complete custody journey of agricultural produce: from farm registration and harvest, through multi-shop partial quantity allocations, high-concurrency cold-chain transit (First-Rider-Wins), automated retail inventory restocking, down to individual batch QR code scanning for public consumers with **zero login required**.

---

## 🌟 Key Highlights & Engineering Features

- **No Hard-coded Data / Real SQLite Database**: All statistics, shops, crops (Tomato, Onion, Potato, Carrot, etc.), and inventory are dynamically served from a persistent SQLite database with strict foreign keys.
- **Strict Partial Quantity Acceptance**: A farmer can register 30 KG of Tomato; Shop A can accept 15 KG, Shop B 10 KG, and Shop C 5 KG. The backend strictly prevents accepted volume from exceeding original harvest volume.
- **First-Rider-Wins Concurrency**: Atomic conditional SQL locking prevents race conditions and ensures that only the first courier who accepts an open transport dispatch claims the assignment (returns HTTP 409 Conflict to competing drivers).
- **Automated Shop Inventory Restock**: Marking an in-transit delivery as `DELIVERED` automatically updates the retail shop's inventory in the database.
- **Product-Wide QR Traceability (Python `qrcode`)**: Each Crop + Shop allocation retains its own QR record, while every QR opens the complete, chronological journey for that product at `/trace/{crop_id}`, including all shop allocations and transport updates.
- **Zero-Login Consumer Experience**: Consumers can open the public storefront, view all 6 shops, view available crops in each shop with distinct photos, download/print authenticity stickers, and inspect the verified audit timeline without ever creating an account.
- **Data Science & ML Modules**: Active Python modules for price momentum analysis, demand categorization (High, Medium, Low), shop distance recommendation, supply-chain KPIs, and anomaly detection.

---

## 🛠️ Technology Stack

| Layer | Technologies |
|---|---|
| **Backend** | Python 3.12+, FastAPI, SQLAlchemy 2.0, SQLite (PRAGMA foreign keys enabled), Pydantic v2, Bcrypt password hashing, Uvicorn |
| **Frontend** | HTML5, Modern CSS3 (Vanilla CSS with design tokens, glassmorphism, responsive grid), Vanilla JavaScript (Modular ES6 API client) |
| **QR Engine** | Python `qrcode` library, Pillow (PIL) |
| **Data Science** | pandas, numpy, scikit-learn |
| **Testing** | pytest, FastAPI TestClient, httpx |

---

## 📂 Project Directory Structure

```
AgriTrace/
│
├── backend/
│   ├── __init__.py
│   ├── main.py                  # FastAPI app, static mounts, and router registry
│   ├── database.py              # SQLite engine, connection pragmas, SessionLocal
│   ├── models.py                # SQLAlchemy models & relationships
│   ├── schemas.py               # Pydantic v2 request/response schemas
│   ├── security.py              # Bcrypt hashing, HMAC token authentication
│   ├── seed.py                  # Database initializer and sample data seeder
│   ├── services/
│   │   ├── qr_service.py        # Python qrcode generation & styling
│   │   ├── distance_service.py  # Haversine distance calculations
│   │   └── trace_service.py     # Audit events and notification dispatchers
│   ├── routers/
│   │   ├── auth.py              # Role login & session management
│   │   ├── farmers.py           # Farmer management
│   │   ├── farms.py             # Farm holdings & plots
│   │   ├── crops.py             # Crop registration (auto CROP-YYYY-####) & photo upload
│   │   ├── shops.py             # All 6 shops & distance rankings
│   │   ├── shop_requests.py     # Partial acceptance & balance validation
│   │   ├── transport.py         # Logistics & First-Rider-Wins atomic locking
│   │   ├── inventory.py         # Live retail store inventory
│   │   ├── qr.py                # QR code image rendering & downloads
│   │   ├── public.py            # Zero-login customer trace endpoints
│   │   ├── notifications.py     # In-app notifications
│   │   └── admin.py             # 10 KPI stat cards & data science endpoints
│   └── utils/
│
├── frontend/
│   ├── index.html               # Modern landing page
│   ├── login.html               # Multi-role login with dev quick-selectors
│   ├── admin.html               # Admin command center (10 KPI cards + data science)
│   ├── farmer.html              # Farmer dashboard (registration, crops, requests)
│   ├── shop.html                # Shop manager dashboard (partial acceptance, inventory)
│   ├── rider.html               # Fleet courier console (First-Rider-Wins dispatch)
│   ├── public-trace.html        # Public Customer: browse all 6 shops
│   ├── shop-crops.html          # Public Customer: browse shop shelf (Tomato, Onion, Potato)
│   ├── crop.html                # Public Customer: crop details & individual QR
│   ├── qr.html                  # Printable packaging sticker certificate
│   ├── trace.html               # Complete verified Farm-to-Shop audit & timeline
│   └── static/
│       ├── css/
│       │   ├── main.css         # Design tokens, typography, buttons, modals, toasts
│       │   ├── dashboard.css    # Sidebar, KPI stat cards, and table layout
│       │   └── trace.css        # Verified audit cards, timeline, and printable stickers
│       ├── js/
│       │   ├── api.js           # API client, toast notifications, formatters
│       │   ├── auth.js          # Authentication, session guards, role redirection
│       │   ├── admin.js         # Admin dashboard controller & analytics renderer
│       │   ├── farmer.js        # Farmer registration controller
│       │   ├── shop.js          # Shop partial acceptance & inventory controller
│       │   ├── rider.js         # Courier dispatch & status progression controller
│       │   ├── public.js        # Customer storefront & shelf controller
│       │   └── trace.js         # Complete verified audit journey controller
│       └── images/              # Distinct crop assets & logos
│
├── data/
│   ├── agritrace.db             # Persistent SQLite database
│   └── market_prices_sample.csv # Historical agricultural market pricing dataset
│
├── data_science/
│   ├── cleaning.py              # Dataset sanitization & outlier treatment
│   ├── feature_engineering.py   # Rolling moving averages & price momentum
│   ├── price_analysis.py        # Min, max, avg, price trend calculations
│   ├── demand_analysis.py       # High / Medium / Low demand categorization
│   ├── shop_recommendation.py   # Haversine distance & capacity recommendations
│   ├── anomaly_detection.py     # Suspicious volume & allocation overflow detection
│   └── analytics.py             # Supply-chain KPIs (turnaround, wastage mitigation)
│
├── generated_qr/                # Real PNG barcodes generated by Python qrcode
├── uploads/                     # Uploaded crop photos (JPG, PNG, WebP)
├── docs/                        # Comprehensive documentation
├── tests/                       # Pytest test suite (14/14 tests passing)
├── requirements.txt
├── run.py                       # Single-command application launcher
└── README.md
```

---

## 🚀 Quick Start (Windows / VS Code)

### 1. Prerequisites
- Python 3.10+ installed and added to PATH.

### 2. Setup Virtual Environment (Optional)
```powershell
python -m venv venv
venv\Scripts\activate
```

### 3. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 4. Run the Application
```powershell
python run.py
```
*Alternatively:*
```powershell
uvicorn backend.main:app --reload
```

The server will automatically initialize the database and seed all accounts, 6 shops, and test journeys. Open your browser at:
👉 **`http://localhost:8000`**

---

## 🔑 Default Login Credentials

| Role | Email | Password | Access / Features |
|---|---|---|---|
| **ADMIN** | `admin@agritrace.local` | `Admin@123` | Complete visibility: 10 KPI stat cards, all crops, all shops, riders, allocations, data science dashboards. |
| **FARMER** | `farmer@agritrace.local` | `Farmer@123` | Register farm plots, register crops with auto-generated ID & photo upload, monitor shop acceptances. |
| **RIDER 1** | `rider@agritrace.local` | `Rider@123` | View open pickup broadcasts, atomic "First Rider Wins" acceptance, progress status checkpoints. |
| **RIDER 2** | `rider2@agritrace.local` | `Rider@123` | Second courier for testing race conditions and first-rider-wins concurrency. |
| **SHOP A** | `shopA@agritrace.local` | `Shop@123` | FC Road Organic Mart: Partial quantity acceptance, live inventory, QR stickers. |
| **SHOP B** | `shopB@agritrace.local` | `Shop@123` | Deccan Fresh Agro: Inbound requisitions, cold-chain monitoring. |
| **SHOP C** | `shopC@agritrace.local` | `Shop@123` | Kothrud Farm Superstore. |
| **SHOP D** | `shopD@agritrace.local` | `Shop@123` | Baner Organic Grocers. |
| **SHOP E** | `shopE@agritrace.local` | `Shop@123` | Magarpatta Agro Hub. |
| **SHOP F** | `shopF@agritrace.local` | `Shop@123` | Hinjewadi Tech Greens. |
| **CUSTOMER** | *(No Login Required)* | *(No Password)* | Open `/public-trace.html` or scan any QR code. |

---

## 🧪 Running Automated Tests

To run the automated test suite covering authentication, crop registration, partial acceptance, concurrency locking, inventory updates, and public trace:

```powershell
python -m pytest -v
```

All 14 comprehensive tests pass:
- `test_auth.py` (Admin, Farmer, Rider, Shop Manager logins, invalid credentials)
- `test_crops.py` (Crop registration, sequential ID generation, listing)
- `test_shop_requests.py` (Partial acceptance 15 + 10 + 5 = 30 KG balance verification, overflow rejection)
- `test_transport.py` (First-Rider-Wins atomic concurrency, status transitions, automatic inventory restock)
- `test_public_trace.py` (Public shop list, individual crop cards, unique QR codes, complete trace)
- `test_data_science.py` (Price trends, demand categorization, shop recommendation, anomaly alerts)

---

## 📱 Customer Trace Flow

1. **Browse Shops**: Open `http://localhost:8000/public-trace.html` to see all 6 verified retail stores.
2. **Select Shop A**: Click Shop A to inspect active stock:
   - **Tomato** (15 KG, `CROP-2026-0001`, `QR-001`)
   - **Onion** (10 KG, `CROP-2026-0002`, `QR-004`)
   - **Potato** (20 KG, `CROP-2026-0003`, `QR-006`)
3. **Inspect Crop**: View the product photo, batch metadata, and scannable QR code.
4. **View Audit**: Scan the product QR or open `/trace/{crop_id}` to inspect its complete Farm Origin, every shop allocation, transport updates, and recorded timeline. Prices and image geotag verification are shown only when supported by database records.
