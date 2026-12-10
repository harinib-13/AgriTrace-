/* ==========================================================================
   AGRITRACE FARMER PORTAL CONTROLLER
   ========================================================================== */

let uploadedCropPhotoUrl = null;

document.addEventListener("DOMContentLoaded", () => {
  if (!checkAuth("FARMER")) return;
  loadFarmerStats();
  loadFarmerCrops();
  loadFarmsDropdown();
  setupEventListeners();
  loadSection("dashboard");
});

function setupEventListeners() {
  const cropForm = document.getElementById("registerCropForm");
  if (cropForm) {
    cropForm.addEventListener("submit", handleCropRegistration);
  }

  const farmForm = document.getElementById("registerFarmForm");
  if (farmForm) {
    farmForm.addEventListener("submit", handleFarmRegistration);
  }

  const photoInput = document.getElementById("cropPhotoInput");
  if (photoInput) {
    photoInput.addEventListener("change", handlePhotoUpload);
  }
}

async function loadFarmerStats() {
  try {
    const crops = await API.get("/api/crops");
    let totalRegistered = 0;
    let acceptedQty = 0;
    let remainingQty = 0;
    let deliveredCount = 0;
    let pendingRequestsCount = 0;

    crops.forEach(c => {
      totalRegistered += c.original_quantity;
      remainingQty += c.remaining_quantity;
      if (c.status === "DELIVERED") deliveredCount++;

      (c.allocations || []).forEach(a => {
        if (a.status === "ACCEPTED") acceptedQty += a.accepted_quantity;
        if (a.status === "PENDING") pendingRequestsCount++;
      });
    });

    document.getElementById("farmerStatRegisteredCrops").textContent = crops.length;
    document.getElementById("farmerStatPendingRequests").textContent = pendingRequestsCount;
    document.getElementById("farmerStatAcceptedQty").textContent = `${Math.round(acceptedQty)} KG`;
    document.getElementById("farmerStatRemainingQty").textContent = `${Math.round(remainingQty)} KG`;
    document.getElementById("farmerStatDeliveredCount").textContent = deliveredCount;
  } catch (err) {
    console.error("Farmer stats error:", err);
  }
}

async function loadFarmerCrops() {
  const cropContainers = [
    document.getElementById("farmerCropsTable"),
    document.getElementById("farmerCropsTable2")
  ].filter(Boolean);

  const shopReqContainer = document.getElementById("farmerShopRequestsTable");

  cropContainers.forEach(c => c.innerHTML = "<tr><td colspan='7'>Loading registered crops...</td></tr>");
  if (shopReqContainer) {
    shopReqContainer.innerHTML = "<tr><td colspan='7'>Loading shop allocations...</td></tr>";
  }

  try {
    const crops = await API.get("/api/crops");
    if (crops.length === 0) {
      cropContainers.forEach(c => c.innerHTML = "<tr><td colspan='7'>No registered crops yet. Click 'Register New Crop' to begin.</td></tr>");
      if (shopReqContainer) {
        shopReqContainer.innerHTML = "<tr><td colspan='7'>No crop requests found. Register a crop to initiate allocations.</td></tr>";
      }
      return;
    }

    const cropsHtml = crops.map(c => `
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
          <a href="/trace.html?crop_id=${c.crop_id}&shop_id=SHOP-001" target="_blank" class="btn btn-outline btn-sm">Audit Trace</a>
        </td>
      </tr>
    `).join("");

    cropContainers.forEach(c => c.innerHTML = cropsHtml);

    // Populate Shop Requests / Allocations table
    if (shopReqContainer) {
      const allAllocations = [];
      crops.forEach(c => {
        (c.allocations || []).forEach(a => {
          allAllocations.push({
            crop_id: c.crop_id,
            crop_name: c.crop_name,
            crop_photo_url: c.crop_photo_url,
            variety: c.variety,
            unit: c.unit,
            shop_code: a.shop_code || (a.shop && a.shop.shop_code) || `Shop #${a.shop_id}`,
            shop_name: (a.shop && a.shop.shop_name) || a.shop_code || `Shop #${a.shop_id}`,
            requested_quantity: a.requested_quantity,
            accepted_quantity: a.accepted_quantity,
            status: a.status
          });
        });
      });

      if (allAllocations.length === 0) {
        shopReqContainer.innerHTML = "<tr><td colspan='7'>No shop allocations active yet.</td></tr>";
      } else {
        shopReqContainer.innerHTML = allAllocations.map(a => `
          <tr>
            <td><strong>${a.crop_id}</strong></td>
            <td>
              <div style="display:flex; align-items:center; gap:10px;">
                <img src="${a.crop_photo_url || '/static/images/default-crop.png'}" class="crop-thumb" alt="${a.crop_name}">
                <div>
                  <strong>${a.crop_name}</strong>
                  <div style="font-size:12px; color:var(--text-muted);">${a.variety}</div>
                </div>
              </div>
            </td>
            <td><strong>${a.shop_name}</strong> <span style="font-size:11px; color:var(--text-muted);">(${a.shop_code})</span></td>
            <td>${a.requested_quantity} ${a.unit}</td>
            <td>${a.accepted_quantity > 0 ? `<strong style="color:var(--success);">${a.accepted_quantity} ${a.unit}</strong>` : '-'}</td>
            <td>${formatStatusBadge(a.status)}</td>
            <td>
              <a href="/trace.html?crop_id=${a.crop_id}&shop_id=${a.shop_code}" target="_blank" class="btn btn-outline btn-sm">Audit Trace</a>
            </td>
          </tr>
        `).join("");
      }
    }
  } catch (err) {
    cropContainers.forEach(c => c.innerHTML = `<tr><td colspan='7' style="color:var(--danger);">Error: ${err.message}</td></tr>`);
    if (shopReqContainer) {
      shopReqContainer.innerHTML = `<tr><td colspan='7' style="color:var(--danger);">Error: ${err.message}</td></tr>`;
    }
  }
}

