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
- Forgot your password or lost your phone? Stop the server and run `python main.py --reset-password` with the venv Python.

## Security
- Turn on two-step sign-in under **Security**.
- 5 wrong attempts from one address lock it for 15 minutes. Restarting the server clears locks.
- Sessions end after 12 idle hours or 7 days.
- Use your own domain name? Start with the environment variable `NEVO_HOSTS=files.example.com`.
- Not covered: files are not encrypted on disk, there is no virus scanning, and there has been no professional audit.
- Anyone with access to the computer or drive can read the files. Keep the system updated.

## Tests
`pip install -r requirements-dev.txt` then `python -m pytest -q`
