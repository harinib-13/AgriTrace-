# AgriTrace End-to-End Workflow Guide

## Scenario: Complete Lifecycle Demonstration

### 1. Farmer Registration & Harvest Broadcast
1. Login as Farmer (`farmer@agritrace.local` / `Farmer@123`).
2. Click **+ Register New Crop**.
3. Select Crop: **Tomato**, Variety: **Roma Organic**, Quantity: **30 KG**.
4. Upload crop photo or use auto-assigned photo.
5. Submit form. The system automatically:
   - Assigns sequential identifier: `CROP-2026-0005`.
   - Calculates distance to all 6 shops using Haversine formula.
   - Broadcasts shop request notifications.

### 2. Multi-Shop Partial Acceptance
1. Login as Shop A (`shopA@agritrace.local` / `Shop@123`).
2. View inbound request for 30 KG Tomato. Click **Accept Qty**.
3. Accept **15 KG**.
   - Remaining quantity on farm becomes **15 KG**.
   - Status transitions to `PARTIALLY_ACCEPTED`.
   - Creates Transport Request for 15 KG.
   - Generates unique QR `QR-001`.
4. Login as Shop B (`shopB@agritrace.local` / `Shop@123`).
5. Accept **10 KG**.
   - Remaining quantity becomes **5 KG**.
6. Login as Shop C (`shopC@agritrace.local` / `Shop@123`).
7. Accept remaining **5 KG**.
   - Remaining quantity becomes **0 KG**.
   - Status transitions to `FULLY_ACCEPTED`.

### 3. First-Rider-Wins Dispatch
1. Login as Rider 1 (`rider@agritrace.local` / `Rider@123`).
2. Open Broadcasts lists the dispatch.
3. Rider 1 clicks **Accept Dispatch**.
4. If Rider 2 (`rider2@agritrace.local`) simultaneously clicks accept, the atomic SQL check prevents duplicate assignment and returns HTTP 409 Conflict.

### 4. Cold-Chain Transport Checkpoints
1. Rider 1 marks **PICKED UP** at farm loading dock.
2. Rider 1 marks **IN TRANSIT** along expressway corridor.
3. Rider 1 marks **NEAR SHOP** within 2 km of destination.
4. Rider 1 marks **DELIVERED**.
   - The database automatically adds 15 KG of Tomato to Shop A's `inventory` table!
   - Crop status is marked `DELIVERED`.

### 5. Customer Verification (No Login Required)
1. Customer navigates to `/public-trace.html`.
2. Sees all 6 shops: Shop A, Shop B, Shop C, Shop D, Shop E, Shop F.
3. Clicks **Shop A**.
4. Sees all delivered crops: **Tomato (15 KG)**, **Onion (10 KG)**, **Potato (20 KG)** with separate photos.
5. Clicks **View Full Trace** or scans QR with phone camera.
6. Complete immutable journey displays:
   - Farmer: Ramesh Kumar
   - Farm: Green Valley Agro Farm, Daund Eco-Cluster
   - Harvest: 24 Oct 2026
   - Shop: Shop A (FC Road)
   - Courier: Vikram Singh (MH-12-AG-4021)
   - Verified Checkpoints: Registration → Harvested → Dispatched → Accepted → In Transit → Delivered!
