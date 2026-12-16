import psutil, time

try:
    import win32pdh
except ImportError:
    win32pdh = None

_previous = psutil.net_io_counters()
_previous_time = time.monotonic()

def get_cpu_usage(perCore = False):
    return psutil.cpu_percent(interval=None, percpu=perCore)

def get_memory_usage():
    mem = psutil.virtual_memory()
    return {
        "percent": mem.percent,
        "total": mem.total,
        "used": mem.used,
    }

def get_disk_io():
    disk = psutil.disk_io_counters()
    if disk is None:  # no disk counters on this PC
        return 0, 0
    return disk.read_bytes, disk.write_bytes

def get_uptime():
    uptime = int(time.time() - psutil.boot_time())

    days = uptime // 86400
    hours = (uptime % 86400) // 3600
    minutes = (uptime % 3600) // 60
    seconds = uptime % 60

    return f"{days}:{hours}:{minutes}:{seconds}"


def _base_frequency_mhz():
    # On Windows psutil reports the CPU's base (nominal) clock as max.
    try:
        freq = psutil.cpu_freq()
        if freq:
            return freq.max or freq.current or None
    except Exception:
        pass
    return None


_base_mhz = _base_frequency_mhz()

# "% Processor Performance" is how far above/below base clock the CPU runs
# (what Task Manager shows). Not every PC has the counter, so fall back to
# psutil if it can't be opened.
query = counter = None
if win32pdh is not None and _base_mhz:
    try:
        query = win32pdh.OpenQuery()
        counter = win32pdh.AddEnglishCounter(
            query,
            r"\Processor Information(_Total)\% Processor Performance"
        )
        win32pdh.CollectQueryData(query)
    except Exception as e:
        print("CPU frequency counter unavailable:", e)
        query = counter = None


def get_cpu_freq():
    """Current CPU frequency in GHz."""
    if counter is not None:
        try:
            win32pdh.CollectQueryData(query)
            _, value = win32pdh.GetFormattedCounterValue(
                counter,
                win32pdh.PDH_FMT_DOUBLE
            )
            return round(_base_mhz * value / 100 / 1000, 2)
        except Exception:
            pass

    try:
        return round(psutil.cpu_freq().current / 1000, 2)
    except Exception:
        return 0.0

def get_network_usage():

    global _previous, _previous_time

    current = psutil.net_io_counters()
    current_time = time.monotonic()

    elapsed = current_time - _previous_time

    if elapsed <= 0:
        return {
            "upload": 0.0,
            "download": 0.0
        }

    upload_bytes = current.bytes_sent - _previous.bytes_sent
    download_bytes = current.bytes_recv - _previous.bytes_recv

    upload_mbps = max(0, upload_bytes) * 8 / elapsed / 1_000_000
    download_mbps = max(0, download_bytes) * 8 / elapsed / 1_000_000

    _previous = current
    _previous_time = current_time

    return {
        "upload": upload_mbps,
        "download": download_mbps
    }
