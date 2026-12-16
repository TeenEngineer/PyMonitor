# PyMonitor
A PC performance and monitoring app for Windows. Written in Python, and the interface is made with Flet

<img width="585" height="991" alt="image" src="https://github.com/user-attachments/assets/a5700d21-75a0-4402-9b91-aedcf1b1c081" />
<img width="582" height="987" alt="image" src="https://github.com/user-attachments/assets/9ca6bc30-a765-4ca8-94df-461b1583515e" />
<img width="581" height="987" alt="image" src="https://github.com/user-attachments/assets/a21f3b77-f59a-4ef6-b688-e945675bd55d" />

**The app shows:**
1. CPU Usage percentage
2. CPU current frequency
3. Uptime(time elapsed since last boot)
4. Disk activity(Read, Write)
5. RAM Usage(Percentage, how many MBs used out of total RAM)
6. Network activity(Upload, download)
7. GPU Usage(shows the model, usage percentage, temperature and how much VRAM is used)

**And there is a performance tab, which shows graphs. These feature:**
1. CPU Usage monitoring(shows the usage changes in a chart form)
2. RAM Usage monitoring(also shows the RAM usage percentage in a chart form)
3. GPU Usage monitoring(in a chart form)

**That's it!**

## Download
Grab `PyMonitor.exe` and run it. It works offline and needs no Python.

GPU readings come from NVIDIA's driver on NVIDIA cards. AMD and Intel GPUs are read through Windows performance counters, which don't report temperature, so it shows as N/A.

## Run from source
You need Windows and [Python 3.10+](https://www.python.org/downloads/).

```powershell
py -3 -m venv .venv
.venv\Scripts\python -m pip install -e .
.venv\Scripts\python app.py
```

## Build the exe
Double-click `build.bat`, or run:

```powershell
.\build.bat
```

It creates `.venv` if needed, installs everything listed in `pyproject.toml`, and packages the app with `flet pack`. The finished `PyMonitor.exe` lands in the project folder, and `dist/` is left empty. Use `.\build.bat --skip-install` to build without reinstalling dependencies.

All build settings (version, exe metadata, icon, excluded modules) live in `pyproject.toml`.
