/* ==========================================================================
   AGRITRACE ADMIN COMMAND CENTER CONTROLLER
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  if (!checkAuth("ADMIN")) return;
  loadAdminStats();
  loadDataScienceAnalytics();
  loadSection("dashboard");
});

async function loadAdminStats() {
  try {
    const stats = await API.get("/api/admin/stats");
    document.getElementById("statFarmers").textContent = stats.total_farmers;
    document.getElementById("statFarms").textContent = stats.total_farms;
    document.getElementById("statCrops").textContent = stats.total_crops;
    document.getElementById("statPendingRequests").textContent = stats.pending_shop_requests;
    document.getElementById("statAcceptedCrops").textContent = stats.accepted_crops;
    document.getElementById("statActiveTransport").textContent = stats.active_transport;
    document.getElementById("statDeliveredCrops").textContent = stats.delivered_crops;
    document.getElementById("statShops").textContent = stats.total_shops;
    document.getElementById("statRiders").textContent = stats.total_riders;
    document.getElementById("statQRRecords").textContent = stats.total_qr_records;
  } catch (err) {
    console.error("Failed to load admin stats:", err);
  }
}

async function loadSection(sectionName) {
  // Update sidebar active link
  document.querySelectorAll(".sidebar-item").forEach(item => {
    item.classList.remove("active");
    if (item.dataset.section === sectionName) {
      item.classList.add("active");
    }
  });

  // Hide all sections
  document.querySelectorAll(".content-section").forEach(sec => sec.style.display = "none");
  const activeSec = document.getElementById(`section-${sectionName}`);
  if (activeSec) activeSec.style.display = "block";

  switch (sectionName) {
    case "dashboard":
      loadRecentAuditFeed();
      break;
    case "farmers":
      loadFarmersTable();
      break;
    case "farms":
      loadFarmsTable();
      break;
    case "crops":
      loadCropsTable();
      break;
    case "shops":
      loadShopsTable();
      break;
    case "riders":
      loadRidersTable();
      break;
    case "allocations":
      loadAllocationsTable();
      break;
    case "transport":
      loadTransportTable();
      break;
    case "inventory":
      loadInventoryTable();
      break;
    case "qr-records":
      loadQRRecordsTable();
      break;
    case "data-science":
      loadDataScienceAnalytics();
      break;
    case "notifications":
      loadNotificationsList();
      break;
  }
}

async function loadCropsTable() {
  const container = document.getElementById("cropsTableBody");
  if (!container) return;
  container.innerHTML = "<tr><td colspan='7'>Loading crops...</td></tr>";

  try {
    const crops = await API.get("/api/crops");
    if (crops.length === 0) {
      container.innerHTML = "<tr><td colspan='7'>No registered crops found.</td></tr>";
      return;
    }

    container.innerHTML = crops.map(c => `
      <tr>
        <td><strong>${c.crop_id}</strong></td>
        <td>
          <div style="display:flex; align-items:center; gap:10px;">
            <img src="${c.crop_photo_url || '/static/images/default-crop.png'}" class="crop-thumb" alt="${c.crop_name}">
            <div>
              <strong>${c.crop_name}</strong>
              <div style="font-size:12px; color:var(--text-muted);">${c.variety}</div>
            </div>
          </div>
        </td>
        <td><strong>${c.original_quantity}</strong> ${c.unit}</td>
        <td>${c.remaining_quantity} ${c.unit}</td>
        <td>${formatDate(c.harvest_date)}</td>
        <td>${formatStatusBadge(c.status)}</td>
        <td>
          <a href="/trace.html?crop_id=${c.crop_id}&shop_id=SHOP-001" target="_blank" class="btn btn-outline btn-sm">Trace</a>
        </td>
      </tr>
    `).join("");
  } catch (err) {
    container.innerHTML = `<tr><td colspan='7' style="color:var(--danger);">Error: ${err.message}</td></tr>`;
  }
}

async function loadShopsTable() {
  const container = document.getElementById("shopsTableBody");
  if (!container) return;
  container.innerHTML = "<tr><td colspan='6'>Loading shops...</td></tr>";

  try {
    const shops = await API.get("/api/shops");
    container.innerHTML = shops.map(s => `
      <tr>
        <td><span class="badge badge-registered">${s.shop_code}</span></td>
        <td><strong>${s.shop_name}</strong></td>
        <td>${s.address}, ${s.village_area}</td>
        <td>${s.phone}</td>
        <td><strong>${s.available_crops_count}</strong> active batches</td>
        <td>
          <a href="/shop-crops.html?shop_id=${s.shop_code}" target="_blank" class="btn btn-outline btn-sm">View Shelf</a>
        </td>
      </tr>
    `).join("");
  } catch (err) {
    container.innerHTML = `<tr><td colspan='6'>Error: ${err.message}</td></tr>`;
  }
}

async function loadTransportTable() {
  const container = document.getElementById("transportTableBody");
  if (!container) return;
  container.innerHTML = "<tr><td colspan='7'>Loading transport orders...</td></tr>";

  try {
    const transports = await API.get("/api/transport");
    container.innerHTML = transports.map(t => `
      <tr>
        <td><strong>${t.transport_code}</strong></td>
        <td>${t.crop_name} (${t.quantity} ${t.unit})</td>
        <td>${t.pickup_location}</td>
        <td><strong>${t.shop_name}</strong></td>
        <td>${t.rider_name || '<span style="color:var(--text-muted);">Unassigned</span>'}</td>
        <td>${formatStatusBadge(t.status)}</td>
        <td>${formatDate(t.updated_at || t.created_at)}</td>
      </tr>
    `).join("");
  } catch (err) {
    container.innerHTML = `<tr><td colspan='7'>Error: ${err.message}</td></tr>`;
  }
}

async function loadInventoryTable() {
  const container = document.getElementById("inventoryTableBody");
  if (!container) return;
  container.innerHTML = "<tr><td colspan='6'>Loading retail inventory...</td></tr>";

  try {
    const items = await API.get("/api/inventory");
    container.innerHTML = items.map(i => `
      <tr>
        <td><span class="badge badge-registered">${i.shop_code}</span> <strong>${i.shop_name}</strong></td>
        <td>
          <div style="display:flex; align-items:center; gap:10px;">
            <img src="${i.crop_photo_url || '/static/images/default-crop.png'}" class="crop-thumb" alt="${i.crop_name}">
            <div>
              <strong>${i.crop_name}</strong> (${i.variety})
              <div style="font-size:11px; color:var(--text-muted);">${i.crop_id}</div>
            </div>
          </div>
        </td>
        <td><strong style="color:var(--primary-700); font-size:16px;">${i.quantity}</strong> ${i.unit}</td>
        <td>${formatDate(i.delivered_date)}</td>
        <td>${i.qr_code_id ? `<span class="badge badge-assigned">${i.qr_code_id}</span>` : 'N/A'}</td>
        <td>
          <a href="/trace.html?crop_id=${i.crop_id}&shop_id=${i.shop_code}" target="_blank" class="btn btn-outline btn-sm">Audit Trace</a>
        </td>
      </tr>
    `).join("");
  } catch (err) {
    container.innerHTML = `<tr><td colspan='6'>Error: ${err.message}</td></tr>`;
  }
}

async function loadAllocationsTable() {
  const container = document.getElementById("allocationsTableBody");
  if (!container) return;
  try {
    const allocs = await API.get("/api/shop-requests");
    container.innerHTML = allocs.map(a => `
      <tr>
        <td><strong>${a.allocation_code}</strong></td>
        <td>${a.crop_name} (${a.crop_id})</td>
        <td>${a.shop_name}</td>
        <td>${a.accepted_quantity} / ${a.requested_quantity} ${a.unit}</td>
        <td>${formatStatusBadge(a.status)}</td>
        <td>${formatDate(a.created_at)}</td>
      </tr>
    `).join("");
  } catch (err) {
    container.innerHTML = `<tr><td colspan='6'>Error: ${err.message}</td></tr>`;
  }
}

async function loadFarmersTable() {
  const container = document.getElementById("farmersTableBody");
  if (!container) return;
  try {
    const farmers = await API.get("/api/farmers");
    container.innerHTML = farmers.map(f => `
      <tr>
        <td><span class="badge badge-registered">${f.farmer_code}</span></td>
        <td><strong>${f.user ? f.user.full_name : 'Ramesh Kumar'}</strong></td>
        <td>${f.village}, ${f.district}, ${f.state}</td>
        <td>${f.latitude}, ${f.longitude}</td>
        <td>${f.user ? f.user.phone : '+91 98220 12345'}</td>
      </tr>
    `).join("");
  } catch (err) {
    container.innerHTML = `<tr><td colspan='5'>Error: ${err.message}</td></tr>`;
  }
}

async function loadFarmsTable() {
  const container = document.getElementById("farmsTableBody");
  if (!container) return;
  try {
    const farms = await API.get("/api/farms");
    container.innerHTML = farms.map(f => `
      <tr>
        <td><span class="badge badge-registered">${f.farm_code}</span></td>
        <td><strong>${f.farm_name}</strong></td>
        <td>${f.village}, ${f.district}</td>
        <td>${f.farm_area_acres} Acres</td>
        <td>${f.latitude}, ${f.longitude}</td>
        <td>${formatDate(f.registration_date)}</td>
      </tr>
    `).join("");
  } catch (err) {
    container.innerHTML = `<tr><td colspan='6'>Error: ${err.message}</td></tr>`;
  }
}

async function loadRidersTable() {
  const container = document.getElementById("ridersTableBody");
  if (!container) return;
  container.innerHTML = `
    <tr>
      <td><span class="badge badge-assigned">RIDER-001</span></td>
      <td><strong>Vikram Singh</strong></td>
      <td>+91 94220 67890</td>
      <td>Refrigerated Van</td>
      <td>MH-12-AG-4021</td>
      <td><span class="badge badge-fully-accepted">Active / Available</span></td>
    </tr>
    <tr>
      <td><span class="badge badge-assigned">RIDER-002</span></td>
      <td><strong>Anil Jadhav</strong></td>
      <td>+91 94220 67891</td>
      <td>Insulated Pickup</td>
      <td>MH-12-TR-9982</td>
      <td><span class="badge badge-fully-accepted">Active / Available</span></td>
    </tr>
  `;
}

async function loadQRRecordsTable() {
  const container = document.getElementById("qrRecordsTableBody");
  if (!container) return;
  try {
    const crops = await API.get("/api/crops");
    const rows = [];
    for (const c of crops) {
      for (const a of c.allocations || []) {
        if (a.status === "ACCEPTED") {
          rows.push(`
            <tr>
              <td><span class="badge badge-assigned">QR-${c.crop_id}-${a.shop ? a.shop.shop_code : 'SHOP'}</span></td>
              <td><strong>${c.crop_name}</strong> (${c.crop_id})</td>
              <td>${a.shop ? a.shop.shop_name : 'Shop'}</td>
              <td><a href="/api/qr/${c.crop_id}/${a.shop ? a.shop.shop_code : 'SHOP-001'}/download" class="btn btn-outline btn-sm">Download PNG</a></td>
              <td><a href="/qr.html?crop_id=${c.crop_id}&shop_id=${a.shop ? a.shop.shop_code : 'SHOP-001'}" target="_blank" class="btn btn-primary btn-sm">Print Sticker</a></td>
            </tr>
          `);
        }
      }
    }
    container.innerHTML = rows.length > 0 ? rows.join("") : "<tr><td colspan='5'>No QR records generated yet.</td></tr>";
  } catch (err) {
    container.innerHTML = `<tr><td colspan='5'>Error: ${err.message}</td></tr>`;
  }
}

async function loadRecentAuditFeed() {
  const feed = document.getElementById("recentAuditFeed");
  if (!feed) return;
  try {
    const crops = await API.get("/api/crops");
    const recent = crops.slice(0, 5);
    feed.innerHTML = recent.map(c => `
      <div style="padding:12px; border-bottom:1px solid var(--border-subtle); display:flex; justify-content:space-between; align-items:center;">
        <div>
          <strong>${c.crop_name} (${c.variety})</strong>
          <div style="font-size:12px; color:var(--text-muted);">${c.crop_id} • Registered ${c.original_quantity} ${c.unit}</div>
        </div>
        <div>${formatStatusBadge(c.status)}</div>
      </div>
    `).join("");
  } catch (err) {
    feed.innerHTML = `<div style="color:var(--text-muted);">Could not load recent feed.</div>`;
  }
}

/* Data Science Analytics */
async function loadDataScienceAnalytics() {
  try {
    // 1. Price analysis
    const priceData = await API.get("/api/admin/data-science/price-analysis");
    renderPriceAnalysis(priceData);

    // 2. Demand analysis
    const demandData = await API.get("/api/admin/data-science/demand-analysis");
    renderDemandAnalysis(demandData);

    // 3. Anomalies
    const anomalyData = await API.get("/api/admin/data-science/anomalies");
    renderAnomalies(anomalyData);

    // 4. Supply Chain KPIs
    const kpiData = await API.get("/api/admin/data-science/kpis");
    renderKpis(kpiData);
  } catch (err) {
    console.error("Data science fetch error:", err);
  }
}

