# Nevo Space

## Start
Needs Python 3.10 or newer.
- Windows: double-click `start.bat`
- macOS / Linux: `sh start.sh`

Open http://localhost:8000, enter the setup code from the server window, and create a password (10+ characters).
Then "Connect a drive" with a path such as `D:\`. Files live in a `NevoSpace` folder inside it.

## Other devices
- Same Wi-Fi: `start.bat --lan`, then open `http://YOUR-PC-IP:8000`. This is plain HTTP, so use trusted networks only.
- Private remote access (recommended): install Tailscale on both devices, then run `tailscale serve 8000`.
- Public internet: finish setup and test first, then run `tailscale funnel 8000` as administrator.
  Funnel has bandwidth limits. Turn it off with `tailscale funnel reset`.

## Good to know
- Use NTFS or exFAT drives. FAT32 cannot hold files over 4 GB.
- The PC must stay on and awake.
- This is one owner per installation. Public drives are view and download only.
- No folders yet. Files are not encrypted on disk. Keep backups of anything important.
- Interrupted downloads resume if your browser or download manager supports it.
- Forgot your password? Stop the server and delete `database.db` (files are kept; reconnect drives).
