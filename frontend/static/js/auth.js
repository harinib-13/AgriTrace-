/* ==========================================================================
   AGRITRACE AUTHENTICATION & SESSION MANAGER
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  const loginForm = document.getElementById("loginForm");
  if (loginForm) {
    loginForm.addEventListener("submit", handleLoginSubmit);
  }

  // Populate user badge in dashboard headers if present
  setupDashboardNavbar();
});

async function handleLoginSubmit(e) {
  e.preventDefault();
  const emailInput = document.getElementById("email");
  const passwordInput = document.getElementById("password");
  const submitBtn = document.getElementById("loginBtn");

  const email = emailInput.value.trim();
  const password = passwordInput.value.trim();

  if (!email || !password) {
    showToast("Please enter email and password.", "error");
    return;
  }

  submitBtn.disabled = true;
  submitBtn.innerHTML = "Authenticating...";

  try {
    const res = await API.post("/api/auth/login", { email, password });
    API.setToken(res.access_token);
    
    // Parse JWT token payload to extract profile_code and other claims
    let profileCode = null;
    try {
      const payloadBase64 = res.access_token.split(".")[1];
      const payload = JSON.parse(atob(payloadBase64));
      profileCode = payload.profile_code || null;
    } catch (e) {
      console.warn("Could not parse JWT token payload:", e);
    }

    const userData = {
      ...res.user,
      shop_code: profileCode,
      farmer_code: profileCode,
      rider_code: profileCode,
      profile_code: profileCode
    };
    API.setUser(userData);

    showToast(`Welcome back, ${res.user.full_name}!`, "success");

    // Role-based redirection
    setTimeout(() => {
      redirectByRole(res.user.role);
    }, 600);
  } catch (err) {
    showToast(err.message || "Invalid credentials. Please try again.", "error");
    submitBtn.disabled = false;
    submitBtn.innerHTML = "Sign In";
  }
}

function redirectByRole(role) {
  switch (role) {
    case "ADMIN":
      window.location.href = "/admin.html";
      break;
    case "FARMER":
      window.location.href = "/farmer.html";
      break;
    case "SHOP_MANAGER":
      window.location.href = "/shop.html";
      break;
    case "RIDER":
      window.location.href = "/rider.html";
      break;
    default:
      window.location.href = "/";
  }
}

function fillCredentials(email, password) {
  const emailInput = document.getElementById("email");
  const passwordInput = document.getElementById("password");
  if (emailInput && passwordInput) {
    emailInput.value = email;
    passwordInput.value = password;
  }
}

function logout() {
  API.clearToken();
  showToast("Logged out successfully.", "success");
  setTimeout(() => {
    window.location.href = "/login.html";
  }, 400);
}

function setupDashboardNavbar() {
  const user = API.getUser();
  const userNameEl = document.getElementById("dashboardUserName");
  const userRoleEl = document.getElementById("dashboardUserRole");
  const userAvatarEl = document.getElementById("dashboardUserAvatar");

  if (user && userNameEl) {
    userNameEl.textContent = user.full_name;
    if (userRoleEl) userRoleEl.textContent = user.role.replace("_", " ");
    if (userAvatarEl) {
      userAvatarEl.textContent = user.full_name.charAt(0).toUpperCase();
    }
  }
}

function checkAuth(requiredRole = null) {
  const token = API.getToken();
  const user = API.getUser();

  if (!token || !user) {
    window.location.href = "/login.html";
    return false;
  }

  if (requiredRole && user.role !== requiredRole && user.role !== "ADMIN") {
    showToast(`Access denied for ${user.role}.`, "error");
    redirectByRole(user.role);
    return false;
  }

  return true;
}
