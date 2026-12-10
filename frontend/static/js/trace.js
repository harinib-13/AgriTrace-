/**
 * AgriTrace — Product Traceability Page (trace.js)
 *
 * Flow:
 *  1. Read product_id from URL query param (?crop_id=CROP-...) or path (/trace/CROP-...)
 *  2. Fetch /api/trace/{product_id}
 *  3. Render all sections: product, farmer, farm, shops, pricing, transport, timeline, QR
 *
 * This page is READ-ONLY — customers cannot edit anything.
 */

document.addEventListener("DOMContentLoaded", initTracePage);

async function initTracePage() {
  const productId = extractProductId();

  if (!productId) {
    showNotFound("Missing product ID. This traceability link does not contain a valid product ID.");
    return;
  }

  try {
    const trace = await API.get(`/api/trace/${encodeURIComponent(productId)}`);
    hideLoading();
    showTracePage();
    renderAll(trace, productId);
  } catch (err) {
    console.error("Trace fetch failed:", err);
    const msg = err.message && err.message.includes("not found")
      ? `Product '${productId}' was not found in the AgriTrace database. Please check the QR code.`
      : "Unable to load product trace. Please try again.";
    showNotFound(msg);
  }
}

/* ─── URL extraction ──────────────────────────────────────────────────── */

function extractProductId() {
  // 1. Query param: /trace.html?crop_id=CROP-2026-0001
  const params = new URLSearchParams(window.location.search);
  const fromParam = params.get("crop_id") || params.get("product_id");
  if (fromParam) return decodeURIComponent(fromParam.trim());

  // 2. Path: /trace/CROP-2026-0001 (before redirect fires or if page is served directly)
  const pathMatch = window.location.pathname.match(/\/trace\/([^/]+)\/?$/);
  if (pathMatch) return decodeURIComponent(pathMatch[1].trim());

  return null;
}

/* ─── Page state helpers ─────────────────────────────────────────────── */

function hideLoading() {
  const el = document.getElementById("traceLoading");
  if (el) el.style.display = "none";
}

function showNotFound(msg) {
  hideLoading();
  const page = document.getElementById("tracePage");
  if (page) page.style.display = "none";
  const nf = document.getElementById("traceNotFound");
  if (nf) nf.style.display = "";
  const msgEl = document.getElementById("traceNotFoundMsg");
  if (msgEl && msg) msgEl.textContent = msg;
}

function showTracePage() {
  const page = document.getElementById("tracePage");
  if (page) page.style.display = "";
}

/* ─── Main render orchestrator ───────────────────────────────────────── */

function renderAll(trace, productId) {
  const { product, farmer, farm, shops, transport, timeline, pricing, verification } = trace;

  renderHero(product, verification);
  renderProduct(product);
  renderFarmer(farmer, farm);
  renderShopJourney(shops || []);
  renderPricing(pricing || {}, product);
  renderTransport(transport || []);
  renderTimeline(timeline || []);
  renderQR(product, shops || [], productId);
}

/* ─── Hero banner ────────────────────────────────────────────────────── */

function renderHero(product, verification) {
  const isValid = verification && verification.valid;
  setText("heroVerifiedLabel", isValid ? "✓ PRODUCT VERIFIED" : "✗ PRODUCT NOT FOUND");
  setText("heroProductName", (product.name || product.crop_name || "Unknown").toUpperCase());
  setText("heroProductId", product.product_id || product.crop_id || "—");
  setText("heroQuantity", `${fVal(product.quantity)} ${fVal(product.unit, "")}`);
  setText("heroQrStatus", `QR STATUS: ${isValid ? "VALID ✓" : "INVALID"}`);

  const pill = document.getElementById("heroStatusPill");
  if (pill) {
    const status = product.status || "";
    pill.textContent = status.replace(/_/g, " ");
    pill.className = "trace-status-pill " + statusPillClass(status);
  }
}

