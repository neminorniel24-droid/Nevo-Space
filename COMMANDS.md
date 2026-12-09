# Nevo Space command guide

Every command you need, with a comment on each line saying what it does. Pick the section for your computer and go top to bottom. Lines starting with `#` are comments: you do not type them.

| Your computer | Go to |
|---|---|
| Windows, using the Windows app (easiest) | [Windows app](#1-windows-app) |
| Windows, running from source with Python | [Windows from source](#2-windows-from-source-python) |
| Windows, running inside WSL (Linux on Windows) | [Windows with WSL](#3-windows-with-wsl) |
| Linux | [Linux](#4-linux) |
| macOS | [macOS](#5-macos) |

Shared reference sections: [Tailscale commands](#6-tailscale-commands), [Git and GitHub](#7-git-and-github), [Options](#8-nevo-space-options).

Where to type commands:

| System | Terminal to open |
|---|---|
| Windows | **PowerShell**: press the Windows key, type `PowerShell`, press Enter. For Tailscale sharing, right-click it and choose **Run as administrator** |
| WSL | **Ubuntu** (or your Linux name) from the Start menu. The prompt looks like `name@PC:~$` |
| Linux and macOS | The normal Terminal |

A `.exe` file runs only in Windows PowerShell, never in a WSL window.

---

## 1. Windows app

Run all of this in **Windows PowerShell**.

### 1.1 Install Tailscale (only needed for access from other devices)

```powershell
# Option A: download the installer from https://tailscale.com/download/windows and run it.

# Option B: install from the command line (needs the winget tool, included in recent Windows)
winget install Tailscale.Tailscale

# After installing: click the Tailscale icon near the clock, choose Log in, sign in.
```

### 1.2 Unpack the app

```powershell
# Create a folder only for the app. Do not use a folder you plan to connect as a drive.
New-Item -ItemType Directory -Force C:\NevoSpaceApp | Out-Null

# Unzip the downloaded app into it (change the file name if yours differs)
Expand-Archive "$env:USERPROFILE\Downloads\NevoSpace-Windows.zip" -DestinationPath C:\NevoSpaceApp -Force

# Go into the folder
cd C:\NevoSpaceApp

# Check that NevoSpace.exe is listed
dir
```

### 1.3 First start

```powershell
# Start Nevo Space. Your browser opens http://localhost:8000.
# Copy the "Setup code" shown in this window into the page, then create a password.
# Windows may warn "Windows protected your PC": choose More info, then Run anyway.
.\NevoSpace.exe

# Stop it any time with Ctrl+C in this window.
```

In the browser: **Connect a drive**, enter `D:\` (or any folder), then open **Security** and turn on two-step sign-in.

### 1.4 Desktop icon, start with Windows, sharing

```powershell
# Put a Nevo Space icon (with the logo) on your desktop. Only makes the icon, then exits.
.\NevoSpace.exe --install

# Same, and also start Nevo Space automatically when you sign in to Windows
.\NevoSpace.exe --install --autostart

# Same, and also turn on PUBLIC Tailscale sharing every time it starts
.\NevoSpace.exe --install --autostart --share funnel

# Or PRIVATE sharing (only your own Tailscale devices)
.\NevoSpace.exe --install --autostart --share serve
```

### 1.5 Turn on Tailscale sharing yourself (**PowerShell as administrator**)

Do this once. Tailscale remembers it after restarts, so `--share` becomes optional.

```powershell
# Check you are signed in to Tailscale and see your devices
tailscale status

# PUBLIC: anyone with the address can open your sign-in page. No Tailscale needed on their device.
tailscale funnel --bg 8000

# Show the public address (looks like https://your-pc.your-network.ts.net)
tailscale funnel status

# PRIVATE alternative: only devices signed in to your Tailscale account can open it
# (turning this on replaces funnel)
tailscale serve --bg 8000
tailscale serve status

# Stop public sharing
tailscale funnel reset

# Stop private sharing
tailscale serve reset
```

If Tailscale prints a link asking you to enable **HTTPS** or **Funnel**, open it, approve, then run the command again.

### 1.6 Keep the computer awake

```powershell
# Never go to sleep while plugged in (0 = never)
powercfg /change standby-timeout-ac 0

# Do nothing when the laptop lid is closed, while plugged in (0 = do nothing)
powercfg /setacvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 0

# Apply the change
powercfg /setactive SCHEME_CURRENT
```

### 1.7 Maintenance

```powershell
# Forgot your password or lost your phone? Run in the app folder (close Nevo Space first).
# It sets a new password, turns two-step sign-in off and signs out all devices.
.\NevoSpace.exe --reset-password

# Update: close Nevo Space, replace NevoSpace.exe with the new file, start it again.
# Your database.db (account) and your files are kept.

# Remove the desktop icon and the start-with-Windows shortcut
Remove-Item "$([Environment]::GetFolderPath('Desktop'))\Nevo Space.lnk" -ErrorAction SilentlyContinue
Remove-Item "$([Environment]::GetFolderPath('Startup'))\Nevo Space.lnk" -ErrorAction SilentlyContinue
```

---

## 2. Windows from source (Python)

Use this if you want to run the Python files instead of the app. Run in **Windows PowerShell**.

```powershell
# Check that Python 3.10 or newer is installed. If not, install it from python.org
# and tick "Add python.exe to PATH".
python --version

# Download the project (needs Git: https://git-scm.com/download/win)
git clone https://github.com/neminorniel24-droid/Nevo-Space.git
cd Nevo-Space

# Start. The first run creates a private Python environment and installs the libraries.
# The browser opens by itself. Keep the window open.
.\start.bat

# Same, but also reachable from other devices on your Wi-Fi (not encrypted: trusted networks only)
.\start.bat --lan

# Use a different port
.\start.bat --port 9000

# Reset the password (close Nevo Space first)
.\venv\Scripts\python.exe main.py --reset-password

# Run the automatic tests (optional)
.\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\venv\Scripts\python.exe -m pytest -q

# Desktop icon with the logo (asks whether to run on Windows or in WSL, and about starting with Windows)
.\install-shortcut.bat

# Update to the newest version
git pull
```

For Tailscale and keeping the computer awake, use sections 1.1, 1.5 and 1.6 above.

---

## 3. Windows with WSL

WSL runs Linux inside Windows. Tailscale is installed on **Windows**, not inside WSL.

### 3.1 Install WSL (once)

Open **PowerShell as administrator**:

```powershell
# Install WSL with Ubuntu, then restart the computer when asked
wsl --install

# After the restart, open Ubuntu from the Start menu and create a user name and password.
# Check the installed Linux versions
wsl --list --verbose
```

### 3.2 Get Nevo Space (inside the Ubuntu window)

```bash
# Update the package list and install what is needed
sudo apt update
sudo apt install -y git python3 python3-venv

# Go to your home folder and download the project
cd ~
git clone https://github.com/neminorniel24-droid/Nevo-Space.git
cd Nevo-Space
```

### 3.3 Connect your USB drive to WSL (inside Ubuntu, every time the drive is plugged in)

WSL often does not connect a USB drive by itself. If it is not connected, Nevo Space would use WSL's own virtual disk (often about 1 TB) instead. Nevo Space refuses a `/mnt/` path that is not really mounted.

```bash
# Create the folder where the drive appears (once). Use the drive letter in lowercase.
sudo mkdir -p /mnt/d

# Connect Windows drive D: to WSL. The uid and gid options give you write access.
sudo mount -t drvfs D: /mnt/d -o uid=$(id -u),gid=$(id -g)

# Check: the size must match the drive in File Explorer (for example 58G), not about 1000G
df -h /mnt/d

# Make the mount happen automatically in future (once). Change D to your drive letter.
grep -q '^D: /mnt/d ' /etc/fstab || echo "D: /mnt/d drvfs defaults,uid=$(id -u),gid=$(id -g),nofail 0 0" | sudo tee -a /etc/fstab
```

### 3.4 Start Nevo Space (inside Ubuntu)

```bash
cd ~/Nevo-Space

# First run creates the Python environment and installs the libraries. Keep the window open.
sh start.sh

# Open http://localhost:8000 in your Windows browser.
# In "Connect a drive" enter /mnt/d  (a pasted D:\personal is converted automatically).

# If it says "address already in use", an old copy is running. Stop it, then start again.
pkill -f "python main.py"
sh start.sh
```

### 3.5 Start it from Windows with one double-click (optional)

Run in **Windows PowerShell**, inside your project folder as Windows sees it (`\\wsl$\Ubuntu\home\YOURNAME\Nevo-Space`, replace `Ubuntu` and `YOURNAME` with yours):

```powershell
# Open the project folder in File Explorer
explorer.exe "\\wsl$\Ubuntu\home\YOURNAME\Nevo-Space"
```

Then double-click `install-shortcut.bat` and press **W**. It puts a logo icon on the desktop that connects the drive and starts Nevo Space in WSL. Open `start-wsl.bat` once and check the three settings at the top: your WSL user name, the project folder and the drive letter.

Or start automatically when you sign in to Windows, in **PowerShell** (replace `YOURNAME`):

```powershell
# Create a startup file that launches Nevo Space inside WSL, minimized
Set-Content "$([Environment]::GetFolderPath('Startup'))\NevoSpace.bat" 'start "Nevo Space" /min wsl.exe --cd /home/YOURNAME/Nevo-Space -- venv/bin/python main.py'
```

### 3.6 Tailscale and keeping awake

Use **Windows PowerShell as administrator** with sections 1.1, 1.5 and 1.6 above. The Tailscale address works with Nevo Space running inside WSL, because WSL shares `localhost` with Windows.

### 3.7 Maintenance (inside Ubuntu)

```bash
cd ~/Nevo-Space

# Reset the password (stop Nevo Space first with Ctrl+C)
venv/bin/python main.py --reset-password

# Update to the newest version
git pull

# Before unplugging the USB drive: stop Nevo Space (Ctrl+C), then disconnect the drive from WSL
sudo umount /mnt/d
# Then eject it in Windows as usual.

# Run the automatic tests (optional)
venv/bin/pip install -r requirements-dev.txt
venv/bin/python -m pytest -q
```

---

## 4. Linux

Commands are for Ubuntu and Debian. On Fedora use `sudo dnf install git python3`, on Arch use `sudo pacman -S git python`.

### 4.1 Install and start

```bash
# Install what is needed
sudo apt update
sudo apt install -y git python3 python3-venv

# Download the project
git clone https://github.com/neminorniel24-droid/Nevo-Space.git
cd Nevo-Space

# Start. The first run creates the Python environment and installs the libraries.
# Open http://localhost:8000, copy the setup code from this window, create a password.
sh start.sh

# Same, but reachable from other devices on your Wi-Fi (not encrypted: trusted networks only)
sh start.sh --lan

# Use a different port
sh start.sh --port 9000
```

In the browser: **Connect a drive**, enter a folder such as `/media/yourname/disk`, then turn on two-step sign-in under **Security**.

```bash
# List your drives and where they are mounted, to find the path to enter
lsblk -f
```

### 4.2 Tailscale

```bash
# Install Tailscale with the official script
curl -fsSL https://tailscale.com/install.sh | sh

# Sign in: open the link it prints in a browser
sudo tailscale up

# Show your devices and check you are connected
tailscale status

# PRIVATE: only devices signed in to your Tailscale account
sudo tailscale serve --bg 8000
sudo tailscale serve status

# PUBLIC: anyone with the address (turning this on replaces serve)
sudo tailscale funnel --bg 8000
sudo tailscale funnel status

# Stop sharing
sudo tailscale serve reset
sudo tailscale funnel reset
```

If it prints a link asking you to enable **HTTPS** or **Funnel**, open it, approve, and run the command again.

### 4.3 Start automatically (systemd service)

Run inside the project folder, after `sh start.sh` has worked once. Stop any copy you started by hand first. This assumes the folder path has no spaces.

```bash
# Write a service file. $USER and $PWD are filled in with your user name and this folder.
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

# Tell systemd about the new file
sudo systemctl daemon-reload

# Start it now and on every boot
sudo systemctl enable --now nevospace

# Check that it is running
systemctl status nevospace

# Read its output. On a new installation this shows the setup code.
journalctl -u nevospace -n 50

# Restart or stop it
sudo systemctl restart nevospace
sudo systemctl stop nevospace

# Remove the service completely
sudo systemctl disable --now nevospace
sudo rm /etc/systemd/system/nevospace.service
sudo systemctl daemon-reload
```

### 4.4 Maintenance

```bash
cd ~/Nevo-Space      # or wherever you put the project

# Reset the password (stop Nevo Space first)
venv/bin/python main.py --reset-password

# Update to the newest version, then restart (if you use the service)
git pull
sudo systemctl restart nevospace

# Run the automatic tests (optional)
venv/bin/pip install -r requirements-dev.txt
venv/bin/python -m pytest -q
```

---

## 5. macOS

```bash
# Install the tools. If Git is missing, macOS offers to install the developer tools.
git --version
python3 --version      # needs 3.10 or newer, install from python.org if older

# Download the project
git clone https://github.com/neminorniel24-droid/Nevo-Space.git
cd Nevo-Space

# Start, and keep the Mac awake while it runs (-s works while plugged in)
caffeinate -s sh start.sh

# Open http://localhost:8000, copy the setup code, create a password.
# Connect a drive: enter a path such as /Volumes/YourDrive
ls /Volumes
```

Tailscale on a Mac: install it from [tailscale.com/download/mac](https://tailscale.com/download/mac) and sign in from the menu bar. To use the `tailscale` command, open Tailscale **Settings**, find the CLI integration section, choose **Show me how**, then **Install Now**. For the App Store version use this instead:

```bash
alias tailscale="/Applications/Tailscale.app/Contents/MacOS/Tailscale"
```

Then the sharing commands are the same as in section 4.2 without `sudo`. Funnel support differs between Mac versions: see [Tailscale macOS versions](https://tailscale.com/docs/concepts/macos-variants).

---

## 6. Tailscale commands

These work in the same way on every system. Use PowerShell as administrator on Windows and add `sudo` on Linux.

```bash
tailscale status              # your devices, and whether you are signed in
tailscale ip -4               # this computer's Tailscale address (starts with 100.)
tailscale serve --bg 8000     # PRIVATE sharing of Nevo Space (port 8000), kept after restarts
tailscale serve status        # show what private sharing is active
tailscale serve reset         # stop private sharing
tailscale funnel --bg 8000    # PUBLIC sharing, replaces serve
tailscale funnel status       # show the public address
tailscale funnel reset        # stop public sharing
tailscale down                # disconnect this computer from Tailscale
tailscale up                  # connect again
tailscale logout              # sign this computer out of your account
```

Only one sharing mode is active at a time. Public sharing has [bandwidth limits](https://tailscale.com/docs/features/tailscale-funnel).

After the first sign-in from another device, open **Security > Recent activity** in Nevo Space and check that it shows that device's address instead of `127.0.0.1`.

---

## 7. Git and GitHub

Use these to save your project changes to GitHub. Run in WSL, Linux, macOS, or Git Bash on Windows.

```bash
# One-time: tell Git who you are
git config --global user.name "YOUR NAME"
git config --global user.email "YOUR_EMAIL"

# One-time: sign in to GitHub (choose GitHub.com, HTTPS, then log in with the browser)
gh auth login

# One-time: allow pushing the automatic test and build files in .github/workflows
gh auth refresh -s workflow

cd ~/Nevo-Space

git status                          # see what changed. Check database.db is NOT listed.
git add README.md main.py           # choose the files to save (or: git add . for everything)
git commit -m "Describe your change"   # save them with a message
git push                            # upload to GitHub
git pull                            # download newer changes
```

Build the Windows app on GitHub:

1. Open your repository on GitHub, then **Actions > build-windows-app > Run workflow**.
2. When it finishes (green tick), open the run and download **NevoSpace-Windows** under **Artifacts**.

Or make a release that carries `NevoSpace.exe`:

```bash
git tag v1.0               # label this version
git push origin v1.0       # upload the label. GitHub builds the app and adds it under Releases
```

Never commit or share `database.db`. It holds your password hash and two-step secret, and it is already listed in `.gitignore`.

---

## 8. Nevo Space options

Add these after the start command, for example `.\NevoSpace.exe --port 9000` or `sh start.sh --lan`.

| Option | What it does |
|---|---|
| `--port 9000` | Use port 9000 instead of 8000 |
| `--lan` | Accept connections from your local network. Not encrypted, so trusted networks only |
| `--share funnel` | Turn on public Tailscale sharing when starting |
| `--share serve` | Turn on private Tailscale sharing when starting |
| `--open` | Open the browser (the Windows app does this by default) |
| `--no-browser` | Do not open the browser |
| `--install` | Windows app: create a desktop icon, then exit |
| `--autostart` | Windows app: start with Windows, then exit |
| `--reset-password` | Set a new password, turn two-step sign-in off, sign out all devices |

Environment variables (advanced):

```bash
export NEVO_DB=/path/to/database.db       # keep the database somewhere else (Linux, macOS, WSL)
export NEVO_HOSTS=files.example.com       # allow an extra host name, separated by commas
```

```powershell
$env:NEVO_DB = "D:\private\database.db"   # the same in PowerShell, for the current window only
$env:NEVO_HOSTS = "files.example.com"
```
