/* ==========================================================================
   AGRITRACE SHOP MANAGER CONTROLLER
   ========================================================================== */

let currentAllocationToAccept = null;
let currentShopCode = null;

async function getShopCode() {
  if (currentShopCode) return currentShopCode;
  const user = API.getUser();
  if (user && user.shop_code) {
    currentShopCode = user.shop_code;
    return currentShopCode;
  }
  // Try extracting from JWT token
  try {
    const token = API.getToken();
    if (token) {
      const payload = JSON.parse(atob(token.split(".")[1]));
      if (payload.profile_code) {
        currentShopCode = payload.profile_code;
        return currentShopCode;
      }
    }
  } catch (e) {
    console.warn("Could not decode token for shop_code:", e);
  }
  // Fallback to /api/auth/me
  try {
    const me = await API.get("/api/auth/me");
    if (me && me.shop_code) {
      currentShopCode = me.shop_code;
      return currentShopCode;
    }
  } catch (e) {
    console.warn("Could not fetch /api/auth/me:", e);
  }
  return "SHOP-001";
}

document.addEventListener("DOMContentLoaded", async () => {
  if (!checkAuth("SHOP_MANAGER")) return;
  await getShopCode();
  loadShopStats();
  loadCropRequests();
  loadInventory();
  loadTransportFeed();
  loadQRList();
  setupAcceptModal();
});

async function loadShopStats() {
  try {
    const shopCode = await getShopCode();

    const requests = await API.get("/api/shop-requests");
    const inventory = await API.get(`/api/inventory/shop/${shopCode}`);
    const transports = await API.get("/api/transport");

    const pendingReqs = requests.filter(r => r.status === "PENDING").length;
    const acceptedReqs = requests.filter(r => r.status === "ACCEPTED").length;
    const activeTransport = transports.filter(t => t.shop_code === shopCode && t.status !== "DELIVERED").length;
    const delivered = transports.filter(t => t.shop_code === shopCode && t.status === "DELIVERED").length;

    let totalStockKg = 0;
    inventory.forEach(i => totalStockKg += i.quantity);

    document.getElementById("shopStatPending").textContent = pendingReqs;
    document.getElementById("shopStatAccepted").textContent = acceptedReqs;
    document.getElementById("shopStatActiveTransport").textContent = activeTransport;
    document.getElementById("shopStatDelivered").textContent = delivered;
    document.getElementById("shopStatStockKg").textContent = `${Math.round(totalStockKg)} KG`;
  } catch (err) {
    console.error("Shop stats error:", err);
  }
}

async function loadCropRequests() {
  const containers = [
    document.getElementById("shopRequestsTable"),
    document.getElementById("shopRequestsTable2")
  ].filter(Boolean);
  if (containers.length === 0) return;

  containers.forEach(c => c.innerHTML = "<tr><td colspan='7'>Loading incoming crop requests...</td></tr>");

  try {
    const requests = await API.get("/api/shop-requests");
    if (requests.length === 0) {
      containers.forEach(c => c.innerHTML = "<tr><td colspan='7'>No pending crop requisitions.</td></tr>");
      return;
    }

    const html = requests.map(r => `
      <tr>
        <td><strong>${r.crop_id}</strong></td>
        <td>
          <div style="display:flex; align-items:center; gap:10px;">
            <img src="${r.crop_photo_url || '/static/images/default-crop.png'}" class="crop-thumb" alt="${r.crop_name}">
            <div>
              <strong>${r.crop_name}</strong>
              <div style="font-size:12px; color:var(--text-muted);">${r.variety}</div>
            </div>
          </div>
        </td>
        <td><strong>${r.remaining_quantity}</strong> ${r.unit} available <span style="font-size:11px; color:var(--text-muted);">(Total: ${r.original_quantity})</span></td>
        <td>${r.farmer_name} <br><span style="font-size:11px; color:var(--text-muted);">${r.location}</span></td>
        <td>${formatStatusBadge(r.status)}</td>
        <td>${r.accepted_quantity > 0 ? `<strong>${r.accepted_quantity} ${r.unit}</strong>` : '-'}</td>
        <td>
          ${r.status === 'PENDING' ? `
            <div style="display:flex; gap:6px;">
              <button class="btn btn-primary btn-sm" onclick="openAcceptModal(${r.id}, '${r.crop_name}', ${r.remaining_quantity}, '${r.unit}')">Accept Qty</button>
              <button class="btn btn-outline btn-sm" onclick="rejectRequest(${r.id})">Reject</button>
            </div>
          ` : `
            <span style="font-size:12px; color:var(--text-muted);">Resolved</span>
          `}
        </td>
      </tr>
    `).join("");

    containers.forEach(c => c.innerHTML = html);
  } catch (err) {
    containers.forEach(c => c.innerHTML = `<tr><td colspan='7' style="color:var(--danger);">Error: ${err.message}</td></tr>`);
  }
}

