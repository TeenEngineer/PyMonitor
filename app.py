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

    def gpu_temperature_text(gpu):
        if gpu.get("temperature") is None:
            return "Temperature: N/A"
        return f"Temperature: {gpu['temperature']} °C"

    def update_dashboard(cpu_total, cpu_cores, cpu_f, memory, network):
        nonlocal last_read, last_write
        # DISK ACTIVITY
        current_read, current_write = get_disk_io()
        read_speed = (current_read - last_read) / (1024 * 1024)
        write_speed = (current_write - last_write) / (1024 * 1024)
        last_read, last_write = current_read, current_write
        disk_activity.value = f"R: {read_speed:.1f} MB/s | W: {write_speed:.1f} MB/s"

        # RAM
        total = int(memory["total"] / 1024 / 1024)
        used = int(memory["used"] / 1024 / 1024)
        ram_usage.value = f"{memory['percent']}% | {used}/{total} MB"

        # NETWORK I/O
        network_activity.value = (f"Upload: {network['upload']:.2f} Mbps | "
                                  f"Download: {network['download']:.2f} Mbps")

        # UPTIME
        uptime.value = get_uptime()

        # CPU
        cpu_freq.value = f"{cpu_f} GHz"
        if show_per_core:
            cpu_usage.content.value = ", ".join(
                f"{index + 1}. {percentage}%" for index, percentage in enumerate(cpu_cores)
            )
        else:
            cpu_usage.content.value = f"{cpu_total}%"

    def update_gpu(gpu):
        if gpu is None:
            gpu_usage.value = "GPU not detected"
            gpu_name.value = "GPU not detected"
            gpu_usage_text.value = "GPU Usage: N/A"
            gpu_temperature.value = "Temperature: N/A"
            gpu_memory.value = "VRAM: N/A"
            return

        vram = (f"VRAM Used: {gpu['memory_used']:.0f} MB / "
                f"{gpu['memory_total']:.0f} MB")
        gpu_usage.value = (f"GPU: {gpu['name']}\n"
                           f"GPU Usage: {gpu['usage']}%\n"
                           f"{gpu_temperature_text(gpu)}\n"
                           f"{vram}")
        gpu_name.value = f"GPU: {gpu['name']}"
        gpu_usage_text.value = f"GPU Usage: {gpu['usage']}%"
        gpu_temperature.value = gpu_temperature_text(gpu)
        gpu_memory.value = vram

    def push(values, series, value):
        values.append(value)
        del values[:-HISTORY]
        series.points = [
            fch.LineChartDataPoint(i, v)
            for i, v in enumerate(values)
        ]

    def update_charts(cpu_total, cpu_f, memory, gpu):
        push(cpu_values, cpu_series, cpu_total)
        push(cpu_f_values, cpu_f_series, cpu_f)
        push(ram_values, ram_series, memory["percent"])
        push(gpu_values, gpu_series, gpu["usage"] if gpu is not None else 0)

    async def monitor():
        global latest_total, latest_cores
        while True:
            # Sample everything once per tick, and show the same sample on
            # the dashboard and the charts. (Sampling CPU usage twice in a
            # row makes the second reading ~0%.)
            try:
                latest_total = get_cpu_usage(False)
                latest_cores = get_cpu_usage(True)
                cpu_f = get_cpu_freq()
                memory = get_memory_usage()
                network = await asyncio.to_thread(get_network_usage)
                gpu = await asyncio.to_thread(get_gpu_info)
            except Exception as e:
                print("Monitoring error:", e)
                await asyncio.sleep(1)
                continue

            # Each part is updated on its own, so a problem in one
            # never stops the others from refreshing.
            for update in (
                lambda: update_dashboard(latest_total, latest_cores, cpu_f, memory, network),
                lambda: update_gpu(gpu),
                lambda: update_charts(latest_total, cpu_f, memory, gpu),
            ):
                try:
                    update()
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

    content.content = dashboard()

    page.add(content)
    page.run_task(monitor)
    page.update()

ft.run(main)