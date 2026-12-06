<p align="center"><img src="docs/banner.svg" alt="Nevo Space. Your cloud. Your key." width="100%"></p>

Nevo Space turns a computer and its drives into a personal cloud. You open it in a web browser, sign in, and upload or download your files. The files stay on your own disk. There is no subscription and no third-party storage.

## Contents

- [Walkthrough](#walkthrough)
- [Features](#features)
- [How it works](#how-it-works)
- [Requirements](#requirements)
- [Installation](#installation)
- [First-time setup](#first-time-setup)
- [Using Nevo Space](#using-nevo-space)
- [Access from other devices](#access-from-other-devices)
- [Keep it running](#keep-it-running)
- [Launcher and desktop shortcut](#launcher-and-desktop-shortcut)
- [One-click Windows app](#one-click-windows-app-with-the-logo)
- [Security](#security)
- [Configuration](#configuration)
- [Updating and backing up](#updating-and-backing-up)
- [Troubleshooting](#troubleshooting)
- [API reference](#api-reference)
- [Project structure and tests](#project-structure-and-tests)
- [Limitations](#limitations)
- [Credits](#credits)

## Walkthrough

<p align="center"><img src="docs/demo.gif" alt="Animated walkthrough: create a password, connect a drive, upload, search and open the security panel" width="900"></p>

## Features

| Feature | What it does |
|---|---|
| Large file uploads | Files are sent in 8 MB pieces, so one dropped request does not restart the whole file |
| Resume | Pause, retry after a connection problem, or choose the same file again after closing the page |
| Resumable downloads | The server supports partial (range) requests, used by browsers and download managers that can resume |
| Multiple drives | Connect several disks or folders and see used and free space |
| Private and public drives | Private drives need your sign-in. Public drives can be viewed and downloaded by anyone who can reach the site |
| Search and delete | Find files by name and remove the ones you no longer need |
| Two-step sign-in | Time-based codes from an authenticator app |
| Activity log | Recent sign-ins, failed attempts, uploads, deletions and drive changes |
| Works on phones | The layout adapts to small screens |

## How it works

<p align="center"><img src="docs/how-it-works.svg" alt="A browser connects through a Tailscale tunnel to your PC, which reads your drive" width="100%"></p>

1. Nevo Space is a small web server (Python and FastAPI) running on your computer.
2. By default it listens only on that computer, at `http://localhost:8000`.
3. When you want access from elsewhere, Tailscale carries the connection to it over HTTPS.
4. Uploaded files are saved as ordinary files in a `NevoSpace` folder on the drive you connected.

Your computer must be switched on, awake, online and running Nevo Space. If it is not, the site is unavailable.

<p align="center"><img src="docs/upload.svg" alt="An upload is interrupted and then resumes from the last saved piece" width="100%"></p>

## Requirements

- Python 3.10 or newer
- A modern web browser
- Internet access for the first start, to install the Python libraries
- A drive formatted as NTFS, exFAT or a Linux file system. FAT32 cannot hold files over 4 GB
- Optional: a free [Tailscale](https://tailscale.com/download) account for access from other devices. Its free plan is for non-commercial use

## Installation

Download this repository with **Code > Download ZIP** and extract it, or clone it:

```bash
git clone https://github.com/neminorniel24-droid/Nevo-Space.git
cd Nevo-Space
```

### Windows

Install [Python](https://www.python.org/downloads/) and select **Add python.exe to PATH**. Then double-click `start.bat`.

### Linux and macOS

```bash
sh start.sh
```

On Ubuntu or Debian, including WSL, install the virtual environment package first:

```bash
sudo apt update && sudo apt install -y python3-venv
```

### Windows with WSL and a USB drive

WSL may not connect a USB drive by itself. For drive `D:`:

```bash
sudo mount -t drvfs D: /mnt/d -o uid=$(id -u),gid=$(id -g)
df -h /mnt/d
```

The size shown must match the drive in File Explorer. Then run `sh start.sh`.

## First-time setup

1. Open `http://localhost:8000`.
2. Copy the **setup code** from the server window.
3. Create a password of at least 10 characters. Use one you do not use elsewhere.
4. Open **Connect a drive**, give it a name and enter the full path of an existing folder or drive.

| System | Example path |
|---|---|
| Windows | `D:\` or `D:\personal` |
| WSL | `/mnt/d` (a pasted `D:\personal` is converted automatically) |
| Linux | `/media/yourname/disk` |
| macOS | `/Volumes/disk` |

5. Open **Security** and turn on two-step sign-in. Add the setup key to your authenticator app as a time-based account, then enter the 6-digit code.

## Using Nevo Space

**Upload.** Drop files on the upload area or click it. Each file shows its progress and speed, with Pause and Cancel buttons.

**Resume.** If the page was closed or the computer restarted, choose the same file again on the same drive. The upload continues from the saved position.

**Duplicate names.** Existing files are never overwritten. A second `photo.jpg` is saved as `photo (1).jpg`.

**Download and delete.** Use the buttons on each file. Deletion is permanent and asks for confirmation.

**Public and private.** Use **Make public** or **Make private** on the drive. Making a drive public exposes every file on it to anyone who can reach your site.

**Disconnect.** Removes the drive from Nevo Space. Your files remain on the disk.

## Access from other devices

This section takes you from a working local Nevo Space to opening it from another device. Follow the steps in order, and use the commands for the system on the computer that **runs** Nevo Space.

<p align="center"><img src="docs/tailscale-flow.svg" alt="Six steps: install, sign in, start Nevo Space, secure it, share, test" width="100%"></p>

```mermaid
flowchart TD
    A[Install Tailscale on the server computer] --> B[Sign in]
    B --> C[Start Nevo Space and open localhost:8000]
    C --> D[Set a password, turn on two-step sign-in]
    D --> E{Who needs access?}
    E -->|Only my own devices| F[tailscale serve]
    E -->|Anyone with the address| G[tailscale funnel]
    F --> H[Install Tailscale on each of those devices]
    G --> I[No app needed on visiting devices]
    H --> J[Open the ts.net address and sign in]
    I --> J
```

### Step 1. Install Tailscale

<details open>
<summary><b>Windows</b> (also use this if Nevo Space runs in WSL)</summary>

1. Download the installer from [tailscale.com/download/windows](https://tailscale.com/download/windows).
2. Run it and finish the installation.
3. Install Tailscale on Windows itself. You do not need to install it inside WSL.

</details>

<details>
<summary><b>Linux</b></summary>

```bash
curl -fsSL https://tailscale.com/install.sh | sh
```

See the [Linux installation guide](https://tailscale.com/docs/install/linux) for manual methods.

</details>

<details>
<summary><b>macOS</b></summary>

1. Install Tailscale using the [macOS installation guide](https://tailscale.com/docs/install/mac). Tailscale recommends the Standalone version. Do not install two versions on the same Mac.
2. Make the `tailscale` command available:
   - Standalone version (macOS 13 or later): open Tailscale **Settings**, find the CLI integration section, choose **Show me how**, then **Install Now**.
   - App Store version: run this in Terminal.

```bash
alias tailscale="/Applications/Tailscale.app/Contents/MacOS/Tailscale"
```

For public access on a Mac, read the note under Step 5 first.

</details>

### Step 2. Sign in

| System | What to do |
|---|---|
| Windows | Click the Tailscale icon near the clock and choose **Log in** |
| Linux | Run `sudo tailscale up`, then open the link it prints |
| macOS | Click the Tailscale icon in the menu bar and log in |

### Step 3. Start Nevo Space

| System | Command, run inside the project folder |
|---|---|
| Windows | Double-click `start.bat` |
| Windows with WSL | `sh start.sh` in the WSL terminal, after mounting a USB drive |
| Linux and macOS | `sh start.sh` |

Leave that window open and check that `http://localhost:8000` opens on the same computer.

### Step 4. Secure it

1. Create your password using the setup code.
2. Open **Security** and turn on two-step sign-in.
3. Keep drives **Private** unless you intend everyone to see their files.

### Step 5. Share it

Choose **one** of the two modes.

**Private: only devices on your Tailscale network**

| System | Where to type | Command |
|---|---|---|
| Windows | PowerShell, **Run as administrator** | `tailscale serve --bg 8000` |
| Linux | Terminal | `sudo tailscale serve --bg 8000` |
| macOS | Terminal | `tailscale serve --bg 8000` |

**Public: anyone with the address**

| System | Where to type | Command |
|---|---|---|
| Windows | PowerShell, **Run as administrator** | `tailscale funnel --bg 8000` |
| Linux | Terminal | `sudo tailscale funnel --bg 8000` |
| macOS | Terminal | `tailscale funnel --bg 8000` |

The first time, Tailscale may print a link asking you to enable HTTPS or Funnel. Open it, approve, and run the command again.

**Note for macOS:** Funnel support differs between the Mac versions, and Tailscale's documentation is not fully consistent about it. If the command is refused, see [Tailscale Funnel](https://tailscale.com/docs/features/tailscale-funnel) and [macOS versions](https://tailscale.com/docs/concepts/macos-variants). The command-line `tailscaled` version supports Funnel.

Your address is printed on screen and looks like `https://computer-name.your-network.ts.net`.

### Step 6. Test from another device

**Private mode**

1. Install Tailscale on the phone or other computer.
2. Sign in with the **same account**.
3. Open your `ts.net` address and sign in to Nevo Space.

**Public mode**

1. Use a phone with Wi-Fi and Tailscale turned off.
2. Open your `ts.net` address and sign in to Nevo Space.
3. A new address can take a few minutes to start working.

In both modes, open **Security > Recent activity** and check that the sign-in shows that device's address rather than `127.0.0.1`.

### Check or stop sharing

Add `sudo` in front on Linux.

| Task | Command |
|---|---|
| Check private sharing | `tailscale serve status` |
| Check public sharing | `tailscale funnel status` |
| Stop private sharing | `tailscale serve reset` |
| Stop public sharing | `tailscale funnel reset` |

Funnel has [bandwidth limits](https://tailscale.com/docs/features/tailscale-funnel), so large public transfers can be slow.

### Same Wi-Fi without Tailscale

On native Windows, Linux or macOS, start with `--lan` (`start.bat --lan` or `sh start.sh --lan`) and open `http://YOUR-PC-IP:8000`. This connection is not encrypted, so use it only on a network you trust. WSL usually needs extra network setup for this.

## Keep it running

The site works only while the server computer is on, awake and online.

### Linux: start automatically

Run this inside the project folder, after running `sh start.sh` once. It assumes the folder path has no spaces.

```bash
sudo tee /etc/systemd/system/nevospace.service > /dev/null <<UNIT
[Unit]
Description=Nevo Space
After=network-online.target
Wants=network-online.target

[Service]
User=$USER
WorkingDirectory=$PWD
ExecStart=$PWD/venv/bin/python main.py
Restart=on-failure

[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now nevospace
```

On a new installation, read the setup code with `journalctl -u nevospace`. Stop any copy you started by hand first.

### macOS: keep awake

Keep the Mac plugged in and start the server like this. It stays awake while the server runs.

```bash
caffeinate -s sh start.sh
```

### Windows: native

1. Press `Win + R`, type `shell:startup` and press Enter.
2. Create a shortcut to `start.bat` in that folder.
3. In PowerShell, run `powercfg /change standby-timeout-ac 0`.

### Windows with WSL: start automatically

This example uses drive `D:` and a copy of the project in your WSL home folder. Replace `YOURNAME` with your WSL user name. Check your numeric user ID with `id -u`; the example assumes `1000`.

In WSL:

```bash
grep -q '^D: /mnt/d ' /etc/fstab || echo 'D: /mnt/d drvfs defaults,uid=1000,gid=1000,nofail 0 0' | sudo tee -a /etc/fstab
```

In PowerShell:

```powershell
Set-Content "$([Environment]::GetFolderPath('Startup'))\NevoSpace.bat" 'start "Nevo Space" /min wsl.exe --cd /home/YOURNAME/Nevo-Space -- venv/bin/python main.py'
powercfg /change standby-timeout-ac 0
```

Run `sh start.sh` once beforehand so the `venv` folder exists. The server starts after you sign in to Windows, with the drive plugged in. Also set closing the laptop lid to **Do nothing** if you want it to stay online.

## Launcher and desktop shortcut

| File | What it does |
|---|---|
| `start.bat` | Windows launcher. Creates the Python environment on first run, installs libraries, starts Nevo Space, opens your browser and restarts the server if it crashes |
| `start-wsl.bat` | Same, for a copy of Nevo Space inside WSL. It connects your USB drive first. Open the file and check the three settings at the top: your WSL user name, the project folder and the drive letter |
| `install-shortcut.bat` | Puts a **Nevo Space** icon with the logo on your desktop, and can also start Nevo Space when you sign in to Windows |

A `.bat` file cannot hold a logo, so the logo sits on the shortcut. The icon file is `static/nevo.ico`.

1. Double-click `install-shortcut.bat`.
2. Press **N** to run on Windows, or **W** to run inside WSL.
3. Press **Y** if you want it to start when you sign in to Windows.
4. Use the new desktop icon from now on. Run it in a normal window the first time, because the setup code appears there.

Extra options such as `--lan` can be added to the shortcut target. The browser always opens `http://localhost:8000`, so change that address yourself if you use `--port`.

## One-click Windows app (with the logo)

A `.bat` file cannot carry a logo, but a real Windows program can. Nevo Space can be built into **NevoSpace.exe**, which has the cloud-and-key logo as its icon, needs no Python and does everything in one double-click:

- starts the server and opens your browser
- turns on Tailscale sharing with `--share funnel` (public) or `--share serve` (private)
- can add a desktop icon and start with Windows

**Get the app.** GitHub builds it for you, free:

1. Open your repository on GitHub, then **Actions > build-windows-app > Run workflow**.
2. When it finishes, open the run and download **NevoSpace-Windows** under Artifacts. Unzip it to get `NevoSpace.exe`.
3. Or create a release: run `git tag v1.0` then `git push origin v1.0`. The finished `NevoSpace.exe` appears under **Releases**.

**First run.** Put `NevoSpace.exe` in its own folder, such as `C:\NevoSpace`. The password database is saved next to it, so keep that folder private and do not share the file `database.db`. Double-click it, copy the setup code from the window and create your password.

**Command options.** Run these in PowerShell inside that folder:

| Command | Result |
|---|---|
| `.\NevoSpace.exe --install` | Puts a Nevo Space icon with the logo on your desktop |
| `.\NevoSpace.exe --install --autostart --share funnel` | Adds the icon and also starts Nevo Space, with public sharing, when you sign in to Windows |
| `.\NevoSpace.exe --share funnel` | Starts and shares publicly once |

Install and sign in to Tailscale first. The first time you share, Tailscale may print a link asking you to enable Funnel or HTTPS. Open it, approve, and the app continues.

**Windows warnings.** The app is not code-signed, so Windows SmartScreen may say "Windows protected your PC" and some antivirus programs may flag programs built this way. Choose **More info > Run anyway** only for a file you built yourself from your own repository.

On Windows, this app reads drives directly, so you do not need WSL and drive paths such as `D:\` work normally.

## Security

| Protection | Detail |
|---|---|
| Passwords | Stored as salted scrypt hashes, never as plain text |
| Two-step sign-in | 6-digit time-based codes, each accepted once |
| Lockout | 5 wrong attempts from one address block it for 15 minutes. A further limit of 100 failures across all addresses does not apply at the computer itself |
| Sessions | End after 12 idle hours or 7 days. Changing the password signs out other devices |
| Requests | Cross-site requests and unknown host names are refused. Security headers are set |
| Files | Names are cleaned, links are not followed, and downloads are always saved rather than displayed |
| Drive identity | A drive whose identity file is missing shows as offline |

**What is not protected**

- Files are **not encrypted** on the drive. Anyone holding the drive can read them.
- The two-step secret is stored in `database.db`. Keep that file private.
- There is no virus scanning.
- The project has not had a professional security audit.

**Never share or commit `database.db`.** It is already listed in `.gitignore`.

## Configuration

| Option | Purpose |
|---|---|
| `--port 9000` | Use a different port |
| `--lan` | Accept connections from your local network |
| `--share funnel` or `--share serve` | Turn on Tailscale sharing when starting |
| `--open`, `--no-browser` | Open or do not open the browser |
| `--reset-password` | Set a new password, turn two-step sign-in off and sign out all devices |
| `NEVO_DB` (environment variable) | Location of the database file |
| `NEVO_HOSTS` (environment variable) | Extra host names to allow, separated by commas, for example `files.example.com` |

Password reset, with the server stopped:

```bash
venv/bin/python main.py --reset-password          # Linux, macOS, WSL
venv\Scripts\python.exe main.py --reset-password  # Windows
```

## Updating and backing up

To update, stop the server, then run `git pull` or copy the new files over the old ones, and start it again. Your `database.db` and drives are kept.

Nevo Space is **not a backup**. A pendrive can fail or be lost. Keep a second copy of anything important on another device.

Before unplugging a drive, stop the server. In WSL run `sudo umount /mnt/d`, then eject it in Windows.

## Troubleshooting

| Problem | Solution |
|---|---|
| "No folder found at ..." | Create the folder first and enter its full path |
| WSL shows about 1007 GB for a small drive | That is likely WSL's virtual disk. Mount the drive as shown under Installation |
| Drive shows **Offline** | Plug it in, mount it if using WSL, and refresh |
| "Address already in use" | Another copy is running. Close it, or use `--port` |
| "Too many wrong attempts" | Wait 15 minutes, or restart the server |
| Large upload fails near 4 GB | The drive is probably FAT32. Copy its files elsewhere before reformatting as exFAT, because formatting erases it |
| "Not enough free space" | Free some space. About 200 MB is kept in reserve |
| "This address is not allowed" | Add your host name to `NEVO_HOSTS` |
| Two-step codes are rejected | Set your phone and computer clocks to automatic |
| Public address does not open | Check that the server is running and `tailscale funnel status` shows it on. A new address can take a few minutes |

Unfinished uploads are stored in `NevoSpace/.nevo_tmp` on the drive. Cancel an upload to remove its partial file.

## API reference

This is the interface used by the web page. Every request that changes something must send the header `X-Nevo: 1`. "Owner" means a signed-in session cookie is required.

| Method and path | Access | Purpose |
|---|---|---|
| `GET /api/state` | Anyone | Whether setup is done, you are signed in, and two-step is on |
| `POST /api/setup` | Setup code | Create the password |
| `POST /api/login` | Anyone | Sign in |
| `POST /api/logout` | Anyone | End the current session |
| `POST /api/logout-all` | Owner | End all sessions |
| `POST /api/password` | Owner | Change the password |
| `POST /api/two-step/start`, `/confirm`, `/off` | Owner | Manage two-step sign-in |
| `GET /api/activity` | Owner | Latest 50 events |
| `GET /api/drives` | Public drives for anyone | List drives |
| `POST /api/drives` | Owner | Connect a drive |
| `PATCH /api/drives/{id}`, `DELETE /api/drives/{id}` | Owner | Change visibility or disconnect |
| `GET /api/drives/{id}/files?q=` | Owner, or anyone if public | List and search files |
| `GET /api/drives/{id}/download?name=` | Owner, or anyone if public | Download a file |
| `DELETE /api/drives/{id}/files?name=` | Owner | Delete a file |
| `POST /api/uploads` | Owner | Start or find an upload and get its position |
| `PUT /api/uploads/{id}?offset=` | Owner | Send the next piece, at most 16 MB |
| `DELETE /api/uploads/{id}` | Owner | Cancel an upload |

## Project structure and tests

```text
Nevo-Space/
  main.py                 Server: sign-in, drives, uploads, downloads
  launcher.py             Logo banner, browser, Tailscale sharing, Windows shortcuts
  security.py             Passwords, two-step codes, lockout, request checks
  static/                 Web interface, logo, textures and fonts
  tests/test_app.py       Automated tests
  docs/                   Images used in this README
  .github/workflows/      Test workflow for Windows and Linux
  start.bat, start.sh     Start scripts
  requirements.txt        Libraries needed to run
  requirements-dev.txt    Libraries needed to test
```

With the virtual environment active:

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

## Limitations

- One owner per installation. Other people should run their own copy.
- No folders inside a drive.
- No file previews or share links for single files.
- Testing so far has mainly been on Linux. Native Windows, macOS and very large files (such as 100 GB) need more testing.

## Credits

Built with [FastAPI](https://fastapi.tiangolo.com/) and [Uvicorn](https://www.uvicorn.org/). The Unbounded and Manrope fonts are included under the SIL Open Font License; see the license files in `static/`.
