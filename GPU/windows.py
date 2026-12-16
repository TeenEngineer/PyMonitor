"""
Vendor-neutral GPU readings for Windows (NVIDIA, AMD and Intel alike).

Used when neither NVIDIA's NVML nor AMD SMI is available. The adapter list
(name, dedicated VRAM, LUID) comes from DXGI, and usage comes from the same
performance counters Task Manager reads. Windows doesn't expose GPU
temperature this way, so it is reported as None.
"""

import ctypes
import re
from ctypes import wintypes

import win32pdh

_DXGI_ADAPTER_FLAG_SOFTWARE = 0x2

# Vtable slots: IUnknown 0-2, IDXGIObject 3-6, IDXGIFactory 7-11,
# IDXGIFactory1.EnumAdapters1 = 12; IDXGIAdapter1.GetDesc1 = 10.
_ENUM_ADAPTERS1 = 12
_GET_DESC1 = 10
_RELEASE = 2


class _GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", ctypes.c_ulong),
        ("Data2", ctypes.c_ushort),
        ("Data3", ctypes.c_ushort),
        ("Data4", ctypes.c_ubyte * 8),
    ]


class _LUID(ctypes.Structure):
    _fields_ = [("LowPart", wintypes.DWORD), ("HighPart", wintypes.LONG)]


class _DXGI_ADAPTER_DESC1(ctypes.Structure):
    _fields_ = [
        ("Description", ctypes.c_wchar * 128),
        ("VendorId", ctypes.c_uint),
        ("DeviceId", ctypes.c_uint),
        ("SubSysId", ctypes.c_uint),
        ("Revision", ctypes.c_uint),
        ("DedicatedVideoMemory", ctypes.c_size_t),
        ("DedicatedSystemMemory", ctypes.c_size_t),
        ("SharedSystemMemory", ctypes.c_size_t),
        ("AdapterLuid", _LUID),
        ("Flags", ctypes.c_uint),
    ]


# {770aae78-f26f-4dba-a829-253c83d1b387}
_IID_IDXGIFactory1 = _GUID(
    0x770AAE78, 0xF26F, 0x4DBA, (ctypes.c_ubyte * 8)(0xA8, 0x29, 0x25, 0x3C, 0x83, 0xD1, 0xB3, 0x87)
)


def _com_method(obj, index, *argtypes):
    vtable = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    prototype = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *argtypes)
    return prototype(vtable[index])


def _release(obj):
    _com_method(obj, _RELEASE)(obj)


def _list_adapters():
    """Return the hardware GPUs as dicts with name, LUID and dedicated VRAM."""

    dxgi = ctypes.WinDLL("dxgi")
    factory = ctypes.c_void_p()
    hr = dxgi.CreateDXGIFactory1(ctypes.byref(_IID_IDXGIFactory1), ctypes.byref(factory))
    if hr != 0 or not factory:
        raise OSError(f"CreateDXGIFactory1 failed: 0x{hr & 0xFFFFFFFF:08X}")

    adapters = []
    try:
        enum_adapters = _com_method(
            factory, _ENUM_ADAPTERS1, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)
        )
        index = 0
        while True:
            adapter = ctypes.c_void_p()
            hr = enum_adapters(factory, index, ctypes.byref(adapter))
            if hr != 0:  # DXGI_ERROR_NOT_FOUND once past the last adapter
                break
            try:
                desc = _DXGI_ADAPTER_DESC1()
                get_desc = _com_method(
                    adapter, _GET_DESC1, ctypes.POINTER(_DXGI_ADAPTER_DESC1)
                )
                if get_desc(adapter, ctypes.byref(desc)) == 0 and not (
                    desc.Flags & _DXGI_ADAPTER_FLAG_SOFTWARE
                ):
                    luid = desc.AdapterLuid
                    adapters.append({
                        "name": desc.Description.strip(),
                        "luid": f"luid_0x{luid.HighPart & 0xFFFFFFFF:08x}"
                                f"_0x{luid.LowPart:08x}",
                        "memory_total": desc.DedicatedVideoMemory / (1024 ** 2),
                    })
            finally:
                _release(adapter)
            index += 1
    finally:
        _release(factory)

    return adapters


_LUID_RE = re.compile(r"luid_0x[0-9a-f]+_0x[0-9a-f]+", re.IGNORECASE)
_ENGINE_RE = re.compile(r"(luid_0x[0-9a-f]+_0x[0-9a-f]+_phys_\d+_eng_\d+)", re.IGNORECASE)


class WindowsGpuReader:
    """Reads GPU usage and VRAM usage from Windows performance counters."""

    def __init__(self):
        adapters = _list_adapters()
        if not adapters:
            raise RuntimeError("No hardware GPU found")

        # Report the GPU with the most dedicated memory: the discrete card on
        # machines that also have integrated graphics.
        self.adapter = max(adapters, key=lambda a: a["memory_total"])

        self.query = win32pdh.OpenQuery()
        self.engine_counter = win32pdh.AddEnglishCounter(
            self.query, r"\GPU Engine(*)\Utilization Percentage"
        )
        self.memory_counter = win32pdh.AddEnglishCounter(
            self.query, r"\GPU Adapter Memory(*)\Dedicated Usage"
        )
        # Utilization is a rate, so it needs a first sample to compare with.
        win32pdh.CollectQueryData(self.query)

    def _values(self, counter):
        try:
            return win32pdh.GetFormattedCounterArray(counter, win32pdh.PDH_FMT_DOUBLE)
        except win32pdh.error:
            return {}

    def read(self):
        win32pdh.CollectQueryData(self.query)
        luid = self.adapter["luid"]

        # Task Manager's figure: add up every process on each engine, then
        # take the busiest engine of the adapter.
        engines = {}
        for instance, value in self._values(self.engine_counter).items():
            match = _ENGINE_RE.search(instance)
            if match and match.group(1).lower().startswith(luid):
                key = match.group(1).lower()
                engines[key] = engines.get(key, 0.0) + value
        usage = min(100.0, max(engines.values(), default=0.0))

        memory_used = 0.0
        for instance, value in self._values(self.memory_counter).items():
            match = _LUID_RE.search(instance)
            if match and match.group(0).lower() == luid:
                memory_used += value / (1024 ** 2)

        return {
            "name": self.adapter["name"],
            "usage": round(usage),
            "memory_used": memory_used,
            "memory_total": self.adapter["memory_total"],
            "temperature": None,
        }


_reader = None


def get_windows_gpu_info():
    """Return a one-item list with the main GPU's readings, like the other backends."""

    global _reader
    if _reader is None:
        _reader = WindowsGpuReader()
    return [_reader.read()]
