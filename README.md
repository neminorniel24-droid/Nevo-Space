<p align="center"><img src="docs/banner.svg" alt="Nevo Space. Your cloud. Your key." width="100%"></p>

<p align="center">
<a href="https://github.com/neminorniel24-droid/Nevo-Space/actions/workflows/tests.yml"><img src="https://github.com/neminorniel24-droid/Nevo-Space/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
<a href="https://github.com/neminorniel24-droid/Nevo-Space/actions/workflows/build-windows.yml"><img src="https://github.com/neminorniel24-droid/Nevo-Space/actions/workflows/build-windows.yml/badge.svg" alt="Windows app build"></a>
</p>

**Nevo Space turns a computer and its drives into a personal cloud.** Open it in any web browser, sign in, and upload or download your files, including very large ones. Your files stay on your own disk, in ordinary folders. There is no subscription and no third-party storage.

Nevo Space is built for one owner who wants to reach their own files from anywhere. It is not a multi-user service. If friends want their own cloud, each of them runs their own copy on their own drives.

## Contents

- [Quick start](#quick-start)
- [Walkthrough](#walkthrough)
- [Features](#features)
- [How it works](#how-it-works)
- [Installation](#installation)
- [First-time setup](#first-time-setup)
- [Using Nevo Space](#using-nevo-space)
- [Access from other devices](#access-from-other-devices)
- [Keep it running](#keep-it-running)
- [Security](#security)
- [Configuration](#configuration)
- [Updating and backing up](#updating-and-backing-up)
- [Troubleshooting](#troubleshooting)
- [Frequently asked questions](#frequently-asked-questions)
- [API reference](#api-reference)
- [Project structure, tests and building](#project-structure-tests-and-building)
- [Limitations and ideas](#limitations-and-ideas)
- [License and credits](#license-and-credits)

## Quick start

Pick the line that matches your computer. Details for each are under [Installation](#installation).

| Your computer | Fastest way to start |
|---|---|
| Windows | Download `NevoSpace.exe` from the project's **Actions** or **Releases** page and double-click it |
| Windows, running inside WSL | `sh start.sh` in your project folder, after connecting the drive to WSL |
| Linux or macOS | `sh start.sh` |

Every command for every system, with a comment on each line, is in [COMMANDS.md](COMMANDS.md).

**Using an AI assistant?** Give it this repository and ask it to set Nevo Space up. [AGENTS.md](AGENTS.md) tells it the exact steps, checks and safety rules, from installation to Tailscale.

Then:

1. Open `http://localhost:8000` (the Windows app opens it for you).
2. Enter the **setup code** shown in the program window and create a password.
3. Click **Connect a drive**, enter a folder or drive such as `D:\`, and start uploading.
4. Turn on **two-step sign-in** under **Security** before you share it with the internet.

## Walkthrough

<p align="center"><img src="docs/demo.gif" alt="Animated walkthrough: create a password, connect a drive, upload, search and open the security panel" width="900"></p>

## Features

| Feature | What it does |
|---|---|
| Large file uploads | Files are sent in 8 MB pieces, so one dropped request never restarts the whole file |
| Resume | Pause, recover automatically from connection problems, or choose the same file again after closing the page |
| Resumable downloads | The server answers partial (range) requests, which browsers and download managers use to resume |
| Several drives | Connect any number of disks or folders and see used and free space for each |
| Private and public drives | Private drives need your sign-in. Public drives can be viewed and downloaded by anyone who can reach the site |
| Search and delete | Find files by name and remove the ones you no longer need |
| Two-step sign-in | Time-based codes from an authenticator app, each accepted only once |
| Activity log | Recent sign-ins, failed attempts, uploads, deletions and drive changes |
| Safe drive handling | A drive that is unplugged, or a WSL path that is not really mounted, shows as offline instead of silently filling the wrong disk |
| Windows app | One program with the logo as its icon, that can open the browser, turn on Tailscale sharing and start with Windows |
| Phone friendly | The layout adapts to small screens |

## How it works

<p align="center"><img src="docs/how-it-works.svg" alt="A browser connects through a Tailscale tunnel to your PC, which reads your drive" width="100%"></p>

1. Nevo Space is a small web server (Python and FastAPI) running on your computer.
2. By default it listens only on that computer, at `http://localhost:8000`.
3. To reach it from elsewhere, Tailscale carries the connection to it over HTTPS.
4. Uploaded files are saved as ordinary files in a folder named `NevoSpace` on the drive you connected.
5. Your account (password hash, two-step secret and activity log) is stored in one small file, `database.db`.

Your computer must be switched on, awake, online and running Nevo Space. If it is not, the site is unavailable. Nothing is copied anywhere else.

<p align="center"><img src="docs/upload.svg" alt="An upload is interrupted and then resumes from the last saved piece" width="100%"></p>

## Installation

### Windows app (recommended on Windows)

The Windows app is one program, `NevoSpace.exe`. It has the cloud-and-key logo as its icon and needs no Python. It reads drives directly, so `D:\` works without any extra setup.

**Get it.** GitHub builds it for you, free:

1. Open the repository on GitHub, then **Actions > build-windows-app > Run workflow**.
2. When the run turns green, open it and download **NevoSpace-Windows** under **Artifacts**. Unzip it to get `NevoSpace.exe`.
3. Alternatively create a release: `git tag v1.0` then `git push origin v1.0`. The finished program appears under **Releases**.

**Run it.**

1. Create a folder only for the app, for example `C:\NevoSpaceApp`, and put `NevoSpace.exe` in it. The password database is saved next to the program, so keep that folder private.
2. Double-click `NevoSpace.exe`. Windows may say **Windows protected your PC**, because the program is not code-signed. Choose **More info > Run anyway** if you built it from your own repository.
3. Copy the setup code from the window and continue with [First-time setup](#first-time-setup).

**Add a desktop icon, start with Windows, and share online.** Run these in PowerShell inside the app folder:

| Command | Result |
|---|---|
| `.\NevoSpace.exe --install` | Creates a **Nevo Space** icon with the logo on your desktop, then exits |
| `.\NevoSpace.exe --install --autostart` | Also starts Nevo Space when you sign in to Windows |
| `.\NevoSpace.exe --install --autostart --share funnel` | Same, and turns on public Tailscale sharing every time it starts |
| `.\NevoSpace.exe --share serve` | Starts once with private Tailscale sharing |

Any options you add are saved into the shortcut. Install Tailscale and sign in first (see [Access from other devices](#access-from-other-devices)).

**Sharing on Windows may need administrator rights.** If the app window says sharing failed, run the sharing command once in **PowerShell as administrator**, for example `tailscale funnel --bg 8000`. Tailscale remembers it, so the address keeps working after restarts and you can leave `--share` off. Check with `tailscale funnel status` (public) or `tailscale serve status` (private). Only one mode is active at a time: turning on one replaces the other.

### Windows, Linux or macOS from source

Requirements: Python 3.10 or newer, a modern browser, and internet access on the first start to install the libraries.

```bash
git clone https://github.com/neminorniel24-droid/Nevo-Space.git
cd Nevo-Space
```

| System | Start |
|---|---|
| Windows | Install [Python](https://www.python.org/downloads/) with **Add python.exe to PATH**, then double-click `start.bat` |
| Linux and macOS | `sh start.sh` |

`start.bat` creates the Python environment on first run, installs the libraries, opens your browser and restarts the server if it crashes. On Ubuntu or Debian, including WSL, first run `sudo apt update && sudo apt install -y python3-venv`.

### Windows with WSL and a USB drive

WSL does not always connect a USB drive by itself. If it is not connected, WSL shows its own virtual disk (often about 1 TB) instead of your drive. For drive `D:`:

```bash
sudo mount -t drvfs D: /mnt/d -o uid=$(id -u),gid=$(id -g)
df -h /mnt/d
```

The size shown must match the drive in File Explorer. Then run `sh start.sh`. Nevo Space refuses a `/mnt/` path whose drive is not really mounted.

`start-wsl.bat` (double-click it in Windows) does this for you: it connects the drive and starts Nevo Space inside WSL. Open the file and check the three settings at the top: your WSL user name, the project folder and the drive letter. `install-shortcut.bat` puts a logo icon on your desktop for either launcher.

### Drive format

Use NTFS or exFAT on Windows. FAT32 cannot hold files over 4 GB. Formatting erases a drive, so copy its files elsewhere first.

## First-time setup

1. Open `http://localhost:8000`.
2. Copy the **setup code** from the program window.
3. Create a password of at least 10 characters. Use one you do not use anywhere else.
4. Open **Connect a drive**, give it a name and enter the full path of an existing folder or drive.

| System | Example path |
|---|---|
| Windows | `D:\` or `D:\personal` |
| WSL | `/mnt/d` (a pasted `D:\personal` is converted automatically) |
| Linux | `/media/yourname/disk` |
| macOS | `/Volumes/disk` |

Do not connect the folder that holds the app itself. Nevo Space refuses it, because that would expose the password database.

5. Open **Security** and turn on two-step sign-in. Add the setup key to an authenticator app as a time-based account, then enter the 6-digit code it shows.

## Using Nevo Space

**Upload.** Drop files on the upload area or click it. Each file shows its progress and speed, with Pause and Cancel buttons. Several files upload one after another.

**Resume.** If the page was closed or the computer restarted, choose the same file again on the same drive. The upload continues from the saved position.

**Duplicate names.** Existing files are never overwritten. A second `photo.jpg` is saved as `photo (1).jpg`.

**Folders.** Click **Upload a folder** or drag a folder from your computer onto the drop area. The folder structure is kept. Use **New folder** to make an empty one, click a folder to open it, and use the path above the list to go back. Folders can be 20 levels deep. Deleting a folder deletes everything inside it after a confirmation.

**Connect a device.** The **Connect a device** button shows each address that reaches this computer (Tailscale, same Wi-Fi when started with `--lan`, or your own) with a link to copy and a QR code to scan with a phone. The QR code is only the address, it does not sign anyone in, so the person still needs the password. Anyone who is not on your Tailscale account cannot open a private address.

**Search, download and delete.** Type in the search box to filter by name, including inside folders. Use the buttons on each file. Deletion is permanent and asks for confirmation.

**Public and private.** Use **Make public** or **Make private** on the drive. A public drive exposes every file on it to anyone who can reach your site. Use a separate folder for sharing.

**Disconnect.** Removes the drive from Nevo Space. Your files remain on the disk.

**Security panel.** Change your password, turn two-step sign-in on or off, read recent activity, and sign out all devices.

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
| Windows app | Double-click `NevoSpace.exe` or the desktop icon (see [Windows app](#windows-app-recommended-on-windows)) |
| Windows from source | Double-click `start.bat` |
| Windows with WSL | `sh start.sh` in the WSL terminal, after mounting a USB drive |
| Linux and macOS | `sh start.sh` |

Leave that window open and check that `http://localhost:8000` opens on the same computer.

### Step 4. Secure it

1. Create your password using the setup code.
2. Open **Security** and turn on two-step sign-in.
3. Keep drives **Private** unless you intend everyone to see their files.

### Step 5. Share it

Choose **one** of the two modes. The Windows app can do this for you with `--share funnel` or `--share serve`.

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

The first time, Tailscale may print a link asking you to enable HTTPS or Funnel. Open it, approve, and run the command again. Tailscale keeps the setting after a restart. Turning on funnel replaces serve, and the other way round.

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

### Windows: from source (start.bat)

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

## Security

| Protection | Detail |
|---|---|
| Passwords | Stored as salted scrypt hashes, never as plain text |
| Two-step sign-in | 6-digit time-based codes, each accepted once |
| Lockout | 5 wrong attempts from one address block it for 15 minutes. A limit of 100 failures across all addresses does not apply at the computer itself, so outsiders cannot lock you out there |
| Sessions | End after 12 idle hours or 7 days. Changing the password signs out other devices |
| Requests | Cross-site requests and unknown host names are refused. Security headers are set, and request sizes are limited |
| Files | Names are cleaned, links are not followed, hidden internal files are never served, and downloads are always saved rather than displayed |
| Drive identity | A drive whose identity file is missing shows as offline. The folder holding the app cannot be connected |

**What is not protected**

- Files are **not encrypted** on the drive. Anyone holding the drive can read them. Windows BitLocker can encrypt it.
- The two-step secret is stored in `database.db`. Keep that file private and never commit it.
- There is no virus scanning.
- The project has not had a professional security audit.

**Good habits**

- Use a long, unique password and keep two-step sign-in on.
- Keep drives private unless you mean to share them.
- After the first sign-in from a new device, check **Security > Recent activity** for the expected address.
- Keep Windows, Tailscale and your browser updated.

## Configuration

| Option | Purpose |
|---|---|
| `--port 9000` | Use a different port |
| `--lan` | Accept connections from your local network (plain HTTP) |
| `--share funnel` or `--share serve` | Turn on Tailscale sharing when starting: funnel is public, serve is private |
| `--open` and `--no-browser` | Open or do not open the browser. The Windows app opens it by default |
| `--install` and `--autostart` | Windows: create a desktop icon, and start with Windows |
| `--reset-password` | Set a new password, turn two-step sign-in off and sign out all devices |
| `NEVO_DB` (environment variable) | Location of the database file |
| `NEVO_HOSTS` (environment variable) | Extra host names to allow, separated by commas, for example `files.example.com` |

Password reset, with the server stopped:

```bash
venv/bin/python main.py --reset-password          # Linux, macOS, WSL
venv\Scripts\python.exe main.py --reset-password  # Windows from source
.\NevoSpace.exe --reset-password                   # Windows app
```

The database is `database.db`. With the Windows app it sits next to `NevoSpace.exe`. From source it sits in the project folder.

## Updating and backing up

**Update the Windows app:** close it, replace `NevoSpace.exe` with the new one, and start it again. Your `database.db` and drives are kept.

**Update from source:** stop the server, run `git pull` (or copy the new files over the old ones), and start it again.

Nevo Space is **not a backup**. A pendrive can fail or be lost. Keep a second copy of anything important on another device. To keep your account, copy `database.db` somewhere private.

Before unplugging a drive, stop the server. In WSL run `sudo umount /mnt/d`, then eject it in Windows.

## Troubleshooting

| Problem | Solution |
|---|---|
| `.\NevoSpace.exe` is "not found" in a WSL window | WSL is a Linux terminal. Open Windows PowerShell for the Windows app |
| Windows says "protected your PC" | The program is not code-signed. Choose **More info > Run anyway** for a file you built yourself |
| "No folder found at ..." | Create the folder first and enter its full path |
| "That location holds the Nevo Space app itself" | Connect a different drive or folder. Do not connect the app's own folder |
| WSL shows about 1007 GB for a small drive | That is WSL's virtual disk. Mount the drive as shown under Installation |
| Drive shows **Offline** | Plug it in, mount it if using WSL, and refresh |
| "Address already in use" | Another copy is running. Close it, or use `--port` |
| `--install` made an icon but the app did not start | `--install` only creates shortcuts. Start Nevo Space from the new icon |
| "Too many wrong attempts" | Wait 15 minutes, or restart the server |
| Large upload fails near 4 GB | The drive is probably FAT32. Copy its files elsewhere and reformat as exFAT |
| "Not enough free space" | Free some space. About 200 MB is kept in reserve |
| "This address is not allowed" | Add your host name to `NEVO_HOSTS` |
| Two-step codes are rejected | Set your phone and computer clocks to automatic time |
| "Tailscale was not found" | Install Tailscale and sign in, then start Nevo Space again |
| Sharing prints a link | Tailscale needs Funnel or HTTPS enabled. Open the link, approve, and wait |
| Sharing failed or the address is still private | On Windows, run `tailscale funnel --bg 8000` once in PowerShell as administrator, then check `tailscale funnel status` |
| Public address does not open | Check that Nevo Space is running and `tailscale funnel status` shows it on. A new address can take a few minutes |
| Forgot the password or lost the phone | Run the password reset command above |

Unfinished uploads are stored in `NevoSpace/.nevo_tmp` on the drive. Cancel an upload to remove its partial file.

## Frequently asked questions

**Can I reach my files when my computer is off?** No. Files live on that computer's drives. Keep it on, or use an always-on computer as the server.

**Can other people have their own accounts on my drives?** Not yet. Each installation has one owner. Friends should run their own copy on their own drives. Multi-user accounts are listed under ideas below.

**Is it free?** The software is. Public sharing uses Tailscale Funnel, whose free plan is [for non-commercial use](https://tailscale.com/pricing?plan=personal) and has [bandwidth limits](https://tailscale.com/docs/features/tailscale-funnel). You pay only for your own electricity, internet and drives.

**How big can a file be?** Limited by free space and the drive format, not by Nevo Space. FAT32 stops at 4 GB. Very large public transfers may be slow because of the Funnel limits.

**Does it work on a phone?** Yes. The website adapts to small screens. There is no separate phone app.

**Is my data encrypted?** In transit, yes: Tailscale uses HTTPS. On the disk, no.

**Can I use my own domain?** You can place Nevo Space behind your own reverse proxy and add the host name to `NEVO_HOSTS`. This is not covered by the guide.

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
| `GET /api/drives/{id}/files?path=&q=` | Owner, or anyone if public | List a folder, or search this folder and everything inside it |
| `GET /api/drives/{id}/download?name=` | Owner, or anyone if public | Download a file (`name` is its path, such as `photos/trip/a.jpg`) |
| `DELETE /api/drives/{id}/files?name=` | Owner | Delete a file, or a folder with everything in it |
| `POST /api/drives/{id}/folders` | Owner | Create a folder (body: `{"path": "photos/2026"}`) |
| `GET /api/connect` | Owner | Addresses for connecting another device (Tailscale, same Wi-Fi, your own) |
| `PUT /api/connect/custom` | Owner | Save or clear your own address |
| `GET /api/connect/qr.svg?url=` | Owner | QR code image for an http or https address |
| `POST /api/uploads` | Owner | Start or find an upload and get its position |
| `PUT /api/uploads/{id}?offset=` | Owner | Send the next piece, at most 16 MB |
| `DELETE /api/uploads/{id}` | Owner | Cancel an upload |

## Project structure, tests and building

```text
Nevo-Space/
  main.py                 Server: sign-in, drives, uploads, downloads
  security.py             Passwords, two-step codes, lockout, request checks
  launcher.py             Logo banner, browser, Tailscale sharing, Windows shortcuts
  static/                 Web interface, logo, textures, fonts and nevo.ico
  tests/test_app.py       Automated tests
  docs/                   Images used in this README
  tools/make-shortcut.ps1 Desktop shortcut maker used by install-shortcut.bat
  .github/workflows/      Test workflow and Windows app build workflow
  start.bat, start.sh     Start scripts
  start-wsl.bat           Windows launcher for a WSL copy
  install-shortcut.bat    Desktop icon for the launchers
  requirements.txt        Libraries needed to run
  requirements-dev.txt    Libraries needed to test
```

**Run the tests** with the virtual environment active:

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

GitHub runs them on Windows and Linux for every push.

**Build the Windows app yourself** on Windows:

```powershell
pip install -r requirements.txt pyinstaller
pyinstaller --onefile --name NevoSpace --icon static/nevo.ico --add-data "static;static" --collect-submodules uvicorn main.py
```

The program appears in `dist\NevoSpace.exe`.

## Limitations and ideas

**Limitations today**

- One owner per installation.
- No file previews, and a folder cannot be downloaded as one zip file yet. File names that start with a dot lose the dot.
- No share links for single files.
- Files are not encrypted on disk, and there is no virus scanning.
- Testing so far was mainly on Linux. Native Windows, macOS and very large files (such as 100 GB) need more real-world testing.
- The Windows app is not code-signed, so Windows shows a warning on first run.

**Ideas, not promises**

- User accounts with private folders and storage limits
- Moving files between folders, and downloading a folder as a zip
- Share links with expiry dates
- Encryption of stored files
- A signed Windows installer

## License and credits

No license has been chosen yet. Until one is added, all rights are reserved by the author. If you want others to use and change the project, add a license file such as MIT.

Built with [FastAPI](https://fastapi.tiangolo.com/) and [Uvicorn](https://www.uvicorn.org/), and bundled with [PyInstaller](https://pyinstaller.org/). Remote access uses [Tailscale](https://tailscale.com/). The Unbounded and Manrope fonts are included under the SIL Open Font License; see the license files in `static/`.
