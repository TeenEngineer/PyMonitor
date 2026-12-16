def _nvidia():
    from GPU.nvidia import get_nvidia_info
    return get_nvidia_info()


def _amd():
    from GPU.amd import get_amd_info
    return get_amd_info()


def _windows():
    from GPU.windows import get_windows_gpu_info
    return get_windows_gpu_info()


# Tried in order. NVML and AMD SMI give the most detail (temperature too);
# the Windows counters work for any GPU, including AMD and Intel ones.
_BACKENDS = [("NVIDIA", _nvidia), ("AMD", _amd), ("Windows", _windows)]

# The backend that last worked, so it is tried first, and the ones that
# can't work on this PC (library or driver missing), so they aren't retried
# every second.
_working = None
_unavailable = set()


def get_gpu_info():
    global _working

    order = sorted(_BACKENDS, key=lambda backend: backend[0] != _working)
    for name, read in order:
        if name in _unavailable:
            continue
        try:
            gpu_list = read()
        except Exception as e:
            print(f"{name} GPU detection error:", e)
            if name != _working:
                _unavailable.add(name)
            continue
        if gpu_list:
            _working = name
            return gpu_list[0]
        _unavailable.add(name)

    return None
