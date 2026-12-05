import pynvml

def get_nvidia_info():

    pynvml.nvmlInit()

    gpu_list = []

    try:
        count = pynvml.nvmlDeviceGetCount()

        for i in range(count):

            handle = pynvml.nvmlDeviceGetHandleByIndex(i)

            name = pynvml.nvmlDeviceGetName(handle)

            utilization = pynvml.nvmlDeviceGetUtilizationRates(handle)

            memory = pynvml.nvmlDeviceGetMemoryInfo(handle)

            temperature = pynvml.nvmlDeviceGetTemperature(
                handle,
                pynvml.NVML_TEMPERATURE_GPU
            )

            gpu_list.append({
                "name": name,
                "usage": utilization.gpu,
                "memory_used": memory.used / (1024 ** 2),
                "memory_total": memory.total / (1024 ** 2),
                "temperature": temperature
            })

        return gpu_list

    finally:
        pynvml.nvmlShutdown()