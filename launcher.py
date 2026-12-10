"""Console banner, browser, Tailscale sharing and Windows shortcuts for the one-click app."""
import json, os, shutil, subprocess, sys, threading, webbrowser
from pathlib import Path

YELLOW, RESET = "\033[93m", "\033[0m"
LOGO = r"""
         .-~~~-.
     .- (       ) -.
    (     NEVO       )====.=.
     '-.  SPACE  .-'
         '~~~~~'
     Your cloud. Your key.
"""


def banner():
    os.system("")                       # lets the Windows console show colours
    print(YELLOW + LOGO + RESET)


def tailscale_path():
    for candidate in (shutil.which("tailscale"), r"C:\Program Files\Tailscale\tailscale.exe",
                      "/Applications/Tailscale.app/Contents/MacOS/Tailscale"):
        if candidate and Path(candidate).is_file():
            return candidate
    return None


def share(mode, port):
    """Run 'tailscale serve|funnel --bg PORT' and show the address Tailscale reports."""
    exe = tailscale_path()
    if not exe:
        print("  Sharing: Tailscale was not found. Install it from https://tailscale.com/download and sign in.\n")
        return
    print(f"  Sharing: turning on Tailscale {mode} ...")
    try:
        done = subprocess.run([exe, mode, "--bg", str(port)], timeout=180)
        if done.returncode:
            hint = ("Run this once in PowerShell as administrator: tailscale " + mode + " --bg " + str(port)
                    if os.name == "nt" else "On Linux, try: sudo tailscale operator --user=$USER")
            print(f"  Sharing failed. Is Tailscale signed in? {hint}\n")
            return
        subprocess.run([exe, mode, "status"], timeout=30)
        print()
    except (OSError, subprocess.TimeoutExpired):
        print("  Sharing could not be turned on. Run the Tailscale command yourself.\n")


def after_start(port, open_browser, mode):
    if open_browser:
        threading.Timer(2.5, webbrowser.open, args=(f"http://localhost:{port}",)).start()
    if mode:
        threading.Thread(target=share, args=(mode, port), daemon=True).start()


def shortcuts(desktop, startup, arguments):
    """Create Nevo Space shortcuts (with the app's icon) on Windows."""
    if os.name != "nt":
        raise SystemExit("Shortcuts can only be made on Windows.")
    target = sys.executable if getattr(sys, "frozen", False) else str(Path(__file__).resolve().parent / "start.bat")
    quote = lambda text: text.replace("'", "''")
    script = ["$s = New-Object -ComObject WScript.Shell"]
    for flag, folder, style in ((desktop, "Desktop", 1), (startup, "Startup", 7)):
        if flag:
            script.append(
                f"$l = $s.CreateShortcut((Join-Path ([Environment]::GetFolderPath('{folder}')) 'Nevo Space.lnk'));"
                f"$l.TargetPath = '{quote(target)}'; $l.Arguments = '{quote(arguments)}';"
                f"$l.WorkingDirectory = '{quote(str(Path(target).parent))}'; $l.IconLocation = '{quote(target)},0';"
                f"$l.WindowStyle = {style}; $l.Save(); Write-Host 'Created {folder} shortcut'")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", "; ".join(script)], check=True)


def tailscale_info():
    """Ask Tailscale for this computer's address and whether sharing is public, private or off."""
    info, exe = {"name": None, "mode": "unknown"}, tailscale_path()
    if not exe:
        return info
    quiet = {"capture_output": True, "text": True, "timeout": 6}
    if os.name == "nt":
        quiet["creationflags"] = 0x08000000        # no console window flash
    try:
        status = subprocess.run([exe, "status", "--json"], **quiet)
        name = ((json.loads(status.stdout or "{}").get("Self") or {}).get("DNSName") or "").rstrip(".")
        info["name"] = name or None
        sharing = subprocess.run([exe, "serve", "status", "--json"], **quiet)
        if sharing.returncode == 0:
            config = json.loads(sharing.stdout or "{}")
            funnel, web = config.get("AllowFunnel") or {}, config.get("Web") or {}
            info["mode"] = "public" if any(funnel.values()) else "private" if web else "off"
    except (OSError, ValueError, subprocess.TimeoutExpired):
        pass
    return info
