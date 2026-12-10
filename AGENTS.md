# Nevo Space: guide for AI assistants

This file is for an AI assistant (Claude Code, Codex, Cursor and similar) that has been given a copy of this repository and asked to set it up, run it, share it online with Tailscale, or change it. Follow it in order. Read the whole file before running anything.

The human owner's guides are `README.md` (explanations) and `COMMANDS.md` (every command with comments for Windows, WSL, Linux and macOS). This file adds the decisions, the checks, and the rules an assistant must follow.

## 1. What this project is

Nevo Space is a self-hosted personal cloud for **one owner**. A small Python (FastAPI) web server runs on the owner's computer and stores uploaded files in a folder called `NevoSpace` on a drive the owner connects. The owner reaches it from a browser, locally at `http://localhost:8000` or from anywhere through Tailscale.

- Chunked and resumable uploads (files and whole folders), resumable downloads, folders, search, delete, a Connect a device dialog with link and QR code, multiple drives, per-drive private or public setting.
- Password and optional two-step sign-in (TOTP). Lockout, security headers, activity log.
- Windows: also built into `NevoSpace.exe` (GitHub Actions workflow `build-windows-app`).
- Default port: `8000`. Listens on `127.0.0.1` only unless `--lan` is used.
- Account data is one SQLite file, `database.db`.

## 2. Rules you must follow

1. **Never read out, print into logs, commit, upload or share `database.db`.** It holds the password hash and the two-step secret. It is in `.gitignore`. Check `git status` before every commit.
2. **Never choose or store the owner's password yourself.** The owner creates it in the browser using the setup code. If the owner asks you to type a password for them, do not put it on a command line or in a file.
3. **Ask before making anything public.** Do not run `tailscale funnel`, do not mark a drive **Public**, and do not use `--lan` or `--share funnel` without the owner's clear yes in this conversation. Explain first what becomes reachable by whom (section 8).
4. **Do not weaken security** (lockout, host checks, `X-Nevo` header check, two-step sign-in, path checks) to make something work. If a check blocks you, find the cause.
5. **Tell the owner before** using `sudo`, administrator PowerShell, formatting or mounting drives, editing `/etc/fstab`, or installing software. Never format or delete anything on a drive.
6. **Do not connect the folder that contains the app** as a drive. The server refuses it on purpose.
7. Some steps need the human: signing in to Tailscale in a browser, approving a Tailscale link, creating the password, scanning or typing the two-step key, plugging in a USB drive. Stop and ask for these. Do not pretend they are done.
8. Report honestly what you verified and what you did not. Linux and macOS support has been tested only by running the server and the automated tests on Linux. Native Windows (the `.exe`, `start.bat`), WSL USB mounting and Tailscale were verified by the owner on one Windows laptop, not by automated tests.

## 3. Step 0: find out the situation

Run these and then ask the owner what you cannot detect.

```bash
# Linux, macOS, WSL
uname -s                          # Linux or Darwin
grep -qi microsoft /proc/version 2>/dev/null && echo "WSL" || echo "not WSL"
python3 --version                 # needs 3.10 or newer
git --version
command -v tailscale || echo "tailscale not installed"
```

```powershell
# Windows PowerShell
$PSVersionTable.PSVersion
python --version                  # needs 3.10 or newer (only for running from source)
git --version
Get-Command tailscale -ErrorAction SilentlyContinue
```

Decide the case:

| Case | Situation | Use |
|---|---|---|
| A | Native Windows | The Windows app `NevoSpace.exe` (preferred) or `start.bat` |
| B | Windows, owner wants it inside WSL | `sh start.sh` in WSL; Tailscale installed on **Windows** |
| C | Linux | `sh start.sh` |
| D | macOS | `sh start.sh` |

Questions to ask the owner (only the ones you cannot answer yourself):

