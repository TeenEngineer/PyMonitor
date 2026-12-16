def get_gpu_info():

    # Try NVIDIA
    try:
        from GPU.nvidia import get_nvidia_info

        gpu_list = get_nvidia_info()

        if gpu_list:
            return gpu_list[0]

    except Exception as e:
        print("NVIDIA detection error:", e)

    # Try AMD
    try:
        from GPU.amd import get_amd_info

        gpu_list = get_amd_info()

        if gpu_list:
            return gpu_list[0]

    except Exception as e:
        print("AMD detection error:", e)

    return None