function statusPillClass(status) {
  const map = {
    DELIVERED: "status-delivered",
    IN_TRANSIT: "status-in-transit",
    NEAR_SHOP: "status-in-transit",
    PICKED_UP: "status-in-transit",
    FULLY_ACCEPTED: "status-accepted",
    PARTIALLY_ACCEPTED: "status-accepted",
    SHOP_ACCEPTED: "status-accepted",
    RIDER_ASSIGNED: "status-pending",
    TRANSPORT_REQUESTED: "status-pending",
    PENDING_SHOP: "status-pending",
    REGISTERED: "status-pending",
  };
  return map[status] || "status-default";
}

/* ─── Product Details ─────────────────────────────────────────────────── */

function renderProduct(product) {
  const img = document.getElementById("prodImage");
  if (img) {
    img.src = product.image_url || product.crop_photo_url || "/static/images/default-crop.png";
    img.alt = product.name || product.crop_name || "Product";
    img.onerror = () => { img.src = "/static/images/default-crop.png"; };
  }

  setText("prodName", (product.name || product.crop_name || "—").toUpperCase());
  setText("prodVariety", product.variety || "Variety not recorded");
  setText("prodId", product.product_id || product.crop_id || "—");
  setText("prodQuantity", `${fVal(product.quantity)} ${fVal(product.unit, "")}`.trim());
  setText("prodStatus", (product.status || "—").replace(/_/g, " "));
  setText("prodHarvestDate", fDate(product.harvest_date));
  setText("prodRegistered", fDate(product.registered_at));
  setText("prodLocation", product.current_location || "—");
}

/* ─── Farmer & Farm ───────────────────────────────────────────────────── */

function renderFarmer(farmer, farm) {
  setText("farmerName", farmer.farmer_name || "—");
  setText("farmerCode", farmer.farmer_code || "—");

  setText("farmName", farm.farm_name || "—");
  setText("farmVillage", farm.village || "—");
  setText("farmDistrict", farm.district || "—");
  setText("farmState", farm.state || "—");
  setText("farmArea", farm.farm_area_acres != null ? `${farm.farm_area_acres} acres` : "Not recorded");

  const hasCoords = farm.latitude != null && farm.longitude != null;
  const badge = document.getElementById("geotagBadge");
  const coordsDiv = document.getElementById("geotagCoords");

  if (badge) {
    if (hasCoords) {
      badge.textContent = "📍 GEOTAG VERIFIED";
      badge.className = "geotag-badge geotag-verified";
    } else {
      badge.textContent = "📍 Location Not Available";
      badge.className = "geotag-badge geotag-missing";
    }
  }

  if (hasCoords && coordsDiv) {
    coordsDiv.style.display = "";
    setText("farmLat", farm.latitude.toFixed(6) + "° " + (farm.latitude < 0 ? "S" : "N"));
    setText("farmLon", farm.longitude.toFixed(6) + "° " + (farm.longitude < 0 ? "W" : "E"));
  }
}

/* ─── Shop Journey ────────────────────────────────────────────────────── */

