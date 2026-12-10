/* ==========================================================================
   AGRITRACE PUBLIC CUSTOMER PORTAL CONTROLLER (Zero Login Required)
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  const path = window.location.pathname;

  if (path.includes("public-trace") || path.endsWith("/public-trace.html") || path.endsWith("/public-trace")) {
    loadPublicShops();
  } else if (path.includes("shop-crops") || path.endsWith("/shop-crops.html") || path.endsWith("/shop-crops")) {
    loadShopCrops();
  } else if (path.includes("crop.") || path.endsWith("/crop.html") || path.endsWith("/crop")) {
    loadCropDetail();
  }
});

// 1. ALL SHOPS LISTING
async function loadPublicShops() {
  const container = document.getElementById("publicShopsGrid");
  if (!container) return;
  container.innerHTML = "<p>Scanning verified agricultural retail networks...</p>";

  try {
    const shops = await API.get("/api/public/shops");
    if (shops.length === 0) {
      container.innerHTML = "<p>No active shops found.</p>";
      return;
    }

    container.innerHTML = shops.map(s => `
      <div class="shop-card">
        <div class="shop-card-header">
          <span class="shop-code-pill">${s.shop_code}</span>
          <span class="badge badge-fully-accepted">Verified Retailer</span>
        </div>
        <h3 class="shop-name">${s.shop_name}</h3>
        <p class="shop-address">
          <span>📍</span>
          <span>${s.address}, ${s.village_area}, ${s.district}</span>
        </p>

        <div class="shop-stats-row">
          <div class="shop-stat-col">
            <div class="shop-stat-num">${s.available_crops_count}</div>
            <div class="shop-stat-label">Available Crops</div>
          </div>
          <div class="shop-stat-col">
            <div class="shop-stat-num">${s.phone}</div>
            <div class="shop-stat-label">Customer Support</div>
          </div>
        </div>

        <a href="/shop-crops.html?shop_id=${s.shop_code}" class="btn btn-primary" style="margin-top:auto;">
          Browse Available Produce →
        </a>
      </div>
    `).join("");
  } catch (err) {
    container.innerHTML = `<p style="color:var(--danger);">Error loading shops: ${err.message}</p>`;
  }
}

// 2. SHOP CROPS SHELF (Tomato, Onion, Potato, etc.)
async function loadShopCrops() {
  const params = new URLSearchParams(window.location.search);
  const shopId = params.get("shop_id") || "SHOP-001";

  const shopHeader = document.getElementById("shopHeaderTitle");
  const shopAddress = document.getElementById("shopHeaderAddress");
  const container = document.getElementById("shopCropsGrid");

  try {
    const data = await API.get(`/api/public/shops/${shopId}/crops`);
    const shop = data.shop;
    const crops = data.crops;

    if (shopHeader) shopHeader.textContent = `${shop.shop_name} — Farm Produce Shelf`;
    if (shopAddress) shopAddress.textContent = `📍 ${shop.address}, ${shop.village_area}, ${shop.district} • Contact: ${shop.phone}`;

    if (!container) return;

    if (crops.length === 0) {
      container.innerHTML = `
        <div style="grid-column: 1/-1; padding:40px; text-align:center; background:#fff; border-radius:12px; border:1px solid #e5e7eb;">
          <h3>No crops currently in stock at this shop.</h3>
          <p style="color:var(--text-muted); margin-top:8px;">Produce will appear here automatically as soon as drivers complete farm-to-shop deliveries.</p>
          <a href="/public-trace.html" class="btn btn-outline" style="margin-top:16px;">← Back to All Shops</a>
        </div>
      `;
      return;
    }

    container.innerHTML = crops.map(c => `
      <div class="crop-card">
        <div class="crop-card-img-wrap">
          <img src="${c.crop_photo_url || '/static/images/default-crop.png'}" class="crop-card-img" alt="${c.crop_name}">
          <div class="crop-badge-overlay">
            <span class="badge badge-fully-accepted">Certified Fresh</span>
          </div>
        </div>

        <div class="crop-card-body">
          <h3 class="crop-card-title">${c.crop_name.toUpperCase()}</h3>
          <div class="crop-variety">${c.variety}</div>

          <div class="crop-card-meta">
            <div>
              <span class="crop-qty-val">${c.quantity} ${c.unit}</span>
              <div style="font-size:11px; color:var(--text-muted);">Current In Stock</div>
            </div>
            <div>
              <strong>${c.crop_id}</strong>
              <div style="font-size:11px; color:var(--text-muted);">${c.qr_code_id}</div>
            </div>
          </div>

          <div class="crop-card-actions">
            <a href="/crop.html?crop_id=${c.crop_id}&shop_id=${shopId}" class="btn btn-outline btn-sm" style="flex:1;">
              View QR & Details
            </a>
            <a href="/trace.html?crop_id=${c.crop_id}&shop_id=${shopId}" class="btn btn-primary btn-sm" style="flex:1;">
              View Full Trace
            </a>
          </div>
        </div>
      </div>
    `).join("");
  } catch (err) {
    if (container) container.innerHTML = `<p style="color:var(--danger);">Error loading shop produce: ${err.message}</p>`;
  }
}

// 3. INDIVIDUAL CROP DETAILS & QR CODE
async function loadCropDetail() {
  const params = new URLSearchParams(window.location.search);
  const cropId = params.get("crop_id") || "CROP-2026-0001";
  const shopId = params.get("shop_id") || "SHOP-001";

  try {
    const trace = await API.get(`/api/public/trace/${cropId}/${shopId}`);
    const product = trace.product;
    const farm = trace.farm_origin;
    const farmer = trace.farmer;
    const shop = trace.shop;

    // Set UI elements
    document.getElementById("cropDetailPhoto").src = product.crop_photo_url || "/static/images/default-crop.png";
    document.getElementById("cropDetailName").textContent = product.crop_name;
    document.getElementById("cropDetailId").textContent = product.crop_id;
    document.getElementById("cropDetailVariety").textContent = product.variety;
    document.getElementById("cropDetailQuantity").textContent = `${product.quantity} ${product.unit}`;
    document.getElementById("cropDetailStatus").innerHTML = formatStatusBadge(product.status);
    document.getElementById("cropDetailHarvestDate").textContent = trace.harvest.harvest_date;
    document.getElementById("cropDetailFarm").textContent = `${farm.farm_name} (${farm.village}, ${farm.district})`;
    document.getElementById("cropDetailFarmer").textContent = farmer.farmer_name;
    document.getElementById("cropDetailShop").textContent = `${shop.shop_name} (${shop.address})`;

    // QR Code Box
    const qrImg = document.getElementById("cropDetailQRImage");
    qrImg.src = product.qr_image_url;

    // Action buttons
    document.getElementById("btnDownloadQR").href = `/api/qr/${product.crop_id}/${shop.shop_code}/download`;
    document.getElementById("btnPrintQR").href = `/qr.html?crop_id=${product.crop_id}&shop_id=${shop.shop_code}`;
    document.getElementById("btnViewFullTrace").href = `/trace.html?crop_id=${product.crop_id}&shop_id=${shop.shop_code}`;
  } catch (err) {
    console.error("Error loading crop detail:", err);
    showToast(err.message, "error");
  }
}
