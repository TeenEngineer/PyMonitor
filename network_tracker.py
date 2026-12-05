import psutil
import time

_previous = psutil.net_io_counters()
_previous_time = time.monotonic()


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