function renderShopJourney(shops) {
  const container = document.getElementById("shopJourneyContainer");
  if (!container) return;

  if (!shops.length) {
    container.innerHTML = `<div style="color:#9ca3af; font-size:14px;">No shop allocations recorded for this product.</div>`;
    return;
  }

  const steps = shops.map((shop, i) => {
    const isLast = i === shops.length - 1;
    const statusLabel = (shop.status || shop.allocation_status || "—").replace(/_/g, " ");
    const statusCls = allocationStatusClass(shop.allocation_status || shop.status || "");
    const accepted = shop.accepted_quantity != null
      ? `${shop.accepted_quantity} ${shop.unit || ""}`.trim()
      : "—";
    const requested = shop.requested_quantity != null
      ? `${shop.requested_quantity} ${shop.unit || ""}`.trim()
      : "—";

    return `
      <div class="shop-step">
        <div class="shop-step-connector">
          <div class="shop-step-dot ${isLast ? "active" : ""}">🏪</div>
          ${!isLast ? `<div class="shop-step-line"></div>` : ""}
        </div>
        <div class="shop-step-body">
          <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:6px; margin-bottom:4px;">
            <div class="shop-step-name">${esc(shop.shop_name || "—")} <span style="font-size:11px; color:#9ca3af; font-weight:600;">${esc(shop.shop_code || "")}</span></div>
            <span class="shop-status-badge ${statusCls}">${esc(statusLabel)}</span>
          </div>
          ${shop.manager_name ? `<div style="font-size:12px; color:#6b7280; margin-bottom:4px;">Manager: <strong>${esc(shop.manager_name)}</strong></div>` : ""}
          <div class="shop-step-location">📍 ${esc(shop.location || shop.address || "—")}</div>
          <div class="shop-step-kv">
            <div class="shop-kv-chip">Requested: <span>${esc(requested)}</span></div>
            <div class="shop-kv-chip">Accepted: <span>${esc(accepted)}</span></div>
            ${shop.requested_at ? `<div class="shop-kv-chip">Requested at: <span>${fDate(shop.requested_at)}</span></div>` : ""}
            ${shop.accepted_at ? `<div class="shop-kv-chip">Accepted at: <span>${fDate(shop.accepted_at)}</span></div>` : ""}
            ${shop.received_at ? `<div class="shop-kv-chip">Received at: <span>${fDate(shop.received_at)}</span></div>` : ""}
          </div>
        </div>
      </div>
    `;
  });

  // Wrap in FARM node at top
  container.innerHTML = `
    <div class="shop-journey-flow">
      <div class="shop-step">
        <div class="shop-step-connector">
          <div class="shop-step-dot">🌱</div>
          <div class="shop-step-line"></div>
        </div>
        <div class="shop-step-body">
          <div class="shop-step-name">Farm (Origin)</div>
          <div class="shop-step-location">Produce dispatched to retail network</div>
        </div>
      </div>
      ${steps.join("")}
      <div class="shop-step">
        <div class="shop-step-connector">
          <div class="shop-step-dot active">📱</div>
        </div>
        <div class="shop-step-body">
          <div class="shop-step-name">Customer</div>
          <div class="shop-step-location">QR scanned — journey verified</div>
        </div>
      </div>
    </div>
  `;
}

function allocationStatusClass(status) {
  const map = {
    ACCEPTED: "status-badge-accepted",
    DELIVERED: "status-badge-delivered",
    PENDING: "status-badge-pending",
    REJECTED: "status-badge-rejected",
    IN_TRANSIT: "status-badge-delivered",
    PICKED_UP: "status-badge-delivered",
    NEAR_SHOP: "status-badge-delivered",
  };
  return map[status] || "status-badge-pending";
}

/* ─── Pricing ─────────────────────────────────────────────────────────── */

function renderPricing(pricing, product) {
  const container = document.getElementById("pricingContainer");
  if (!container) return;

  const cur = pricing.currency === "INR" ? "₹" : (pricing.currency || "₹");
  const unit = pricing.unit || product.unit || "";

  function priceCard(label, value, note, cardClass = "") {
    if (value == null) {
      return `
        <div class="price-card missing">
          <div class="price-label">${esc(label)}</div>
          <div class="price-amount not-recorded">Not recorded</div>
          <div class="price-tag">${esc(note || "")}</div>
        </div>`;
    }
    return `
      <div class="price-card ${cardClass}">
        <div class="price-label">${esc(label)}</div>
        <div class="price-amount ${cardClass === "predicted" ? "predicted-val" : ""}">${cur}${value}${unit ? `/${unit}` : ""}</div>
        <div class="price-tag">${esc(note || "")}</div>
      </div>`;
  }

  function totalCard(label, value, note) {
    if (value == null) {
      return `
        <div class="price-card missing">
          <div class="price-label">${esc(label)}</div>
          <div class="price-amount not-recorded">Not recorded</div>
          <div class="price-tag">${esc(note || "")}</div>
        </div>`;
    }
    return `
      <div class="price-card">
        <div class="price-label">${esc(label)}</div>
        <div class="price-amount">${cur}${value}</div>
        <div class="price-tag">${esc(note || "")}</div>
      </div>`;
  }

  container.innerHTML =
    priceCard("Farmer Expected Price", pricing.farmer_expected_price_per_unit, "Actual transaction") +
    priceCard("Shop Purchase Price", pricing.purchase_price_per_unit, "Actual transaction") +
    priceCard("Shop Selling Price", pricing.selling_price_per_unit, "Actual transaction") +
    totalCard("Total Expected Value", pricing.expected_total_selling_value, "Based on selling price") +
    priceCard("Predicted Price (ML)", pricing.predicted_price_per_unit,
      pricing.prediction_basis || "AI/ML model prediction — not an actual transaction", "predicted");
}

