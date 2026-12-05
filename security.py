"""Passwords, two-step codes, lockout and request checks."""
import base64, hashlib, hmac, ipaddress, os, secrets, struct, time

WINDOW, PER_CLIENT, EVERYONE = 15 * 60, 5, 100
_failures: list[tuple[float, str]] = []


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    return salt + ":" + hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()


def check_password(password: str, saved: str) -> bool:
    return hmac.compare_digest(hash_password(password, saved.split(":")[0]), saved)


def new_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode()


def totp(secret: str, counter: int) -> str:
    mac = hmac.new(base64.b32decode(secret), struct.pack(">Q", counter), hashlib.sha1).digest()
    start = mac[-1] & 15
    return f"{(struct.unpack('>I', mac[start:start + 4])[0] & 0x7fffffff) % 1_000_000:06d}"


def match_totp(secret: str, code: str, last_used: int) -> int | None:
    """Return the time step the code belongs to. Each code works only once."""
    now = int(time.time() // 30)
    for counter in (now - 1, now, now + 1):
        if counter > last_used and hmac.compare_digest(totp(secret, counter).encode(), code.strip().encode()):
            return counter
    return None


def client_group(address: str) -> str:
    """One IPv6 user controls a whole /64, so count it as one client."""
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return address
    if ip.version == 6 and not ip.is_loopback:
        return str(ipaddress.ip_network(f"{ip}/64", strict=False))
    return str(ip)


def locked(client: str, local: bool = False) -> bool:
    """The all-clients limit never applies at the computer itself, so outsiders cannot shut you out there."""
    cutoff = time.time() - WINDOW
    _failures[:] = [f for f in _failures if f[0] > cutoff]
    return (not local and len(_failures) >= EVERYONE) or sum(f[1] == client for f in _failures) >= PER_CLIENT


def failed(client: str) -> None:
    _failures.append((time.time(), client))


def succeeded(client: str) -> None:
    _failures[:] = [f for f in _failures if f[1] != client]


def host_allowed(header: str) -> bool:
    """Block DNS rebinding: only local names, IP addresses, Tailscale names and NEVO_HOSTS."""
    host = header.strip().lower()
    host = host[1:].split("]")[0] if host.startswith("[") else host.split(":")[0]
    extra = [h.strip().lower() for h in os.environ.get("NEVO_HOSTS", "").split(",") if h.strip()]
    if host == "localhost" or host.endswith(".ts.net") or host in extra:
        return True
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def unmounted_wsl_path(path: str, release: str | None = None, ismount=os.path.ismount) -> bool:
    """True for /mnt/d/... in WSL when D: is not really mounted there."""
    release = release if release is not None else (os.uname().release if hasattr(os, "uname") else "")
    parts = path.split("/")
    if "microsoft" not in release.lower() or len(parts) < 3 or parts[1] != "mnt" or len(parts[2]) != 1:
        return False
    return not ismount("/mnt/" + parts[2])