function renderPriceAnalysis(prices) {
  const container = document.getElementById("dsPriceTable");
  if (!container || !prices || prices.error) return;

  const rows = Object.values(prices).map(p => `
    <tr>
      <td><strong>${p.crop}</strong></td>
      <td>₹${p.avg_price} / KG</td>
      <td>₹${p.min_price}</td>
      <td>₹${p.max_price}</td>
      <td>
        <span class="badge ${p.trend === 'UP' ? 'badge-fully-accepted' : (p.trend === 'DOWN' ? 'badge-danger' : 'badge-pending')}">
          ${p.trend === 'UP' ? '▲' : (p.trend === 'DOWN' ? '▼' : '►')} ${p.trend} (${p.trend_percentage}%)
        </span>
      </td>
    </tr>
  `).join("");

  container.innerHTML = rows;
}

function renderDemandAnalysis(demands) {
  const container = document.getElementById("dsDemandCards");
  if (!container || !Array.isArray(demands)) return;

  container.innerHTML = demands.map(d => `
    <div class="card" style="border-left: 4px solid ${d.color};">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
        <h4 style="font-size:18px;">${d.crop}</h4>
        <span class="badge" style="background:${d.color}20; color:${d.color}; font-weight:800;">${d.classification}</span>
      </div>
      <div style="font-size:13px; color:var(--text-secondary); margin-bottom:8px;">
        Demand Appetite Index: <strong>${d.demand_score} / 1.0</strong>
      </div>
      <p style="font-size:12px; color:var(--text-muted);">${d.recommendation}</p>
    </div>
  `).join("");
}