1. Which system, and which drive or folder should hold the files (for example `D:\` or `/media/me/disk`)?
2. Local use only, private remote access (only the owner's own devices), or public (anyone with the address, still behind the sign-in page)?
3. Should it start automatically when the computer starts?

If the answer to 2 is not "public", prefer **private** (`tailscale serve`).

## 4. Common to all cases

1. Python 3.10 or newer (not needed for the Windows `.exe`).
2. The drive must use NTFS, exFAT or a Linux file system. FAT32 cannot hold files over 4 GB.
3. The computer must stay on, awake and online for the site to work. Nothing is stored anywhere else.
4. Starting the server blocks the terminal. Run it in the background and keep its output, because the **setup code** is printed there.

## 5. Case A: native Windows

### A1. Windows app (preferred)

The `.exe` is not in the repository. It is built by GitHub Actions.

1. Tell the owner: GitHub repository, **Actions > build-windows-app > Run workflow**, wait for the green tick, download the artifact **NevoSpace-Windows**, unzip it to get `NevoSpace.exe`. Or push a tag (`git tag v1.0 && git push origin v1.0`) to get it under **Releases**.
2. Put it in its own folder, for example `C:\NevoSpaceApp`:

```powershell
New-Item -ItemType Directory -Force C:\NevoSpaceApp | Out-Null
Expand-Archive "$env:USERPROFILE\Downloads\NevoSpace-Windows.zip" -DestinationPath C:\NevoSpaceApp -Force
cd C:\NevoSpaceApp
dir                                # NevoSpace.exe must be listed
```

3. First start (owner interaction needed):

```powershell
.\NevoSpace.exe                    # opens http://localhost:8000, prints the setup code in the window
```

Windows SmartScreen may say "Windows protected your PC" because the program is not code-signed: **More info > Run anyway**. `database.db` is created next to the `.exe`.

4. Owner: enter the setup code, create a password, click **Connect a drive**, enter `D:\`, then **Security** and turn on two-step sign-in.
5. Desktop icon and start with Windows. `--install` only creates the shortcut and exits, it does not start the app:

```powershell
.\NevoSpace.exe --install --autostart            # add --share funnel or --share serve to also share
```

### A2. From source (alternative)

```powershell
git clone https://github.com/neminorniel24-droid/Nevo-Space.git
cd Nevo-Space
.\start.bat                        # creates venv, installs libraries, opens the browser, restarts on crash
```

## 6. Case B: Windows with WSL

The server runs in WSL. The owner's drive is a Windows drive. Tailscale is installed on **Windows**, not in WSL.

```bash
# inside WSL (Ubuntu)
sudo apt update && sudo apt install -y git python3 python3-venv
cd ~ && git clone https://github.com/neminorniel24-droid/Nevo-Space.git && cd Nevo-Space
```

### B1. Connect the USB drive to WSL (critical)

WSL often does not mount a USB drive. If it is not mounted, `/mnt/d` is only a folder on WSL's own virtual disk (about 1 TB) and uploads would go there, not to the drive. The server detects a `/mnt/<letter>` path that is not a real mount and refuses it, but verify anyway. Tell the owner before running `sudo` commands.

```bash
sudo mkdir -p /mnt/d
sudo mount -t drvfs D: /mnt/d -o uid=$(id -u),gid=$(id -g)
df -h /mnt/d                       # CHECK: size must match the drive (for example 58G), not about 1000G
```

Optional, so the mount returns after restarts (ask first, edits `/etc/fstab`):

```bash
grep -q '^D: /mnt/d ' /etc/fstab || echo "D: /mnt/d drvfs defaults,uid=$(id -u),gid=$(id -g),nofail 0 0" | sudo tee -a /etc/fstab
```

Before unplugging: stop the server, run `sudo umount /mnt/d`, then eject in Windows.

### B2. Start

Follow section 7 (`sh start.sh`). The owner connects the drive as `/mnt/d` in the web page (a pasted `D:\folder` is converted automatically).

### B3. One-click launchers on Windows (optional)

`start-wsl.bat` connects the drive and starts Nevo Space in WSL. It has three settings at the top (`WSLUSER`, `WSLDIR`, `DRIVE`) that must match the owner's setup. `install-shortcut.bat` puts a logo icon on the desktop for it (answer **W**). Both are run from Windows File Explorer, for example at `\\wsl$\Ubuntu\home\<user>\Nevo-Space`.

Never run a `.exe` from a WSL terminal. It does not work that way.

## 7. Cases C and D, and the start step for WSL: run the server

```bash
cd Nevo-Space                                      # the project folder
nohup sh start.sh > nevo.log 2>&1 &                # first run creates venv and installs libraries (internet needed)
sleep 20
grep -E "NEVO SPACE|Setup code|startup complete" nevo.log
```

Expected output includes `Application startup complete.` and, only while no password exists yet, a line `Setup code  ->  <16 hex characters>`. Show the setup code to the owner. Do not store it. It changes on every start until a password exists.

Verify it answers:

```bash
curl -s http://127.0.0.1:8000/api/state
# before the owner sets a password:  {"setup":true,"signedIn":false,"twoStep":false}
```

Delete `nevo.log` after setup, because it contains the setup code.

If the port is busy ("address already in use"): `pkill -f "python main.py"` or use `--port 9000` (then the address is `http://localhost:9000`).

Owner steps in the browser at `http://localhost:8000`:

1. Enter the setup code and create a password (10 or more characters).
2. **Connect a drive**: name, the full path of an existing folder (for example `/media/me/disk`, `/Volumes/Disk`, `/mnt/d`), leave **Public** off.
3. **Security**: turn on two-step sign-in (type the setup key into an authenticator app, then enter the 6-digit code).

On Linux with systemd the server can start at boot. See `COMMANDS.md` section 4.3 for the service file, and ask the owner first.

## 8. Tailscale: remote access

Do this only after sections 5 to 7 work locally and two-step sign-in is on.

### 8.1 What the choices mean

| Choice | Command | Who can open the address |
|---|---|---|
| Private | `tailscale serve --bg 8000` | Only devices signed in to the owner's Tailscale account |
| Public | `tailscale funnel --bg 8000` | Anyone on the internet. They see the sign-in page. They can also see and download files of any drive marked **Public** |

Only one mode is active at a time: turning one on replaces the other. A **Private** drive always needs the owner's sign-in, even over a public address. The free Tailscale plan is for non-commercial use, and Funnel has bandwidth limits.

### 8.2 Install and sign in (owner interaction needed)

| System | Install | Sign in |
|---|---|---|
| Windows (also for WSL) | Installer from https://tailscale.com/download/windows or `winget install Tailscale.Tailscale` | Tailscale icon near the clock, **Log in** |
| Linux | `curl -fsSL https://tailscale.com/install.sh \| sh` | `sudo tailscale up`, owner opens the printed link |
| macOS | https://tailscale.com/download/mac. For the CLI: Settings > CLI integration > Install Now | Menu bar icon, log in |

Check:

```bash
tailscale status                   # must list this computer, not "Logged out"
```

### 8.3 Turn sharing on

Windows needs **PowerShell as administrator** for the commands below (the Windows app's `--share` option runs the same commands and may fail without it). Linux needs `sudo`. macOS does not.

```bash
tailscale serve --bg 8000          # PRIVATE   (Linux: sudo tailscale ...)
tailscale funnel --bg 8000         # PUBLIC, only after the owner says yes
```

If Tailscale prints a link saying HTTPS or Funnel is not enabled, ask the owner to open it and approve, then run the command again.

Check what is active and read the address (looks like `https://computer.network-name.ts.net`):

```bash
tailscale serve status
tailscale funnel status
```

macOS: Funnel support differs between Tailscale's Mac variants. See https://tailscale.com/docs/concepts/macos-variants if the command is refused.

Turn off:

```bash
tailscale serve reset
tailscale funnel reset
```

### 8.4 Test (owner interaction needed)

- Private: owner installs Tailscale on a phone, signs in with the same account, opens the address.
- Public: owner uses a phone with Wi-Fi **and** Tailscale off, opens the address. A new address can take a few minutes to start working.
- In both cases: sign in, upload a small file, download it. Then open **Security > Recent activity** and check that the sign-in shows the phone's address, not `127.0.0.1`. If it shows `127.0.0.1`, stop and tell the owner, because the lockout would not tell visitors apart.

### 8.5 Keep it up (ask first)

Windows: `powercfg /change standby-timeout-ac 0` and lid action "do nothing" (`powercfg /setacvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 0` then `powercfg /setactive SCHEME_CURRENT`). The Windows app can start with Windows via `--install --autostart`. WSL: see `COMMANDS.md` section 3.5. Linux: systemd service. macOS: `caffeinate -s sh start.sh`.

## 9. Done when

Do not say the setup is finished until each applies, or you have said which ones are not verified:

- [ ] The server runs and `GET /api/state` answers on the chosen port.
- [ ] The owner created the password and turned on two-step sign-in.
- [ ] A drive is connected and shows the **real** disk size (for WSL: not about 1000 GB) and is **Private** unless the owner chose otherwise.
- [ ] An upload and a download of a small file work, and the file is visible on the drive in its `NevoSpace` folder.
- [ ] `tailscale status` shows the computer signed in.
- [ ] `serve status` or `funnel status` shows the intended mode and address, and the owner opened it from another device.
- [ ] **Security > Recent activity** shows the other device's address.
- [ ] `git status` shows no `database.db`, no `venv/`, no log file with a setup code.

## 10. Known problems and fixes

| Symptom | Cause and fix |
|---|---|
| `.\NevoSpace.exe` "command not found" in a WSL window | Wrong terminal. Use Windows PowerShell |
| Windows "protected your PC" | App is not code-signed. **More info > Run anyway**, only for a file built from the owner's own repository |
| Drive shows about 1007 GB in WSL | WSL virtual disk, drive not mounted. Section 6, B1 |
| Drive shows **Offline** | Not plugged in or not mounted, or its `NevoSpace/.nevo_drive` file is missing |
| "That location holds the Nevo Space app itself" | The owner picked the app's own folder. Choose another |
| `--install` finished but nothing started | By design. Start from the new desktop icon |
| Tailscale sharing failed | Windows: run the command once in administrator PowerShell. Linux: `sudo`, or `sudo tailscale operator --user=$USER` |
| Address still private after enabling funnel | Check `tailscale funnel status`. Only one mode is active |
| "This address is not allowed" (HTTP 400) | The host name is not on the allow list. Set `NEVO_HOSTS=files.example.com`. `.ts.net` names and IP addresses are already allowed |
| "Too many wrong attempts" | 5 wrong attempts from one address block it for 15 minutes. Restarting the server clears it |
| Two-step codes rejected | Phone or computer clock is wrong. Set automatic time |
| Large upload fails near 4 GB | FAT32 drive. Copy the files off and reformat as exFAT (erases the drive, owner must agree) |
| Forgot password, lost phone | Stop the server, then `venv/bin/python main.py --reset-password` (Windows source: `venv\Scripts\python.exe`, app: `.\NevoSpace.exe --reset-password`). It prompts for a new password interactively, so the owner types it |
| All write requests answer 403 | Missing header `X-Nevo: 1`. The web page sends it. Custom clients must too |

## 11. Working on the code

```text
main.py          server: sign-in, drives, uploads, downloads, command-line options
security.py      password hashing, TOTP, lockout, host checks, WSL mount check
launcher.py      logo banner, browser, Tailscale sharing, Windows shortcuts
static/          web interface (index.html, script.js, style.css), logo, fonts, nevo.ico
tests/           automated tests (pytest)
.github/workflows/tests.yml          tests on Windows and Linux
.github/workflows/build-windows.yml  builds NevoSpace.exe
```

Run the tests before and after a change:

```bash
venv/bin/pip install -r requirements-dev.txt
venv/bin/python -m pytest -q       # Windows: venv\Scripts\python.exe -m pytest -q
```

Rules for changes:

- Keep the server dependency list small (`requirements.txt` pins versions).
- Any new endpoint that changes state must require the owner session and the `X-Nevo: 1` header. Add a test.
- Treat file names as hostile. Use `clean_name`, never follow symlinks, never serve `.nevo_drive` or the `.nevo_tmp` folder. Paths from the browser go through `locate()` (existing items) or `upload_parts()` and `ensure_dir()` (uploads), never straight into `Path`.
- Upload code must stay resumable: a chunk is accepted only at the exact saved offset.
- Update `README.md` and `COMMANDS.md` when behaviour or options change. No emoji in documentation.
- If you add an option to `main.py`, document it in `README.md` (Configuration) and `COMMANDS.md` (section 8).
- Frontend theme: black and lightning yellow with a foil texture, fonts Unbounded and Manrope bundled in `static/`. Keep it that way unless the owner asks.

## 12. Command-line options

| Option | Effect |
|---|---|
| `--port N` | Port (default 8000) |
| `--lan` | Listen on the local network too (plain HTTP, trusted networks only) |
| `--share funnel` or `--share serve` | Run the matching Tailscale command after starting |
| `--open` / `--no-browser` | Open or do not open the browser (the Windows app opens it by default) |
| `--install` | Windows: create a desktop icon with the logo, then exit |
| `--autostart` | Windows: create a start-with-Windows shortcut, then exit |
| `--reset-password` | Interactive: new password, two-step off, all sessions ended |

Environment: `NEVO_DB` (database path), `NEVO_HOSTS` (extra allowed host names, comma separated).