/* ─── Transport Journey ───────────────────────────────────────────────── */

function renderTransport(transports) {
  const container = document.getElementById("transportContainer");
  if (!container) return;

  if (!transports.length) {
    container.innerHTML = `<div style="color:#9ca3af; font-size:14px;">No transport records available for this product.</div>`;
    return;
  }

  container.innerHTML = transports.map(tr => {
    const statusCls = allocationStatusClass(tr.status || "");
    const updatesHtml = (tr.updates || []).length > 0
      ? `<div class="transport-updates-list">
          ${tr.updates.map(u => `
            <div class="transport-update-item">
              <div class="tu-dot"></div>
              <div class="tu-body">
                <div class="tu-status">${esc((u.status || "").replace(/_/g, " "))}</div>
                <div class="tu-meta">
                  ${u.date ? `${esc(u.date)} ${u.time ? "at " + esc(u.time) : ""}` : ""}
                  ${u.location ? ` · 📍 ${esc(u.location)}` : ""}
                  ${u.actor_name ? ` · ${esc(u.actor_name)}` : ""}
                  ${u.notes ? ` — ${esc(u.notes)}` : ""}
                </div>
              </div>
            </div>
          `).join("")}
        </div>`
      : "";

    return `
      <div class="transport-card">
        <div class="transport-header">
          <div class="transport-code">${esc(tr.transport_code || "—")}</div>
          <span class="shop-status-badge ${statusCls}">${esc((tr.status || "—").replace(/_/g, " "))}</span>
        </div>
        <div class="transport-driver-row">
          <div class="transport-driver-avatar">🚚</div>
          <div>
            <div class="transport-driver-name">${esc(tr.driver_name || "Driver not yet assigned")}</div>
            <div class="transport-driver-vehicle">
              ${tr.vehicle_number ? `Vehicle: ${esc(tr.vehicle_number)}` : ""}
              ${tr.vehicle_type ? ` · ${esc(tr.vehicle_type)}` : ""}
            </div>
          </div>
        </div>
        <div class="transport-route-row">
          <div class="transport-route-loc">📦 ${esc(tr.pickup_location || "—")}</div>
          <div class="transport-route-arrow">→</div>
          <div class="transport-route-loc">🏪 ${esc(tr.destination_location || "—")}</div>
        </div>
        <div class="transport-timestamps">
          ${ts("Assigned", tr.assigned_at)}
          ${ts("Picked Up", tr.picked_up_at)}
          ${ts("Delivered", tr.delivered_at)}
        </div>
        ${updatesHtml}
      </div>
    `;
  }).join("");
}

function ts(label, value) {
  return `
    <div class="ts-chip">
      <div class="ts-chip-label">${label}</div>
      <div class="ts-chip-val">${fDate(value)}</div>
    </div>`;
}

/* ─── Timeline ────────────────────────────────────────────────────────── */

