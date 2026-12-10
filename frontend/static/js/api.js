/* ==========================================================================
   AGRITRACE API & UTILITY ENGINE
   ========================================================================== */

const API_BASE = ""; // Relative to origin

const API = {
  getToken() {
    return localStorage.getItem("agritrace_token") || sessionStorage.getItem("agritrace_token");
  },

  setToken(token, remember = true) {
    if (remember) {
      localStorage.setItem("agritrace_token", token);
    } else {
      sessionStorage.setItem("agritrace_token", token);
    }
  },

  clearToken() {
    localStorage.removeItem("agritrace_token");
    sessionStorage.removeItem("agritrace_token");
    localStorage.removeItem("agritrace_user");
  },

  getUser() {
    try {
      const u = localStorage.getItem("agritrace_user");
      return u ? JSON.parse(u) : null;
    } catch {
      return null;
    }
  },

  setUser(user) {
    localStorage.setItem("agritrace_user", JSON.stringify(user));
  },

  async request(endpoint, options = {}) {
    const url = `${API_BASE}${endpoint}`;
    const headers = options.headers || {};

    const token = this.getToken();
    if (token && !headers["Authorization"]) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }

    try {
      const response = await fetch(url, { ...options, headers });
      const contentType = response.headers.get("content-type");

      let data;
      if (contentType && contentType.includes("application/json")) {
        data = await response.json();
      } else {
        data = await response.text();
      }

      if (!response.ok) {
        const errorMsg = (data && data.detail) || response.statusText || "Request failed";
        throw new Error(errorMsg);
      }

      return data;
    } catch (err) {
      console.error(`API Error on [${options.method || "GET"}] ${url}:`, err);
      throw err;
    }
  },

  get(endpoint) {
    return this.request(endpoint, { method: "GET" });
  },

  post(endpoint, body) {
    return this.request(endpoint, {
      method: "POST",
      body: body instanceof FormData ? body : JSON.stringify(body)
    });
  },

  put(endpoint, body) {
    return this.request(endpoint, {
      method: "PUT",
      body: body instanceof FormData ? body : JSON.stringify(body)
    });
  },

  upload(endpoint, file) {
    const formData = new FormData();
    formData.append("file", file);
    return this.request(endpoint, {
      method: "POST",
      body: formData
    });
  }
};

// UI Notifications (Toasts)
function showToast(message, type = "success") {
  let container = document.querySelector(".toast-container");
  if (!container) {
    container = document.createElement("div");
    container.className = "toast-container";
    document.body.appendChild(container);
  }

  const toast = document.createElement("div");
  toast.className = `toast toast-${type}`;
  toast.innerHTML = `
    <span>${type === "success" ? "✓" : "⚠️"}</span>
    <div>${message}</div>
  `;

  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = "0";
    toast.style.transform = "translateX(100%)";
    toast.style.transition = "all 0.3s ease";
    setTimeout(() => toast.remove(), 300);
  }, 4000);
}

// Formatters
function formatDate(isoString) {
  if (!isoString) return "N/A";
  const date = new Date(isoString);
  return date.toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit"
  });
}

function formatStatusBadge(status) {
  const map = {
    REGISTERED: ["badge-registered", "Registered"],
    PENDING_SHOP: ["badge-pending", "Pending Shop"],
    PARTIALLY_ACCEPTED: ["badge-partially-accepted", "Partially Accepted"],
    FULLY_ACCEPTED: ["badge-fully-accepted", "Fully Accepted"],
    TRANSPORT_REQUESTED: ["badge-pending", "Transport Requested"],
    ASSIGNED: ["badge-assigned", "Rider Assigned"],
    RIDER_ASSIGNED: ["badge-assigned", "Rider Assigned"],
    PICKED_UP: ["badge-in-transit", "Picked Up"],
    IN_TRANSIT: ["badge-in-transit", "In Transit"],
    NEAR_SHOP: ["badge-near-shop", "Near Shop"],
    DELIVERED: ["badge-delivered", "Delivered"],
    ACCEPTED: ["badge-fully-accepted", "Accepted"],
    REJECTED: ["badge-danger", "Rejected"]
  };
  const [cls, label] = map[status] || ["badge-registered", status];
  return `<span class="badge ${cls}">${label}</span>`;
}