async function loadInventory() {
  const containers = [
    document.getElementById("shopInventoryTable"),
    document.getElementById("shopInventoryTable2")
  ].filter(Boolean);
  if (containers.length === 0) return;

  const shopCode = await getShopCode();

  try {
    const items = await API.get(`/api/inventory/shop/${shopCode}`);
    if (items.length === 0) {
      containers.forEach(c => c.innerHTML = "<tr><td colspan='6'>No produce in active retail stock yet. Delivered orders will appear here automatically.</td></tr>");
      return;
    }

    const html = items.map(i => `
      <tr>
        <td>
          <div style="display:flex; align-items:center; gap:10px;">
            <img src="${i.crop_photo_url || '/static/images/default-crop.png'}" class="crop-thumb" alt="${i.crop_name}">
            <div>
              <strong>${i.crop_name}</strong> (${i.variety})
              <div style="font-size:12px; color:var(--text-muted);">${i.crop_id}</div>
            </div>
          </div>
        </td>
        <td><strong style="font-size:16px; color:var(--primary-700);">${i.quantity}</strong> ${i.unit}</td>
        <td>${formatDate(i.delivered_date)}</td>
        <td>${i.qr_code_id ? `<span class="badge badge-assigned">${i.qr_code_id}</span>` : 'Generated'}</td>
        <td>
          <a href="/qr.html?crop_id=${i.crop_id}&shop_id=${shopCode}" target="_blank" class="btn btn-primary btn-sm">Print Sticker</a>
          <a href="/trace.html?crop_id=${i.crop_id}&shop_id=${shopCode}" target="_blank" class="btn btn-outline btn-sm">Audit Trace</a>
        </td>
      </tr>
    `).join("");

    containers.forEach(c => c.innerHTML = html);
  } catch (err) {
    containers.forEach(c => c.innerHTML = `<tr><td colspan='6' style="color:var(--danger);">Error: ${err.message}</td></tr>`);
  }
}

async function loadTransportFeed() {
  const container = document.getElementById("shopTransportTable");
  if (!container) return;
  const shopCode = await getShopCode();

  try {
    const transports = await API.get("/api/transport");
    const shopTransports = transports.filter(t => t.shop_code === shopCode);

    if (shopTransports.length === 0) {
      container.innerHTML = "<tr><td colspan='6'>No active delivery consignments.</td></tr>";
      return;
    }

    container.innerHTML = shopTransports.map(t => `
      <tr>
        <td><strong>${t.transport_code}</strong></td>
        <td>${t.crop_name} (${t.quantity} ${t.unit})</td>
        <td>${t.rider_name || '<span style="color:var(--text-muted);">Assigning courier...</span>'}</td>
        <td>${t.pickup_location}</td>
        <td>${formatStatusBadge(t.status)}</td>
        <td>${formatDate(t.updated_at || t.created_at)}</td>
      </tr>
    `).join("");
  } catch (err) {
    container.innerHTML = `<tr><td colspan='6' style="color:var(--danger);">Error: ${err.message}</td></tr>`;
  }
}

