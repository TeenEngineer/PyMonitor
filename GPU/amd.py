import amdsmi

def get_amd_info():

    amdsmi.amdsmi_init()

    gpu_list = []

    try:
        devices = amdsmi.amdsmi_get_processor_handles()

        for device in devices:

            name = amdsmi.amdsmi_get_gpu_asic_info(device)

            utilization = amdsmi.amdsmi_get_gpu_activity(device)

            memory = amdsmi.amdsmi_get_gpu_memory_usage(
                device,
                amdsmi.AmdSmiMemoryType.VRAM
            )

            temperature = amdsmi.amdsmi_get_temp_metric(
                device,
                amdsmi.AmdSmiTemperatureType.EDGE,
                amdsmi.AmdSmiTemperatureMetric.CURRENT
            )

            gpu_list.append({
                "name": name.get("market_name", "AMD GPU"),
                "usage": utilization["gfx_activity"],
                "memory_used": memory["used"],
                "memory_total": memory["total"],
                "temperature": temperature
            })

        return gpu_list

    finally:
        amdsmi.amdsmi_shut_down()