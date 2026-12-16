import flet as ft
import flet_charts as fch
from pathlib import Path
from GPU.monitor import *
import asyncio
from GPU.detector import get_gpu_info

latest_total = 0.0
latest_cores = []

ICON_PATH = Path(__file__).parent / "icon.ico"

def main(page: ft.Page):
    #========================== MAIN FUNCTIONS ==========================
    show_per_core = False
    get_cpu_usage(False)
    get_cpu_usage(True)
    last_read, last_write = get_disk_io()

    async def monitor():
        global latest_total, latest_cores
        while True:
            # ====================== CPU MONITORING ======================
            global latest_total, latest_cores
            nonlocal last_read, last_write
            # DISK ACTIVITY
            current_read, current_write = get_disk_io()
            read_speed = (current_read - last_read) / (1024 * 1024)
            write_speed = (current_write - last_write) / (1024 * 1024)
            last_read, last_write = current_read, current_write

            disk_activity.value = f"R: {read_speed:.1f} MB/s | W: {write_speed:.1f} MB/s"

            # RAM
            percent = get_memory_usage()["percent"]
            total = int(get_memory_usage()["total"]/1024/1024)
            used = int(get_memory_usage()["used"]/1024/1024)
            ram_usage.value = f"{percent}% | {used}/{total} MB"

            # NETWORK I/O
            network = await asyncio.to_thread(get_network_usage)
            upload = network['upload']
            download = network['download']
            network_activity.value = f"Upload: {upload:.2f} Mbps | Download: {download:.2f} Mbps"

            # UPTIME
            uptime.value = get_uptime()

            latest_total = get_cpu_usage(False)
            latest_cores = get_cpu_usage(True)


            # CPU
            cpu_freq.value = str(get_cpu_freq()) + " GHz"

            if show_per_core:
                full_usage = ""
                last_index = len(latest_cores) -1
                for index, percentage in enumerate(latest_cores):
                    if index != last_index:
                        full_usage += str(index+1)+". "+str(percentage) + "%, "
                    else:
                        full_usage += str(index+1)+". "+str(percentage) + "%"

                cpu_usage.content.value = full_usage
            else:
                cpu_usage.content.value = str(latest_total) + "%"

            #========================= CPU/GPU MONITORING ===========================
            try:
                # Read hardware in background thread
                cpu, cpu_f, ram, gpu = await asyncio.to_thread(
                    read_metrics
                )

                # GPU INFO
                if gpu is not None:
                    gpu_usage.value = (f"GPU: {gpu['name']}\n"
                                       f"GPU Usage: {gpu['usage']}%\n"
                                       f"Temperature: {gpu['temperature']} °C\n"
                                       f"VRAM Used: {gpu['memory_used']:.0f} MB / "
                                       f"{gpu['memory_total']:.0f} MB")
                else:
                    gpu_usage.value = "GPU not detected"

                # CPU history
                cpu_values.append(cpu)
                del cpu_values[:-HISTORY]

                cpu_f_values.append(cpu_f)
                del cpu_f_values[:-HISTORY]

                # RAM history
                ram_values.append(ram)
                del ram_values[:-HISTORY]

                # GPU history
                if gpu is not None:

                    gpu_values.append(gpu["usage"])
                    del gpu_values[:-HISTORY]

                    gpu_name.value = f"GPU: {gpu['name']}"

                    gpu_usage_text.value = (
                        f"GPU Usage: {gpu['usage']}%"
                    )

                    gpu_temperature.value = (
                        f"Temperature: {gpu['temperature']} °C"
                    )

                    # NVIDIA values are in MB.
                    # AMD values need unit verification.
                    gpu_memory.value = (
                        f"VRAM Used: {gpu['memory_used']:.0f} MB / "
                        f"{gpu['memory_total']:.0f} MB"
                    )

                else:

                    gpu_name.value = "GPU not detected"
                    gpu_usage_text.value = "GPU Usage: N/A"
                    gpu_temperature.value = "Temperature: N/A"
                    gpu_memory.value = "VRAM: N/A"

                # Update CPU chart
                cpu_series.points = [
                    fch.LineChartDataPoint(i, value)
                    for i, value in enumerate(cpu_values)
                ]
                # Update CPU Frequency chart
                cpu_f_series.points = [
                    fch.LineChartDataPoint(i, value)
                    for i, value in enumerate(cpu_f_values)
                ]

                # Update RAM chart
                ram_series.points = [
                    fch.LineChartDataPoint(i, value)
                    for i, value in enumerate(ram_values)
                ]

                # Update GPU chart
                gpu_series.points = [
                    fch.LineChartDataPoint(i, value)
                    for i, value in enumerate(gpu_values)
                ]

                # Refresh interface
                page.update()

            except Exception as e:
                print("Monitoring error:", e)

            page.update()
            await asyncio.sleep(1)

    def show_cpu_activity(e):
        nonlocal show_per_core
        show_per_core = not show_per_core

    def change_page(e):
        selected = e.control.selected_index

        if selected==0:
            content.content = dashboard()
        elif selected==1:
            content.content = performance_page()

        page.update()

    #========================== PAGE SETTINGS ==========================
    page.title = "PyMonitor"
    page.window.icon = str(ICON_PATH.resolve())
    content = ft.Container(expand=True)
    page.window.width = 600
    page.window.height = 1000
    page.window.resizable = False
    page.window.maximizable = False
    page.scroll = ft.ScrollMode.AUTO

    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    disk_activity = ft.Text("", font_family="Sans-Serif", weight=ft.FontWeight.BOLD, size=40, color=ft.Colors.PRIMARY)
    cpu_usage = ft.TextButton(content=ft.Text(str(latest_total)+" %", font_family="Sans-Serif", weight=ft.FontWeight.BOLD, size=40),
                              on_click=show_cpu_activity,
                              style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)))
    cpu_freq = ft.Text("", font_family="Sans-Serif", weight=ft.FontWeight.BOLD, size=40, color=ft.Colors.PRIMARY)
    ram_usage = ft.Text("", font_family="Sans-Serif", weight=ft.FontWeight.BOLD, size=40, color=ft.Colors.PRIMARY)
    network_activity = ft.Text("", font_family="Sans-Serif", weight=ft.FontWeight.BOLD, size=25, color=ft.Colors.PRIMARY)
    gpu_usage = ft.Text("", font_family="Sans-Serif", weight=ft.FontWeight.BOLD, size=32, color=ft.Colors.PRIMARY)
    uptime = ft.Text("", font_family="Sans-Serif", weight=ft.FontWeight.BOLD, size=40, color=ft.Colors.PRIMARY)

    page.appbar = ft.AppBar(
    leading=ft.Icon(ft.Icons.MONITOR_HEART),
    title=ft.Text("PyMonitor", weight=ft.FontWeight.W_700),
    bgcolor=ft.Colors.SURFACE_CONTAINER,
    #actions=[
    #    ft.IconButton(ft.Icons.SEARCH),
    #    ft.IconButton(ft.Icons.MORE_VERT),
    #],
    )

    page.navigation_bar = ft.NavigationBar(
    destinations=[
        ft.NavigationBarDestination(icon=ft.Icons.DASHBOARD_ROUNDED, label="Dashboard"),
        ft.NavigationBarDestination(icon=ft.Icons.SHOW_CHART, label="Performance"),
        ],on_change=change_page
    )

    #========================== PAGES/FUNCTIONS ==========================

    def dashboard():
        return ft.Column([ft.Container(
                content=ft.Column([cpu_usage,ft.Text("CPU Usage", weight=ft.FontWeight.W_700, color=ft.Colors.BLACK, size=15)], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                bgcolor=ft.Colors.GREY_300,
                border_radius=15,
                padding=10,
            ),
            ft.Row([ft.Container(
                content=ft.Column(
                    [cpu_freq, ft.Text("CPU Frequency", weight=ft.FontWeight.W_700, color=ft.Colors.BLACK, size=15)],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                bgcolor=ft.Colors.GREY_300,
                border_radius=15,
                padding=10,
            ),
                ft.Container(
                    content=ft.Column(
                        [uptime,
                         ft.Text("Uptime", weight=ft.FontWeight.W_700, color=ft.Colors.BLACK, size=15)],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                    bgcolor=ft.Colors.GREY_300,
                    border_radius=15,
                    padding=10,
                )
            ],alignment=ft.CrossAxisAlignment.CENTER),
            ft.Container(
                content=ft.Column(
                    [disk_activity, ft.Text("Disk Activity", weight=ft.FontWeight.W_700, color=ft.Colors.BLACK, size=15)],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                bgcolor=ft.Colors.GREY_300,
                border_radius=15,
                padding=10,
            ),
            ft.Container(
                content=ft.Column(
                    [ram_usage,
                     ft.Text("RAM Usage", weight=ft.FontWeight.W_700, color=ft.Colors.BLACK, size=15)],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                bgcolor=ft.Colors.GREY_300,
                border_radius=15,
                padding=10,
            ),
            ft.Container(
                content=ft.Column(
                    [network_activity,
                     ft.Text("Network Activity", weight=ft.FontWeight.W_700, color=ft.Colors.BLACK, size=15)],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                bgcolor=ft.Colors.GREY_300,
                border_radius=15,
                padding=10,
            ),
            ft.Container(
                content=ft.Column(
                    [gpu_usage,
                     ft.Text("GPU Usage", weight=ft.FontWeight.W_700, color=ft.Colors.BLACK, size=15)],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                bgcolor=ft.Colors.GREY_300,
                border_radius=15,
                padding=10,
            )
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)

    # ========================== CHARTS SECTION ==========================

    HISTORY = 30

    cpu_values = [0] * HISTORY
    cpu_f_values = [0] * HISTORY
    ram_values = [0] * HISTORY
    gpu_values = [0] * HISTORY

    gpu_name = ft.Text("Detecting GPU...", weight=ft.FontWeight.W_700, color=ft.Colors.PRIMARY, size=15)
    gpu_usage_text = ft.Text("GPU Usage: N/A", weight=ft.FontWeight.W_700, color=ft.Colors.PRIMARY, size=15)
    gpu_temperature = ft.Text("Temperature: N/A", weight=ft.FontWeight.W_700, color=ft.Colors.PRIMARY, size=15)
    gpu_memory = ft.Text("VRAM: N/A", weight=ft.FontWeight.W_700, color=ft.Colors.PRIMARY, size=15)

    def create_chart(values, max_y=100):

        series = fch.LineChartData(
            color=ft.Colors.LIGHT_BLUE_400,
            points=[
                fch.LineChartDataPoint(i, value)
                for i, value in enumerate(values)
            ],
            stroke_width=3,
        )

        chart = fch.LineChart(
            data_series=[series],
            min_x=0,
            max_x=HISTORY - 1,
            min_y=0,
            max_y=max_y,
            expand=True,
        )

        return chart, series

    cpu_chart, cpu_series = create_chart(cpu_values)
    cpu_f_chart, cpu_f_series = create_chart(cpu_f_values, 6.3)
    ram_chart, ram_series = create_chart(ram_values)
    gpu_chart, gpu_series = create_chart(gpu_values)

    def performance_page():

        return ft.Column(
            controls=[

                ft.Text(
                    "Performance Monitor",
                    size=28,
                    weight="bold",
                ),

                # CPU CHART
                ft.Text(
                    "CPU Usage",
                    size=18,
                    weight="bold",
                ),

                ft.Container(
                    content=cpu_chart,
                    height=180,
                ),
                # CPU FREQUENCY CHART
                ft.Text(
                    "CPU Frequency",
                    size=18,
                    weight="bold",
                ),

                ft.Container(
                    content=cpu_f_chart,
                    height=180,
                ),

                # RAM CHART
                ft.Text(
                    "RAM Usage",
                    size=18,
                    weight="bold",
                ),

                ft.Container(
                    content=ram_chart,
                    height=180,
                ),

                # GPU INFORMATION
                ft.Divider(),

                ft.Text(
                    "GPU Monitoring",
                    size=22,
                    weight="bold",
                ),

                gpu_name,
                gpu_usage_text,
                gpu_temperature,
                gpu_memory,

                # GPU CHART
                ft.Container(
                    content=gpu_chart,
                    height=180,
                ),

            ],
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )

    def read_metrics():

        cpu = psutil.cpu_percent(interval=None)

        cpu_f = get_cpu_freq()

        ram = psutil.virtual_memory().percent

        gpu = get_gpu_info()

        return cpu, cpu_f, ram, gpu

    content.content = dashboard()

    page.add(content)
    page.run_task(monitor)
    page.update()

ft.run(main)