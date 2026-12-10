import uvicorn
import os
import sys
import socket

# Reconfigure stdout for UTF-8 compatibility on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Ensure current directory is on PYTHONPATH
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)


def get_lan_ip() -> str:
    """Detect the local network IP address for LAN access (phone scanning)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def find_available_port(preferred_port=8000):
    """Check if preferred port is available, otherwise find next open port."""
    for port in [preferred_port, 8080, 8001, 8002]:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("0.0.0.0", port))
                return port
            except OSError:
                continue
    return preferred_port


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    active_port = find_available_port(port)
    os.environ["PORT"] = str(active_port)

    lan_ip = get_lan_ip()

    # Auto-set AGRITRACE_BASE_URL if not already configured
    # This is used by the QR generator to embed the correct scan URL
    if not os.environ.get("AGRITRACE_BASE_URL"):
        os.environ["AGRITRACE_BASE_URL"] = f"http://{lan_ip}:{active_port}"

    base_url = os.environ["AGRITRACE_BASE_URL"].rstrip("/")

    print("=" * 70)
    print("  AGRITRACE -- Farm -> Shop -> Customer Supply Chain")
    print("=" * 70)
    print(f"  Laptop access:        http://localhost:{active_port}")
    print(f"  LAN IP (for phone):   http://{lan_ip}:{active_port}")
    print(f"  QR codes point to:    {base_url}")
    print()
    print(f"  Login page:           http://localhost:{active_port}/login")
    print(f"  Admin dashboard:      http://localhost:{active_port}/admin")
    print(f"  Farmer dashboard:     http://localhost:{active_port}/farmer")
    print(f"  Public trace portal:  http://localhost:{active_port}/public-trace")
    print(f"  API docs:             http://localhost:{active_port}/docs")
    print("=" * 70)
    print()
    print("  PHONE SCANNING INSTRUCTIONS:")
    print(f"  1. Connect phone to the SAME Wi-Fi network as this laptop.")
    print(f"  2. Scan a QR code — it will open: {base_url}/trace/CROP-YYYY-####")
    print(f"  3. The complete product journey will be shown.")
    print()
    print("  WINDOWS FIREWALL (if phone cannot connect):")
    print("  Run in PowerShell as Administrator:")
    print(f"    netsh advfirewall firewall add rule name=\"AgriTrace\" dir=in action=allow protocol=TCP localport={active_port}")
    print("=" * 70)

    # Bind on 0.0.0.0 so both laptop (localhost) and phone (LAN IP) can reach the server
    uvicorn.run("backend.main:app", host="0.0.0.0", port=active_port, reload=True)