function renderTimeline(events) {
  const container = document.getElementById("timelineContainer");
  if (!container) return;

  if (!events.length) {
    container.innerHTML = `<div style="color:#9ca3af; font-size:14px;">No journey events have been recorded yet.</div>`;
    return;
  }

  // Add "QR Verified" as the final event
  const allEvents = [...events, {
    event_type: "QR_VERIFIED",
    title: "QR Code Scanned by Customer",
    description: "Customer scanned the product QR code and verified the complete supply chain journey.",
    actor_name: "Customer",
    actor_role: "CUSTOMER",
    location: "Customer Device",
    date: new Date().toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" }),
    time: new Date().toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit" }),
    _isLatest: true
  }];

  const icons = {
    CROP_REGISTERED: "📋",
    HARVESTED: "🌾",
    SHOP_REQUEST_SENT: "📤",
    SHOP_ACCEPTED: "✅",
    TRANSPORT_REQUESTED: "🔔",
    RIDER_ASSIGNED: "👤",
    PICKED_UP: "📦",
    IN_TRANSIT: "🚚",
    NEAR_SHOP: "📍",
    DELIVERED: "🏪",
    QR_VERIFIED: "📱",
  };

  container.innerHTML = allEvents.map((ev, i) => {
    const isLatest = ev._isLatest || i === allEvents.length - 1;
    const icon = icons[ev.event_type] || "●";
    const dateStr = [ev.date, ev.time].filter(Boolean).join(" at ");
    return `
      <div class="tl-item">
        <div class="tl-dot ${isLatest ? "latest" : ""}">${icon}</div>
        <div class="tl-body">
          <div class="tl-header">
            <div class="tl-title">${esc(ev.title || ev.event_type || "Event")}</div>
            ${dateStr ? `<div class="tl-date">${esc(dateStr)}</div>` : ""}
          </div>
          <div class="tl-desc">${esc(ev.description || "")}</div>
          <div class="tl-footer">
            ${ev.location ? `<span>📍 ${esc(ev.location)}</span>` : ""}
            ${ev.actor_name ? `<span>👤 ${esc(ev.actor_name)} (${esc(ev.actor_role || "")})</span>` : ""}
            ${ev.shop_code ? `<span>🏪 ${esc(ev.shop_code)}</span>` : ""}
          </div>
        </div>
      </div>
    `;
  }).join("");
}

/* ─── QR Section ──────────────────────────────────────────────────────── */

function renderQR(product, shops, productId) {
  const productName = (product.name || product.crop_name || "").toUpperCase();
  setText("qrProductName", productName);
  setText("qrProductId", product.product_id || product.crop_id || productId || "—");

  if (!shops.length) {
    setText("qrTraceUrl", "QR generated automatically after a shop accepts this product.");
    return;
  }

  const cropId = encodeURIComponent(product.product_id || product.crop_id || productId);
  const shopCode = encodeURIComponent(shops[0].shop_code);

  const imgEl = document.getElementById("qrCodeImg");
  const placeholder = document.getElementById("qrCodePlaceholder");
  const downloadBtn = document.getElementById("qrDownloadBtn");
  const printBtn = document.getElementById("qrPrintBtn");

  const imgSrc = `/api/qr/${cropId}/${shopCode}/image`;
  const downloadSrc = `/api/qr/${cropId}/${shopCode}/download`;
  const printHref = `/qr?crop_id=${cropId}&shop_id=${shopCode}`;

  if (imgEl) {
    imgEl.src = imgSrc;
    imgEl.style.display = "";
    imgEl.onerror = () => {
      imgEl.style.display = "none";
      if (placeholder) placeholder.style.display = "";
    };
  }
  if (placeholder) placeholder.style.display = "none";

  // Show the trace URL text
  setText("qrTraceUrl", `Scan URL: ${window.location.origin}/trace/${product.product_id || product.crop_id || productId}`);

  if (downloadBtn) {
    downloadBtn.href = downloadSrc;
    downloadBtn.style.display = "";
  }
  if (printBtn) {
    printBtn.href = printHref;
    printBtn.style.display = "";
  }
}

/* ─── Utility helpers ─────────────────────────────────────────────────── */

function setText(id, value) {
  const el = document.getElementById(id);
  if (!el) return;
  el.textContent = (value == null || value === "") ? "Not recorded" : String(value);
}

function fVal(value, fallback = "Not recorded") {
  return (value == null || value === "") ? fallback : String(value);
}

function fDate(iso) {
  if (!iso) return "Not recorded";
  try {
    const d = new Date(iso);
    if (isNaN(d.getTime())) return String(iso);
    return d.toLocaleDateString("en-IN", {
      day: "2-digit", month: "short", year: "numeric",
      hour: "2-digit", minute: "2-digit"
    });
  } catch {
    return String(iso);
  }
}

function esc(v) {
  return String(v == null ? "" : v)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}