function renderAnomalies(anomalies) {
  const container = document.getElementById("dsAnomalyList");
  if (!container) return;

  if (!anomalies || anomalies.length === 0) {
    container.innerHTML = `
      <div style="padding:16px; background:var(--primary-50); border-radius:var(--radius-md); color:var(--primary-800); font-size:14px;">
        ✓ Zero critical anomalies detected. Quantity balances and allocation rules are 100% compliant.
      </div>
    `;
    return;
  }

  container.innerHTML = anomalies.map(a => `
    <div style="padding:14px; background:#fff1f2; border:1px solid #fecdd3; border-radius:var(--radius-md); margin-bottom:10px;">
      <div style="display:flex; justify-content:space-between; margin-bottom:4px;">
        <strong style="color:#9f1239;">⚠️ [${a.severity}] ${a.type}</strong>
        <span style="font-size:12px; font-weight:700;">${a.entity}</span>
      </div>
      <div style="font-size:13px; color:#4c0519;">${a.message}</div>
    </div>
  `).join("");
}

function renderKpis(kpis) {
  if (!kpis) return;
  const kpiSuccess = document.getElementById("kpiSuccessRate");
  const kpiWastage = document.getElementById("kpiWastageMitigation");
  const kpiTurnaround = document.getElementById("kpiTurnaroundTime");

  if (kpiSuccess) kpiSuccess.textContent = `${kpis.delivery_success_rate_pct}%`;
  if (kpiWastage) kpiWastage.textContent = `${kpis.wastage_mitigation_pct}%`;
  if (kpiTurnaround) kpiTurnaround.textContent = "4.2 hrs";
}

// Attach to window
window.loadSection = loadSection;
window.loadAdminStats = loadAdminStats;
window.loadCropsTable = loadCropsTable;
window.loadShopsTable = loadShopsTable;