async function loadQRList() {
  const container = document.getElementById("shopQRGrid");
  if (!container) return;
  const shopCode = await getShopCode();

  try {
    const items = await API.get(`/api/inventory/shop/${shopCode}`);
    container.innerHTML = items.map(i => `
      <div class="card" style="text-align:center;">
        <img src="/api/qr/${i.crop_id}/${shopCode}/image" style="width:160px; height:160px; margin:0 auto 12px; border:1px solid #ddd; padding:8px; border-radius:8px;">
        <h4 style="font-size:16px;">${i.crop_name} (${i.quantity} ${i.unit})</h4>
        <div style="font-size:12px; color:var(--text-muted); margin-bottom:12px;">${i.crop_id} • ${shopCode}</div>
        <div style="display:flex; justify-content:center; gap:8px;">
          <a href="/api/qr/${i.crop_id}/${shopCode}/download" class="btn btn-outline btn-sm">Download</a>
          <a href="/qr.html?crop_id=${i.crop_id}&shop_id=${shopCode}" target="_blank" class="btn btn-primary btn-sm">Print</a>
        </div>
      </div>
    `).join("");
  } catch (err) {
    console.error("QR load error:", err);
  }
}

function setupAcceptModal() {
  const form = document.getElementById("acceptCropForm");
  if (!form) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!currentAllocationToAccept) return;

    const qty = parseFloat(document.getElementById("acceptQuantityInput").value);
    const btn = document.getElementById("confirmAcceptBtn");

    if (isNaN(qty) || qty <= 0) {
      showToast("Please enter a valid acceptance quantity.", "error");
      return;
    }

    btn.disabled = true;
    btn.textContent = "Processing...";

    try {
      const res = await API.post(`/api/shop-requests/${currentAllocationToAccept.id}/accept`, {
        accepted_quantity: qty
      });

      showToast(`Accepted ${qty} ${currentAllocationToAccept.unit} of ${currentAllocationToAccept.cropName}! Transport order created.`, "success");
      closeModal("acceptModal");
      btn.disabled = false;
      btn.textContent = "Confirm Acceptance";

      // Reload
      loadShopStats();
      loadCropRequests();
      loadTransportFeed();
    } catch (err) {
      showToast(err.message || "Failed to accept crop request.", "error");
      btn.disabled = false;
      btn.textContent = "Confirm Acceptance";
    }
  });
}

function openAcceptModal(allocId, cropName, remainingQty, unit) {
  currentAllocationToAccept = { id: allocId, cropName, remainingQty, unit };
  document.getElementById("acceptModalCropName").textContent = cropName;
  document.getElementById("acceptModalMaxQty").textContent = `${remainingQty} ${unit}`;
  const input = document.getElementById("acceptQuantityInput");
  input.value = remainingQty;
  input.max = remainingQty;
  openModal("acceptModal");
}

async function rejectRequest(allocId) {
  if (!confirm("Are you sure you want to decline this crop allocation?")) return;
  try {
    await API.post(`/api/shop-requests/${allocId}/reject`, {
      rejection_reason: "Retail shelf capacity reached"
    });
    showToast("Request declined.", "success");
    loadCropRequests();
    loadShopStats();
  } catch (err) {
    showToast(err.message || "Action failed.", "error");
  }
}

function loadSection(sectionName) {
  document.querySelectorAll(".sidebar-item").forEach(item => {
    item.classList.remove("active");
    if (item.dataset.section === sectionName) item.classList.add("active");
  });

  document.querySelectorAll(".content-section").forEach(sec => sec.style.display = "none");
  const activeSec = document.getElementById(`section-${sectionName}`);
  if (activeSec) activeSec.style.display = "block";
}

function openModal(id) {
  const m = document.getElementById(id);
  if (m) {
    m.classList.add("active");
    m.style.display = "flex";
  }
}

function closeModal(id) {
  const m = document.getElementById(id);
  if (m) {
    m.classList.remove("active");
    m.style.display = "none";
  }
}

// Attach to window
window.openModal = openModal;
window.closeModal = closeModal;
window.openAcceptModal = openAcceptModal;
window.rejectRequest = rejectRequest;
window.loadSection = loadSection;
window.loadCropRequests = loadCropRequests;
window.loadInventory = loadInventory;

