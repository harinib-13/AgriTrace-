/* ==========================================================================
   AGRITRACE RIDER / TRANSPORT DISPATCH CONTROLLER
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  if (!checkAuth("RIDER")) return;
  loadRiderStats();
  loadAvailableBroadcasts();
  loadMyAssignedDeliveries();
});

async function loadRiderStats() {
  try {
    const broadcasts = await API.get("/api/transport?available_only=true");
    const myDeliveries = await API.get("/api/transport");

    const active = myDeliveries.filter(d => d.status !== "DELIVERED").length;
    const completed = myDeliveries.filter(d => d.status === "DELIVERED").length;

    document.getElementById("riderStatAvailable").textContent = broadcasts.length;
    document.getElementById("riderStatActive").textContent = active;
    document.getElementById("riderStatCompleted").textContent = completed;
  } catch (err) {
    console.error("Rider stats error:", err);
  }
}

async function loadAvailableBroadcasts() {
  const container = document.getElementById("availableBroadcastsList");
  if (!container) return;
  container.innerHTML = "<p>Scanning for regional pickup broadcasts...</p>";

  try {
    const broadcasts = await API.get("/api/transport?available_only=true");
    if (broadcasts.length === 0) {
      container.innerHTML = `
        <div style="padding:24px; text-align:center; background:#ffffff; border-radius:var(--radius-lg); border:1px solid var(--border-subtle); color:var(--text-muted);">
          No open pickup broadcasts right now. Check back as new crops are accepted by regional shops!
        </div>
      `;
      return;
    }

    container.innerHTML = broadcasts.map(b => `
      <div class="card" style="margin-bottom:18px; border-left:4px solid var(--primary-600);">
        <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:12px;">
          <div>
            <span class="badge badge-pending">OPEN BROADCAST</span>
            <h3 style="font-size:20px; margin-top:4px;">${b.crop_name} (${b.quantity} ${b.unit})</h3>
            <div style="font-size:12px; color:var(--text-muted);">${b.transport_code} • Batch ${b.crop_id}</div>
          </div>
          <button class="btn btn-primary" onclick="acceptTransportOrder(${b.id})">
            Accept Dispatch (First Rider Wins)
          </button>
        </div>

        <div style="display:grid; grid-template-columns: 1fr 1fr; gap:16px; font-size:13px; background:var(--bg-page); padding:14px; border-radius:var(--radius-md);">
          <div>
            <strong>📍 Pickup (Farm):</strong><br>
            ${b.pickup_location}<br>
            <span style="color:var(--text-muted);">Farmer: ${b.farmer_name} (${b.farmer_phone})</span>
          </div>
          <div>
            <strong>🏁 Destination (Shop):</strong><br>
            ${b.destination_location}<br>
            <span style="color:var(--text-muted);">${b.shop_name} (${b.shop_phone})</span>
          </div>
        </div>
      </div>
    `).join("");
  } catch (err) {
    container.innerHTML = `<p style="color:var(--danger);">Error: ${err.message}</p>`;
  }
}

async function loadMyAssignedDeliveries() {
  const container = document.getElementById("myDeliveriesList");
  if (!container) return;
  container.innerHTML = "<p>Loading assigned deliveries...</p>";

  try {
    const deliveries = await API.get("/api/transport");
    if (deliveries.length === 0) {
      container.innerHTML = `
        <div style="padding:24px; text-align:center; background:#ffffff; border-radius:var(--radius-lg); border:1px solid var(--border-subtle); color:var(--text-muted);">
          You have no active or historical deliveries. Claim open requests from the broadcast panel above.
        </div>
      `;
      return;
    }

    container.innerHTML = deliveries.map(d => `
      <div class="card" style="margin-bottom:20px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px;">
          <div>
            <h3 style="font-size:18px;">${d.crop_name} (${d.quantity} ${d.unit})</h3>
            <div style="font-size:12px; color:var(--text-muted);">${d.transport_code} • ${d.shop_name}</div>
          </div>
          <div>${formatStatusBadge(d.status)}</div>
        </div>

        <div style="font-size:13px; margin-bottom:16px; color:var(--text-secondary);">
          <div><strong>From:</strong> ${d.pickup_location} (Farmer: ${d.farmer_name}, ${d.farmer_phone})</div>
          <div><strong>To:</strong> ${d.destination_location} (${d.shop_name}, ${d.shop_phone})</div>
        </div>

        ${d.status !== "DELIVERED" ? `
          <div style="padding-top:14px; border-top:1px solid var(--border-subtle); display:flex; gap:10px; flex-wrap:wrap; align-items:center;">
            <span style="font-size:12px; font-weight:700; color:var(--text-muted);">UPDATE CHECKPOINT:</span>
            ${d.status === "ASSIGNED" ? `
              <button class="btn btn-primary btn-sm" onclick="updateStatus(${d.id}, 'PICKED_UP', '${d.pickup_location}')">Mark Picked Up</button>
            ` : ''}
            ${d.status === "PICKED_UP" ? `
              <button class="btn btn-secondary btn-sm" onclick="updateStatus(${d.id}, 'IN_TRANSIT', 'Corridor Express Way')">Mark In Transit</button>
            ` : ''}
            ${d.status === "IN_TRANSIT" ? `
              <button class="btn btn-outline btn-sm" onclick="updateStatus(${d.id}, 'NEAR_SHOP', '${d.shop_name} Perimeter')">Mark Near Shop</button>
            ` : ''}
            ${d.status === "NEAR_SHOP" || d.status === "IN_TRANSIT" || d.status === "PICKED_UP" ? `
              <button class="btn btn-success btn-sm" onclick="updateStatus(${d.id}, 'DELIVERED', '${d.destination_location}')">✓ Mark Delivered & Stock Shop</button>
            ` : ''}
          </div>
        ` : `
          <div style="font-size:13px; color:var(--success); font-weight:700;">
            ✓ Successfully delivered to store shelves. Added to retail inventory.
          </div>
        `}
      </div>
    `).join("");
  } catch (err) {
    container.innerHTML = `<p style="color:var(--danger);">Error: ${err.message}</p>`;
  }
}

async function acceptTransportOrder(transportId) {
  try {
    const res = await API.post(`/api/transport/${transportId}/accept`);
    showToast(res.message, "success");
    loadRiderStats();
    loadAvailableBroadcasts();
    loadMyAssignedDeliveries();
  } catch (err) {
    // Critical First-Rider-Wins feedback
    showToast(err.message, "error");
    loadAvailableBroadcasts();
  }
}

async function updateStatus(transportId, status, locationName) {
  try {
    const res = await API.post(`/api/transport/${transportId}/status`, {
      status: status,
      location_name: locationName,
      notes: `Status checkpoint confirmed: ${status.replace('_', ' ')}`
    });

    showToast(`Status updated to ${status}! ${res.inventory_updated ? 'Shop inventory updated.' : ''}`, "success");
    loadRiderStats();
    loadMyAssignedDeliveries();
  } catch (err) {
    showToast(err.message, "error");
  }
}

// Attach to window
window.acceptTransportOrder = acceptTransportOrder;
window.updateStatus = updateStatus;
window.loadAvailableBroadcasts = loadAvailableBroadcasts;
window.loadMyAssignedDeliveries = loadMyAssignedDeliveries;

