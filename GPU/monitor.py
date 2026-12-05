import psutil, datetime, time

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
    return disk.read_bytes, disk.write_bytes

#def get_network_io():
#    network = psutil.net_io_counters()
#    return {
#        "sent": network.bytes_sent,
#        "recv": network.bytes_recv,
#    }

def get_uptime():
    uptime = int(time.time() - psutil.boot_time())

    days = uptime // 86400
    hours = (uptime % 86400) // 3600
    minutes = (uptime % 3600) // 60
    seconds = uptime % 60

    return f"{days}:{hours}:{minutes}:{seconds}"