async function loadFarmsDropdown() {
  const select = document.getElementById("cropFarmSelect");
  if (!select) return;

  try {
    const farms = await API.get("/api/farms");
    select.innerHTML = farms.map(f => `
      <option value="${f.id}">${f.farm_name} (${f.village}, ${f.district}) - ${f.farm_area_acres} Acres</option>
    `).join("");
  } catch (err) {
    console.error("Failed to load farms:", err);
  }
}

async function handlePhotoUpload(e) {
  const file = e.target.files[0];
  if (!file) return;

  const preview = document.getElementById("photoPreview");
  const uploadMsg = document.getElementById("photoUploadMsg");

  uploadMsg.textContent = "Uploading image...";

  try {
    const res = await API.upload("/api/crops/upload-photo", file);
    uploadedCropPhotoUrl = res.photo_url;
    preview.src = res.photo_url;
    preview.style.display = "block";
    uploadMsg.textContent = "✓ Image uploaded successfully";
    uploadMsg.style.color = "var(--success)";
  } catch (err) {
    uploadMsg.textContent = `Upload failed: ${err.message}`;
    uploadMsg.style.color = "var(--danger)";
  }
}

async function handleCropRegistration(e) {
  e.preventDefault();
  const cropName = document.getElementById("cropName").value.trim();
  const variety = document.getElementById("cropVariety").value.trim();
  const quantity = parseFloat(document.getElementById("cropQuantity").value);
  const unit = document.getElementById("cropUnit").value;
  const farmId = parseInt(document.getElementById("cropFarmSelect").value);
  const harvestDate = document.getElementById("cropHarvestDate").value;
  const btn = document.getElementById("submitCropBtn");

  if (!cropName || !variety || isNaN(quantity) || quantity <= 0) {
    showToast("Please complete all required fields with valid quantities.", "error");
    return;
  }

  btn.disabled = true;
  btn.textContent = "Registering Crop...";

  try {
    const payload = {
      crop_name: cropName,
      variety: variety,
      quantity: quantity,
      unit: unit,
      farm_id: farmId,
      harvest_date: new Date(harvestDate || Date.now()).toISOString(),
      crop_photo_url: uploadedCropPhotoUrl
    };

    const newCrop = await API.post("/api/crops", payload);
    showToast(`Batch ${newCrop.crop_id} registered and broadcasted to nearest shops!`, "success");

    // Close modal
    closeModal("registerCropModal");
    // Reload lists
    loadFarmerStats();
    loadFarmerCrops();
    btn.disabled = false;
    btn.textContent = "Register Crop & Broadcast to Shops";
  } catch (err) {
    showToast(err.message || "Failed to register crop.", "error");
    btn.disabled = false;
    btn.textContent = "Register Crop & Broadcast to Shops";
  }
}

async function handleFarmRegistration(e) {
  e.preventDefault();
  const farmName = document.getElementById("newFarmName").value.trim();
  const village = document.getElementById("newFarmVillage").value.trim();
  const district = document.getElementById("newFarmDistrict").value.trim();
  const state = document.getElementById("newFarmState").value.trim();
  const acres = parseFloat(document.getElementById("newFarmAcres").value) || 2.5;
  const lat = parseFloat(document.getElementById("newFarmLat").value) || 18.5204;
  const lon = parseFloat(document.getElementById("newFarmLon").value) || 73.8567;

  try {
    await API.post("/api/farms", {
      farm_name: farmName,
      village: village,
      district: district,
      state: state,
      farm_area_acres: acres,
      latitude: lat,
      longitude: lon
    });

    showToast("New farm successfully registered!", "success");
    closeModal("registerFarmModal");
    loadFarmsDropdown();
  } catch (err) {
    showToast(err.message || "Failed to register farm.", "error");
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

// Attach to window for onclick handlers
window.openModal = openModal;
window.closeModal = closeModal;
window.loadSection = loadSection;
window.handleCropRegistration = handleCropRegistration;
window.handleFarmRegistration = handleFarmRegistration;
window.loadFarmerCrops = loadFarmerCrops;

