import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from backend.database import SessionLocal, Base, engine
from backend.models import (
    User, Farmer, Farm, Shop, Rider, Crop, CropAllocation,
    TransportRequest, TransportUpdate, Inventory, QRRecord, TraceEvent, Notification
)
from backend.security import hash_password
from backend.services.qr_service import generate_crop_shop_qr

def seed_database():
    """Seed development database with all requested accounts, 6 shops, and realistic multi-crop journey records."""
    # Ensure tables exist
    Base.metadata.create_all(bind=engine)
    db: Session = SessionLocal()

    try:
        # Check if already seeded
        if db.query(User).filter(User.email == "admin@agritrace.local").first():
            print("Database already seeded. Skipping initial seeding.")
            return

        print("Seeding AgriTrace database with development records...")

        # 1. ADMIN ACCOUNT
        admin_user = User(
            email="admin@agritrace.local",
            hashed_password=hash_password("Admin@123"),
            full_name="Dr. Rajesh Patel (State Director)",
            role="ADMIN",
            phone="+91 98765 00001",
            created_at=datetime.now(timezone.utc) - timedelta(days=30)
        )
        db.add(admin_user)

        # 2. FARMER ACCOUNT & FARM
        farmer_user = User(
            email="farmer@agritrace.local",
            hashed_password=hash_password("Farmer@123"),
            full_name="Ramesh Kumar",
            role="FARMER",
            phone="+91 98220 12345",
            created_at=datetime.now(timezone.utc) - timedelta(days=25)
        )
        db.add(farmer_user)
        db.flush()

        farmer_profile = Farmer(
            farmer_code="FARMER-001",
            user_id=farmer_user.id,
            village="Daund Eco-Cluster",
            district="Pune",
            state="Maharashtra",
            latitude=18.4682,
            longitude=74.5824
        )
        db.add(farmer_profile)
        db.flush()

        farm = Farm(
            farm_code="FARM-001",
            farmer_id=farmer_profile.id,
            farm_name="Green Valley Agro Farm",
            village="Daund Eco-Cluster",
            district="Pune",
            state="Maharashtra",
            latitude=18.4682,
            longitude=74.5824,
            farm_area_acres=12.5,
            farm_image_url="/static/images/farm1.png",
            registration_date=datetime.now(timezone.utc) - timedelta(days=20)
        )
        db.add(farm)
        db.flush()

        # 3. RIDERS (Seed 2 riders for first-rider concurrency demonstration)
        rider_user1 = User(
            email="rider@agritrace.local",
            hashed_password=hash_password("Rider@123"),
            full_name="Vikram Singh",
            role="RIDER",
            phone="+91 94220 67890",
            created_at=datetime.now(timezone.utc) - timedelta(days=20)
        )
        rider_user2 = User(
            email="rider2@agritrace.local",
            hashed_password=hash_password("Rider@123"),
            full_name="Anil Jadhav",
            role="RIDER",
            phone="+91 94220 67891",
            created_at=datetime.now(timezone.utc) - timedelta(days=20)
        )
        db.add_all([rider_user1, rider_user2])
        db.flush()

        rider_profile1 = Rider(
            rider_code="RIDER-001",
            user_id=rider_user1.id,
            phone="+91 94220 67890",
            vehicle_type="Refrigerated Van",
            vehicle_number="MH-12-AG-4021",
            is_available=True,
            current_latitude=18.5204,
            current_longitude=73.8567
        )
        rider_profile2 = Rider(
            rider_code="RIDER-002",
            user_id=rider_user2.id,
            phone="+91 94220 67891",
            vehicle_type="Insulated Pickup",
            vehicle_number="MH-12-TR-9982",
            is_available=True,
            current_latitude=18.5590,
            current_longitude=73.7868
        )
        db.add_all([rider_profile1, rider_profile2])
        db.flush()

        # 4. SIX SHOPS (Shop A to Shop F)
        shop_configs = [
            ("SHOP-001", "Shop A", "shopA@agritrace.local", "+91 98230 11001", "Shop A - FC Road Organic Mart", "Shivaji Nagar", "Pune", "Maharashtra", 18.5204, 73.8567),
            ("SHOP-002", "Shop B", "shopB@agritrace.local", "+91 98230 11002", "Shop B - Deccan Fresh Agro", "Deccan Gymkhana", "Pune", "Maharashtra", 18.5144, 73.8406),
            ("SHOP-003", "Shop C", "shopC@agritrace.local", "+91 98230 11003", "Shop C - Kothrud Farm Superstore", "Kothrud", "Pune", "Maharashtra", 18.5074, 73.8077),
            ("SHOP-004", "Shop D", "shopD@agritrace.local", "+91 98230 11004", "Shop D - Baner Organic Grocers", "Baner High Street", "Pune", "Maharashtra", 18.5590, 73.7868),
            ("SHOP-005", "Shop E", "shopE@agritrace.local", "+91 98230 11005", "Shop E - Magarpatta Agro Hub", "Hadapsar", "Pune", "Maharashtra", 18.5126, 73.9298),
            ("SHOP-006", "Shop F", "shopF@agritrace.local", "+91 98230 11006", "Shop F - Hinjewadi Tech Greens", "Phase 1 Hinjewadi", "Pune", "Maharashtra", 18.5913, 73.7389)
        ]

        created_shops = []
        for code, name, email, phone, addr, village_area, district, state, lat, lon in shop_configs:
            u = User(
                email=email,
                hashed_password=hash_password("Shop@123"),
                full_name=f"{name} Manager",
                role="SHOP_MANAGER",
                phone=phone,
                created_at=datetime.now(timezone.utc) - timedelta(days=20)
            )
            db.add(u)
            db.flush()

            sh = Shop(
                shop_code=code,
                shop_name=name,
                user_id=u.id,
                email=email,
                phone=phone,
                address=addr,
                village_area=village_area,
                district=district,
                state=state,
                latitude=lat,
                longitude=lon,
                created_at=datetime.now(timezone.utc) - timedelta(days=20)
            )
            db.add(sh)
            db.flush()
            created_shops.append(sh)

        shopA, shopB, shopC, shopD, shopE, shopF = created_shops

        # 5. SAMPLE CROPS (Tomato, Onion, Potato, Carrot)
        # Crop 1: Tomato (30 KG) -> Shop A (15 KG), Shop B (10 KG), Shop C (5 KG)
        # Fully allocated (15 + 10 + 5 = 30 KG), remaining = 0 KG!
        crop_tomato = Crop(
            crop_id="CROP-2026-0001",
            crop_name="Tomato",
            variety="Roma Hybrid",
            original_quantity=30.0,
            remaining_quantity=0.0,
            unit="KG",
            farm_id=farm.id,
            farmer_id=farmer_profile.id,
            harvest_date=datetime.now(timezone.utc) - timedelta(days=3),
            crop_photo_url="/static/images/tomato.png",
            status="DELIVERED",
            latitude=farm.latitude,
            longitude=farm.longitude,
            created_at=datetime.now(timezone.utc) - timedelta(days=3)
        )

        # Crop 2: Onion (20 KG) -> Shop A (10 KG), Shop D (10 KG)
        crop_onion = Crop(
            crop_id="CROP-2026-0002",
            crop_name="Onion",
            variety="Red Nashik",
            original_quantity=20.0,
            remaining_quantity=0.0,
            unit="KG",
            farm_id=farm.id,
            farmer_id=farmer_profile.id,
            harvest_date=datetime.now(timezone.utc) - timedelta(days=4),
            crop_photo_url="/static/images/onion.png",
            status="DELIVERED",
            latitude=farm.latitude,
            longitude=farm.longitude,
            created_at=datetime.now(timezone.utc) - timedelta(days=4)
        )

        # Crop 3: Potato (20 KG) -> Shop A (20 KG)
        crop_potato = Crop(
            crop_id="CROP-2026-0003",
            crop_name="Potato",
            variety="Kufri Jyoti",
            original_quantity=20.0,
            remaining_quantity=0.0,
            unit="KG",
            farm_id=farm.id,
            farmer_id=farmer_profile.id,
            harvest_date=datetime.now(timezone.utc) - timedelta(days=2),
            crop_photo_url="/static/images/potato.png",
            status="DELIVERED",
            latitude=farm.latitude,
            longitude=farm.longitude,
            created_at=datetime.now(timezone.utc) - timedelta(days=2)
        )

        # Crop 4: Carrot (15 KG) -> Shop B (15 KG)
        crop_carrot = Crop(
            crop_id="CROP-2026-0004",
            crop_name="Carrot",
            variety="Orange Kuroda",
            original_quantity=15.0,
            remaining_quantity=0.0,
            unit="KG",
            farm_id=farm.id,
            farmer_id=farmer_profile.id,
            harvest_date=datetime.now(timezone.utc) - timedelta(days=1),
            crop_photo_url="/static/images/carrot.png",
            status="DELIVERED",
            latitude=farm.latitude,
            longitude=farm.longitude,
            created_at=datetime.now(timezone.utc) - timedelta(days=1)
        )

        db.add_all([crop_tomato, crop_onion, crop_potato, crop_carrot])
        db.flush()

        # Helper to set up a complete journey from Allocation -> QR -> Transport -> Timeline -> Inventory
        def build_full_delivered_journey(crop_obj, shop_obj, qty, qr_code_str, rider_obj, day_offset):
            base_time = datetime.now(timezone.utc) - timedelta(days=day_offset)

            # Allocation
            alloc = CropAllocation(
                allocation_code=f"ALLOC-{crop_obj.crop_id}-{shop_obj.shop_code}",
                crop_id=crop_obj.id,
                shop_id=shop_obj.id,
                requested_quantity=crop_obj.original_quantity,
                accepted_quantity=qty,
                status="ACCEPTED",
                created_at=base_time
            )
            db.add(alloc)
            db.flush()

            # Real QR
            qr_res = generate_crop_shop_qr(crop_obj.crop_id, shop_obj.shop_code)
            qr_rec = QRRecord(
                qr_code_id=qr_code_str,
                crop_id=crop_obj.id,
                shop_id=shop_obj.id,
                crop_allocation_id=alloc.id,
                trace_url=qr_res["trace_url"],
                qr_image_path=qr_res["relative_url"],
                created_at=base_time + timedelta(hours=1)
            )
            db.add(qr_rec)
            db.flush()

            # Transport
            tr = TransportRequest(
                transport_code=f"TR-{crop_obj.crop_id}-{shop_obj.shop_code}",
                crop_id=crop_obj.id,
                crop_allocation_id=alloc.id,
                shop_id=shop_obj.id,
                quantity=qty,
                pickup_location=f"{farm.farm_name}, {farm.village}",
                destination_location=f"{shop_obj.shop_name}, {shop_obj.address}",
                status="DELIVERED",
                assigned_rider_id=rider_obj.id,
                vehicle_number=rider_obj.vehicle_number,
                created_at=base_time + timedelta(hours=1)
            )
            db.add(tr)
            db.flush()

            # Transport checkpoints
            t1 = base_time + timedelta(hours=2)
            t2 = base_time + timedelta(hours=3)
            t3 = base_time + timedelta(hours=4)
            t4 = base_time + timedelta(hours=5)

            u1 = TransportUpdate(transport_id=tr.id, status="ASSIGNED", timestamp=t1, location_name=farm.village, rider_id=rider_obj.id, notes="Courier dispatched for farm collection.")
            u2 = TransportUpdate(transport_id=tr.id, status="PICKED_UP", timestamp=t2, location_name=f"{farm.farm_name} Loading Dock", rider_id=rider_obj.id, notes="Produce inspected, loaded into temperature-controlled hold.")
            u3 = TransportUpdate(transport_id=tr.id, status="IN_TRANSIT", timestamp=t3, location_name="Pune-Solapur Highway KM 42", rider_id=rider_obj.id, notes="Cruising along highway corridor in optimal chill chain.")
            u4 = TransportUpdate(transport_id=tr.id, status="NEAR_SHOP", timestamp=t4 - timedelta(minutes=20), location_name=f"{shop_obj.village_area} Bypass", rider_id=rider_obj.id, notes="Driver within 1.5 km of store unloading bay.")
            u5 = TransportUpdate(transport_id=tr.id, status="DELIVERED", timestamp=t4, location_name=shop_obj.address, rider_id=rider_obj.id, notes="Shipment verified by shop manager and moved to retail shelf.")
            db.add_all([u1, u2, u3, u4, u5])

            # Complete Trace Timeline Events
            te_reg = TraceEvent(crop_id=crop_obj.id, shop_id=shop_obj.id, event_type="CROP_REGISTERED", title="Crop Registered on AgriTrace", description=f"Registered batch {crop_obj.crop_id} ({crop_obj.variety}) on national digital ledger.", actor_name=farmer_user.full_name, actor_role="FARMER", location=f"{farm.farm_name}, {farm.village}", timestamp=base_time)
            te_har = TraceEvent(crop_id=crop_obj.id, shop_id=shop_obj.id, event_type="HARVESTED", title="Harvest Quality Verification", description=f"Manually harvested and graded grade-A produce.", actor_name=farmer_user.full_name, actor_role="FARMER", location=farm.village, timestamp=base_time + timedelta(minutes=30))
            te_req = TraceEvent(crop_id=crop_obj.id, shop_id=shop_obj.id, event_type="SHOP_REQUEST_SENT", title="Shop Requisition Broadcasted", description=f"Broadcast sent to nearby licensed agri-retailers.", actor_name="AgriTrace Router", actor_role="SYSTEM", location=farm.village, timestamp=base_time + timedelta(hours=1))
            te_acc = TraceEvent(crop_id=crop_obj.id, shop_id=shop_obj.id, event_type="SHOP_ACCEPTED", title=f"Shop Acceptance ({qty} {crop_obj.unit})", description=f"{shop_obj.shop_name} officially accepted {qty} {crop_obj.unit}.", actor_name=shop_obj.shop_name, actor_role="SHOP_MANAGER", location=shop_obj.shop_name, timestamp=base_time + timedelta(hours=1, minutes=15))
            te_tr_req = TraceEvent(crop_id=crop_obj.id, shop_id=shop_obj.id, event_type="TRANSPORT_REQUESTED", title="Cold-Chain Transport Dispatched", description=f"Automated transport order generated for pickup.", actor_name="AgriTrace Logistics", actor_role="SYSTEM", location=farm.village, timestamp=base_time + timedelta(hours=1, minutes=30))
            te_rid = TraceEvent(crop_id=crop_obj.id, shop_id=shop_obj.id, event_type="RIDER_ASSIGNED", title="Driver Accepted Route", description=f"Driver {rider_obj.user.full_name} ({rider_obj.vehicle_number}) confirmed booking.", actor_name=rider_obj.user.full_name, actor_role="RIDER", location=farm.village, timestamp=t1)
            te_pic = TraceEvent(crop_id=crop_obj.id, shop_id=shop_obj.id, event_type="PICKED_UP", title="Produce Loaded & Picked Up", description=f"Produce verified at farm gate and loaded safely.", actor_name=rider_obj.user.full_name, actor_role="RIDER", location=f"{farm.farm_name} Gate", timestamp=t2)
            te_tra = TraceEvent(crop_id=crop_obj.id, shop_id=shop_obj.id, event_type="IN_TRANSIT", title="In Transit on Highway", description=f"GPS tracking confirmed movement towards destination.", actor_name=rider_obj.user.full_name, actor_role="RIDER", location="Highway Expressway", timestamp=t3)
            te_nea = TraceEvent(crop_id=crop_obj.id, shop_id=shop_obj.id, event_type="NEAR_SHOP", title="Approaching Shop Delivery Dock", description=f"Driver arrived in vicinity of {shop_obj.shop_name}.", actor_name=rider_obj.user.full_name, actor_role="RIDER", location=shop_obj.village_area, timestamp=t4 - timedelta(minutes=20))
            te_del = TraceEvent(crop_id=crop_obj.id, shop_id=shop_obj.id, event_type="DELIVERED", title="Delivered & Verified at Shop Shelf", description=f"Accepted by shop team. QR code ready for consumer verification.", actor_name=shop_obj.shop_name, actor_role="SHOP_MANAGER", location=shop_obj.address, timestamp=t4)

            db.add_all([te_reg, te_har, te_req, te_acc, te_tr_req, te_rid, te_pic, te_tra, te_nea, te_del])

            # Shop Inventory
            inv = Inventory(
                shop_id=shop_obj.id,
                crop_id=crop_obj.id,
                crop_name=crop_obj.crop_name,
                variety=crop_obj.variety,
                quantity=qty,
                unit=crop_obj.unit,
                delivered_date=t4,
                qr_record_id=qr_rec.id
            )
            db.add(inv)

        # Build requested allocations:
        # 1. Tomato -> Shop A (15 KG) [QR-001]
        build_full_delivered_journey(crop_tomato, shopA, 15.0, "QR-001", rider_profile1, 3)
        # 2. Tomato -> Shop B (10 KG) [QR-002]
        build_full_delivered_journey(crop_tomato, shopB, 10.0, "QR-002", rider_profile2, 3)
        # 3. Tomato -> Shop C (5 KG) [QR-003]
        build_full_delivered_journey(crop_tomato, shopC, 5.0, "QR-003", rider_profile1, 3)

        # 4. Onion -> Shop A (10 KG) [QR-004]
        build_full_delivered_journey(crop_onion, shopA, 10.0, "QR-004", rider_profile2, 4)
        # 5. Onion -> Shop D (10 KG) [QR-005]
        build_full_delivered_journey(crop_onion, shopD, 10.0, "QR-005", rider_profile1, 4)

        # 6. Potato -> Shop A (20 KG) [QR-006]
        build_full_delivered_journey(crop_potato, shopA, 20.0, "QR-006", rider_profile1, 2)

        # 7. Carrot -> Shop B (15 KG) [QR-007]
        build_full_delivered_journey(crop_carrot, shopB, 15.0, "QR-007", rider_profile2, 1)

        # Commit all seeded items
        db.commit()
        print("AgriTrace development database seeded successfully!")

    except Exception as e:
        db.rollback()
        print(f"Error during database seed: {e}")
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
