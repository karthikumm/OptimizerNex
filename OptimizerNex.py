import json
import re
import os
import platform
import ctypes
import subprocess
import sys
import tempfile
import webbrowser
import winreg
import tkinter as tk
from tkinter import ttk, messagebox
import xml.etree.ElementTree as ET

import psutil
import pystray
from PIL import Image


SUB_PROCESSOR = "54533251-82be-4824-96c1-47b60b740d00"
SUB_VIDEO = "7516b95f-f776-4464-8c53-06167f40cc99"
CPMINCORES = "0cc5b647-c1df-4637-891a-dec35c318583"
PROCTHROTTLEMIN = "893dee8e-2bef-41e0-89c6-b55d0929964c"
PROCTHROTTLEMAX = "bc5038f7-23e0-4960-96da-33abaf5935ec"
PERFBOOSTMODE = "be337238-0d82-4146-a960-4f3749d470c7"
DISPLAY_BRIGHTNESS = "aded5e82-b909-4619-9949-f5d71dac0bcb"
ADAPTIVE_BRIGHTNESS = "fbd9aa66-9553-4097-ba44-ed6e9d65eab8"
BALANCED_SCHEME_GUID = "381b4222-f694-41f0-9685-ff5bb260df2e"
OPTIMIZER_PROFILES = (
    "OptimizerNex High Performance",
    "OptimizerNex Low",
    "OptimizerNex Balanced",
)
BOOST_STATE_PATH = os.path.join(
    os.environ.get("LOCALAPPDATA")
    or os.path.join(os.path.expanduser("~"), "AppData", "Local"),
    "OptimizerNex",
    "dynamic-boost.json",
)
STARTUP_TASK_NAME = "OptimizerNex"

BLUE = "#8b2cff"
BLUE_DARK = "#b76cff"
BLUE_LIGHT = "#2a1742"
BORDER = "#3a3a43"
SURFACE = "#09090b"
TEXT = "#f5f2fa"
MUTED = "#aaa3b5"
WHITE = "#15151b"
FOREGROUND = "#ffffff"
GREEN = "#9b4dff"
GREEN_LIGHT = "#4c2875"


def resource_path(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def startup_task_command():
    executable, arguments, _working_directory = startup_task_action()
    return subprocess.list2cmdline([executable, *arguments])


def startup_task_action():
    if getattr(sys, "frozen", False):
        return sys.executable, ["--minimized"], os.path.dirname(sys.executable)
    else:
        return (
            sys.executable,
            [os.path.abspath(__file__), "--minimized"],
            os.path.dirname(os.path.abspath(__file__)),
        )


def startup_task_xml():
    username = os.environ.get("USERNAME")
    domain = os.environ.get("USERDOMAIN")
    if not username or not domain:
        raise RuntimeError("Could not determine the Windows user for startup.")

    namespace = "http://schemas.microsoft.com/windows/2004/02/mit/task"
    ET.register_namespace("", namespace)
    def task_tag(name):
        return f"{{{namespace}}}{name}"

    root = ET.Element(task_tag("Task"), {"version": "1.2"})
    registration = ET.SubElement(root, task_tag("RegistrationInfo"))
    ET.SubElement(registration, task_tag("Author")).text = (
        f"{domain}\\{username}"
    )

    triggers = ET.SubElement(root, task_tag("Triggers"))
    logon = ET.SubElement(triggers, task_tag("LogonTrigger"))
    ET.SubElement(logon, task_tag("Enabled")).text = "true"
    ET.SubElement(logon, task_tag("Delay")).text = "PT15S"

    principals = ET.SubElement(root, task_tag("Principals"))
    principal = ET.SubElement(
        principals, task_tag("Principal"), {"id": "Author"},
    )
    ET.SubElement(principal, task_tag("UserId")).text = (
        f"{domain}\\{username}"
    )
    ET.SubElement(principal, task_tag("LogonType")).text = "InteractiveToken"
    ET.SubElement(principal, task_tag("RunLevel")).text = "LeastPrivilege"

    settings = ET.SubElement(root, task_tag("Settings"))
    ET.SubElement(
        settings, task_tag("MultipleInstancesPolicy"),
    ).text = "IgnoreNew"
    ET.SubElement(
        settings, task_tag("DisallowStartIfOnBatteries"),
    ).text = "false"
    ET.SubElement(
        settings, task_tag("StopIfGoingOnBatteries"),
    ).text = "false"
    ET.SubElement(settings, task_tag("AllowStartOnDemand")).text = "true"
    ET.SubElement(settings, task_tag("StartWhenAvailable")).text = "true"
    ET.SubElement(settings, task_tag("Enabled")).text = "true"
    ET.SubElement(settings, task_tag("ExecutionTimeLimit")).text = "PT0S"
    ET.SubElement(settings, task_tag("Priority")).text = "7"

    executable, arguments, working_directory = startup_task_action()
    actions = ET.SubElement(root, task_tag("Actions"), {"Context": "Author"})
    execute = ET.SubElement(actions, task_tag("Exec"))
    ET.SubElement(execute, task_tag("Command")).text = executable
    ET.SubElement(execute, task_tag("Arguments")).text = subprocess.list2cmdline(
        arguments
    )
    ET.SubElement(
        execute, task_tag("WorkingDirectory"),
    ).text = working_directory
    return ET.tostring(root, encoding="utf-16", xml_declaration=True)


def register_startup_task():
    with tempfile.TemporaryDirectory(prefix="OptimizerNex-") as directory:
        xml_path = os.path.join(directory, "startup-task.xml")
        with open(xml_path, "wb") as task_file:
            task_file.write(startup_task_xml())
        result = subprocess.run(
            [
                "schtasks.exe",
                "/Create",
                "/TN",
                STARTUP_TASK_NAME,
                "/XML",
                xml_path,
                "/F",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=subprocess.CREATE_NO_WINDOW,
            check=False,
        )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(detail or "Could not register OptimizerNex at startup.")


def startup_task_exists():
    result = subprocess.run(
        ["schtasks.exe", "/Query", "/TN", STARTUP_TASK_NAME],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=subprocess.CREATE_NO_WINDOW,
        check=False,
    )
    return result.returncode == 0


def unregister_startup_task():
    result = subprocess.run(
        ["schtasks.exe", "/Delete", "/TN", STARTUP_TASK_NAME, "/F"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=subprocess.CREATE_NO_WINDOW,
        check=False,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(detail or "Could not disable startup.")


def enable_dpi_awareness():
    if os.name != "nt":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except (AttributeError, OSError):
            pass


def configure_ui_scale(root):
    try:
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        screen_scale = min(
            2.0,
            max(1.0, min(screen_width / 1920, screen_height / 1080)),
        )
        try:
            dpi = ctypes.windll.user32.GetDpiForSystem()
        except (AttributeError, OSError):
            dpi = 96
        dpi_scale = max(1.0, min(2.0, dpi / 96))
        desired = max(screen_scale, dpi_scale)
        root.tk.call("tk", "scaling", desired)
    except (AttributeError, OSError, ValueError, tk.TclError):
        pass


def run_powercfg(*args):
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    result = subprocess.run(
        ["powercfg.exe", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        startupinfo=startup,
        check=False,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(detail or f"powercfg exited with code {result.returncode}")
    return result.stdout


def get_power_schemes():
    output = run_powercfg("/list")
    schemes = []
    for match in re.finditer(
        r"Power Scheme GUID:\s*([0-9a-f-]+)\s*\(([^)]+)\)(\s*\*)?",
        output,
        re.IGNORECASE,
    ):
        schemes.append(
            {
                "guid": match.group(1),
                "name": match.group(2).strip(),
                "active": bool(match.group(3)),
            }
        )
    if not schemes:
        raise RuntimeError("No Windows power schemes were found.")
    return schemes


def get_active_scheme_guid():
    output = run_powercfg("/getactivescheme")
    match = re.search(r"GUID:\s*([0-9a-f-]+)", output, re.IGNORECASE)
    if not match:
        raise RuntimeError("Could not determine the active power scheme.")
    return match.group(1)


def parse_setting_values(output, setting_guid):
    headers = list(re.finditer(
        r"^\s*Power Setting GUID:\s*([0-9a-f-]+)",
        output,
        re.IGNORECASE | re.MULTILINE,
    ))
    setting_block = None
    for index, header in enumerate(headers):
        if header.group(1).lower() == setting_guid.lower():
            end = headers[index + 1].start() if index + 1 < len(headers) else len(output)
            setting_block = output[header.start():end]
            break
    if setting_block is None:
        return None
    pattern = (
        r"Current AC Power Setting Index:\s*0x([0-9a-f]+).*?"
        + r"Current DC Power Setting Index:\s*0x([0-9a-f]+)"
    )
    match = re.search(pattern, setting_block, re.IGNORECASE | re.DOTALL)
    if not match:
        return None
    return int(match.group(1), 16), int(match.group(2), 16)


def query_setting(scheme_guid, setting_guid):
    output = run_powercfg("/q", scheme_guid, SUB_PROCESSOR)
    return parse_setting_values(output, setting_guid)


def load_dynamic_boost_state():
    try:
        with open(BOOST_STATE_PATH, "r", encoding="utf-8") as state_file:
            state = json.load(state_file)
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Could not read Dynamic Boost settings: {error}")
    if not isinstance(state, dict):
        raise RuntimeError("Dynamic Boost settings file has an invalid format.")

    for guid, settings in state.items():
        if not isinstance(guid, str) or not isinstance(settings, dict):
            raise RuntimeError("Dynamic Boost settings file has an invalid format.")
        if set(settings) != {"parking", "minimum", "maximum"}:
            raise RuntimeError("Dynamic Boost settings file has an invalid format.")
        for name, values in list(settings.items()):
            if (
                not isinstance(values, list)
                or len(values) != 2
                or any(type(value) is not int or not 0 <= value <= 100
                       for value in values)
            ):
                raise RuntimeError("Dynamic Boost settings file has an invalid format.")
            settings[name] = tuple(values)
    return state


def save_dynamic_boost_state(state):
    if not state:
        try:
            os.remove(BOOST_STATE_PATH)
        except FileNotFoundError:
            return
        except OSError as error:
            raise RuntimeError(f"Could not clear Dynamic Boost settings: {error}")
        return

    directory = os.path.dirname(BOOST_STATE_PATH)
    temporary_path = None
    try:
        os.makedirs(directory, exist_ok=True)
        descriptor, temporary_path = tempfile.mkstemp(
            dir=directory,
            prefix="dynamic-boost-",
            suffix=".tmp",
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as state_file:
            json.dump(state, state_file)
        os.replace(temporary_path, BOOST_STATE_PATH)
    except OSError as error:
        if temporary_path and os.path.exists(temporary_path):
            try:
                os.remove(temporary_path)
            except OSError as cleanup_error:
                raise RuntimeError(
                    "Could not save Dynamic Boost settings, and could not "
                    f"remove the temporary file: {cleanup_error}"
                ) from error
        raise RuntimeError(f"Could not save Dynamic Boost settings: {error}")


def set_setting(scheme_guid, setting_guid, ac_value, dc_value):
    run_powercfg(
        "/setacvalueindex",
        scheme_guid,
        SUB_PROCESSOR,
        setting_guid,
        str(ac_value),
    )
    run_powercfg(
        "/setdcvalueindex",
        scheme_guid,
        SUB_PROCESSOR,
        setting_guid,
        str(dc_value),
    )


def set_subgroup_setting(
        scheme_guid, subgroup_guid, setting_guid, ac_value, dc_value):
    run_powercfg(
        "/setacvalueindex",
        scheme_guid,
        subgroup_guid,
        setting_guid,
        str(ac_value),
    )
    run_powercfg(
        "/setdcvalueindex",
        scheme_guid,
        subgroup_guid,
        setting_guid,
        str(dc_value),
    )


def ensure_optimizer_profiles():
    schemes = get_power_schemes()
    by_name = {scheme["name"]: scheme for scheme in schemes}
    profile_name_migration = {
        "OptimizerX High Performance": "OptimizerNex High Performance",
        "OptimizerX High": "OptimizerNex High Performance",
        "OptimizerX Low": "OptimizerNex Low",
        "OptimizerX Balanced": "OptimizerNex Balanced",
    }
    for old_name, new_name in profile_name_migration.items():
        old_scheme = by_name.pop(old_name, None)
        if old_scheme and new_name not in by_name:
            run_powercfg("/changename", old_scheme["guid"], new_name)
            old_scheme["name"] = new_name
            by_name[new_name] = old_scheme
    profile_defaults = {
        "OptimizerNex High Performance": (100, 100),
        "OptimizerNex Low": (5, 50),
        "OptimizerNex Balanced": (5, 100),
    }

    for name in OPTIMIZER_PROFILES:
        if name in by_name:
            continue
        output = run_powercfg("/duplicatescheme", BALANCED_SCHEME_GUID)
        match = re.search(
            r"Power Scheme GUID:\s*([0-9a-f-]+)",
            output,
            re.IGNORECASE,
        )
        if not match:
            raise RuntimeError(f"Could not create {name}.")
        guid = match.group(1)
        run_powercfg("/changename", guid, name)
        minimum, maximum = profile_defaults[name]
        set_setting(guid, CPMINCORES, 100, 100)
        set_setting(guid, PROCTHROTTLEMIN, minimum, minimum)
        set_setting(guid, PROCTHROTTLEMAX, maximum, maximum)
        scheme = {"guid": guid, "name": name, "active": False}
        schemes.append(scheme)
        by_name[name] = scheme

    high_profile = by_name["OptimizerNex High Performance"]
    set_subgroup_setting(
        high_profile["guid"],
        SUB_VIDEO,
        DISPLAY_BRIGHTNESS,
        100,
        100,
    )
    set_subgroup_setting(
        high_profile["guid"],
        SUB_VIDEO,
        ADAPTIVE_BRIGHTNESS,
        0,
        0,
    )

    optimizer_schemes = [by_name[name] for name in OPTIMIZER_PROFILES]
    other_schemes = [
        scheme for scheme in schemes
        if scheme["name"] not in OPTIMIZER_PROFILES
    ]
    return optimizer_schemes + other_schemes


class OptimizerNex(tk.Tk):
    def __init__(self, start_minimized=False):
        enable_dpi_awareness()
        super().__init__()
        configure_ui_scale(self)
        self.title("OptimizerNex - CPU Parking and Frequency Scaling")
        self.minsize(320, 260)
        self.resizable(True, True)
        self.configure(bg=SURFACE)
        self.protocol("WM_DELETE_WINDOW", self._hide_to_tray)

        self.schemes = []
        self.active_guid = ""
        self.tray_icon = None
        self.status_label = None
        self.freq_label = None
        self.core_label = None
        self.processor_label = None
        self.core_canvas = None
        self._core_canvas_requested_height = None
        self.core_bars = []
        self.profile_var = tk.StringVar()
        self.profile_display_var = tk.StringVar()
        self.parking_ac_var = tk.StringVar(value="enabled")
        self.parking_dc_var = tk.StringVar(value="enabled")
        self.scaling_ac_var = tk.StringVar(value="enabled")
        self.scaling_dc_var = tk.StringVar(value="enabled")
        self.parking_ac_percent = tk.StringVar(value="100")
        self.parking_dc_percent = tk.StringVar(value="100")
        self.scaling_ac_percent = tk.StringVar(value="5")
        self.scaling_dc_percent = tk.StringVar(value="5")
        self.dynamic_boost_var = tk.BooleanVar(value=True)
        self.notifications_var = tk.BooleanVar(value=True)
        self.show_park_var = tk.BooleanVar(value=True)
        self.startup_var = tk.BooleanVar(value=startup_task_exists())
        self._boost_saved = {}
        self._notification_active_guid = None
        self.profile_info_label = None
        self.remove_profile_button = None
        self.logo_image = None
        self.sidebar_logo_image = None
        self.body_canvas = None
        self.body_frame = None
        self.body_scrollbar = None
        self.body_window = None
        self.left_panel = None
        self.right_panel = None
        self.header = None
        self.header_title = None
        self.header_subtitle = None
        self.footer = None
        self.footer_buttons = {}
        self.setting_cards = None
        self.profile_row = None
        self.make_active_button = None
        self.profile_info_row = None
        self.checkbox_options = []
        self.cpu_row = None
        self.cpu_power_button = None
        self.metrics = None
        self._scroll_update_pending = False
        self._scroll_after_id = None

        self._configure_style()
        self._build_ui()
        try:
            self._start_tray_icon()
        except (OSError, RuntimeError) as error:
            messagebox.showerror("OptimizerNex", str(error))
        if start_minimized and self.tray_icon is not None:
            self.withdraw()
        self._load_schemes()
        self._refresh_status()
        self.bind("<Configure>", self._on_root_configure)
        self.bind("<Unmap>", self._on_root_unmap)
        self.after_idle(self._adapt_layout)
        self.after(100, self._set_windows_icon)
        self.after(500, self._set_windows_icon)

    def _start_tray_icon(self):
        if self.tray_icon is not None:
            return
        with Image.open(resource_path("logo.png")) as source:
            icon_image = source.convert("RGBA")
        icon_image.thumbnail((64, 64))
        menu = pystray.Menu(
            pystray.MenuItem("Open", self._on_tray_open, default=True),
            pystray.MenuItem("Exit", self._on_tray_exit),
        )
        icon = pystray.Icon(
            "OptimizerNex",
            icon_image,
            "OptimizerNex",
            menu,
        )
        icon.run_detached()
        self.tray_icon = icon

    def _hide_to_tray(self):
        try:
            self._start_tray_icon()
        except (OSError, RuntimeError) as error:
            messagebox.showerror("OptimizerNex", str(error))
            self.iconify()
            return
        self.withdraw()

    def _on_root_unmap(self, event):
        if event.widget is self and self.state() == "iconic":
            self.after_idle(self._hide_to_tray)

    def _on_tray_open(self, _icon, _item):
        self.after(0, self._show_from_tray)

    def _show_from_tray(self):
        self.deiconify()
        self.state("normal")
        self.lift()
        self.focus_force()

    def _on_tray_exit(self, _icon, _item):
        self.after(0, self._exit_application)

    def _exit_application(self):
        if self.tray_icon is not None:
            self.tray_icon.stop()
            self.tray_icon = None
        self.destroy()

    def _configure_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background=WHITE, foreground=TEXT,
                        font=("Segoe UI", 10))
        style.configure("TFrame", background=SURFACE)
        style.configure("Card.TFrame", background=WHITE, relief="flat")
        style.configure("Title.TLabel", background=WHITE, foreground=TEXT,
                        font=("Segoe UI", 15, "bold"))
        style.configure("Section.TLabel", background=WHITE, foreground=TEXT,
                        font=("Segoe UI", 11, "bold"))
        style.configure("Muted.TLabel", background=WHITE, foreground=MUTED,
                        font=("Segoe UI", 9))
        style.configure("TCheckbutton", background=WHITE, foreground=TEXT)
        style.configure("Card.TRadiobutton", background=WHITE,
                        foreground=TEXT, font=("Segoe UI", 9))
        style.configure("TNotebook", background=WHITE)
        style.configure("TNotebook.Tab", background=BLUE_LIGHT, foreground=TEXT,
                        padding=(12, 8))
        style.map("TNotebook.Tab", background=[("selected", WHITE)])
        style.configure("TEntry", fieldbackground=WHITE, foreground=TEXT,
                        insertcolor=TEXT, bordercolor=BORDER)

    def _build_ui(self):
        self.header = tk.Frame(self, bg=WHITE, height=58)
        self.header.pack(fill="x")
        self.header.pack_propagate(False)
        brand = tk.Frame(self.header, bg=WHITE, width=50, height=50)
        brand.pack(side="left", padx=(10, 12), pady=4)
        brand.pack_propagate(False)
        try:
            self.logo_image = tk.PhotoImage(file=resource_path("logo.png"))
            self.logo_image = self.logo_image.subsample(24, 24)
            tk.Label(brand, image=self.logo_image, bg=WHITE).place(
                relx=.5, rely=.5, anchor="center")
        except tk.TclError:
            pass
        header_text = tk.Frame(self.header, bg=WHITE)
        header_text.pack(side="left", fill="x", expand=True, pady=4)
        self.header_title = tk.Label(
            header_text,
            text="OptimizerNex",
            bg=WHITE,
            fg=TEXT,
            font=("Segoe UI", 16, "bold"),
        )
        self.header_title.pack(side="left")
        self.header_subtitle = tk.Label(
            header_text,
            text="CPU Parking and Frequency Scaling",
            bg=WHITE,
            fg=MUTED,
            font=("Segoe UI", 10),
        )
        self.header_subtitle.pack(side="left", padx=10)

        body = tk.Frame(self, bg=SURFACE)
        body.pack(fill="both", expand=True, padx=12, pady=(4, 8))
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=0)
        body.rowconfigure(0, weight=1)

        self.body_canvas = tk.Canvas(
            body,
            bg=SURFACE,
            highlightthickness=0,
            bd=0,
        )
        self.body_canvas.grid(row=0, column=0, sticky="nsew")
        self.body_scrollbar = ttk.Scrollbar(
            body,
            orient="vertical",
            command=self.body_canvas.yview,
        )
        self.body_canvas.configure(yscrollcommand=self.body_scrollbar.set)
        self.bind_all("<MouseWheel>", self._on_mousewheel)

        self.body_frame = tk.Frame(self.body_canvas, bg=SURFACE)
        self.body_window = self.body_canvas.create_window(
            (0, 0),
            window=self.body_frame,
            anchor="nw",
        )
        self.body_frame.bind("<Configure>", self._update_body_scroll)
        self.body_canvas.bind("<Configure>", self._on_body_canvas_configure)

        self.left_panel = tk.Frame(self.body_frame, bg=SURFACE)
        self.right_panel = tk.Frame(self.body_frame, bg=SURFACE)
        self._build_settings_panel(self.left_panel)
        self._build_status_panel(self.right_panel)

        self.footer = tk.Frame(self, bg=SURFACE, height=56)
        self.footer.pack(
            fill="x",
            padx=12,
            pady=(0, 8),
            side="bottom",
            before=body,
        )
        self.footer.pack_propagate(False)
        self.footer_buttons = {
            "power": self._button(
                self.footer, "Power Options", self._open_power_options,
                outline=True,
            ),
            "copyright": self._button(
                self.footer, "Copyright", self._open_copyright, outline=True,
            ),
            "cancel": self._button(
                self.footer, "Cancel", self._hide_to_tray, outline=True,
            ),
            "ok": self._button(self.footer, "OK", self._apply_and_close),
            "apply": self._button(
                self.footer, "Apply", self._apply_settings,
            ),
        }

        self.update_idletasks()
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        available_width = max(320, screen_width - 16)
        available_height = max(260, screen_height - 48)
        self.minsize(min(320, available_width), min(260, available_height))
        if screen_width <= 1280:
            target_width = available_width
        else:
            target_width = min(
                available_width,
                max(1280, int(available_width * 0.75)),
            )
        if screen_height <= 800:
            target_height = available_height
        else:
            target_height = min(
                available_height,
                max(800, int(available_height * 0.75)),
            )
        x = (screen_width - target_width) // 2
        y = (screen_height - target_height) // 2
        self.geometry(
            f"{target_width}x{target_height}+{max(0, x)}+{max(0, y)}"
        )
        self._adapt_footer()

    def _on_root_configure(self, event):
        if event.widget is self:
            self.after_idle(self._adapt_layout)

    def _on_body_canvas_configure(self, event=None):
        self._adapt_layout()
        self._update_body_scroll(event)

    def _adapt_layout(self):
        if self.body_canvas is None or self.body_frame is None:
            return
        available_width = self.body_canvas.winfo_width()
        if available_width <= 1:
            return

        self._adapt_header(available_width)
        self._adapt_footer()
        stacked = available_width < 1100
        self._adapt_settings(
            available_width if stacked else int(available_width * .55),
        )
        self._adapt_metrics(
            available_width if stacked else int(available_width * .45),
        )
        self.left_panel.grid_forget()
        self.right_panel.grid_forget()
        if stacked:
            self.body_frame.grid_columnconfigure(0, weight=1)
            self.body_frame.grid_columnconfigure(1, weight=0)
            self.body_frame.grid_rowconfigure(0, weight=0)
            self.body_frame.grid_rowconfigure(1, weight=0)
            self.left_panel.grid(
                row=0,
                column=0,
                sticky="ew",
                pady=(0, 8),
            )
            self.right_panel.grid(
                row=1,
                column=0,
                sticky="ew",
                pady=(8, 0),
            )
        else:
            self.body_frame.grid_columnconfigure(0, weight=55)
            self.body_frame.grid_columnconfigure(1, weight=45)
            self.body_frame.grid_rowconfigure(0, weight=1)
            self.body_frame.grid_rowconfigure(1, weight=0)
            self.left_panel.grid(
                row=0,
                column=0,
                sticky="nsew",
                padx=(0, 8),
            )
            self.right_panel.grid(
                row=0,
                column=1,
                sticky="nsew",
                padx=(8, 0),
            )
        self._update_body_scroll()

    def _adapt_header(self, available_width):
        if self.header is None:
            return
        self.header_title.pack_forget()
        self.header_subtitle.pack_forget()
        if available_width < 620:
            self.header.configure(height=82)
            self.header_title.pack(side="top", anchor="w")
            self.header_subtitle.configure(wraplength=max(180, available_width - 80))
            self.header_subtitle.pack(side="top", anchor="w", padx=0)
        else:
            self.header.configure(height=58)
            self.header_subtitle.configure(wraplength=0)
            self.header_title.pack(side="left")
            self.header_subtitle.pack(side="left", padx=10)

    def _adapt_footer(self):
        if self.footer is None:
            return
        width = self.winfo_width()
        for button in self.footer_buttons.values():
            manager = button.winfo_manager()
            if manager == "pack":
                button.pack_forget()
            elif manager == "grid":
                button.grid_forget()
        if width < 640:
            self.footer.configure(height=88)
            for column in range(3):
                self.footer.columnconfigure(column, weight=1)
            for row in range(2):
                self.footer.rowconfigure(row, weight=1)
            self.footer_buttons["power"].grid(
                row=0, column=0, sticky="w",
            )
            self.footer_buttons["copyright"].grid(
                row=0, column=1, sticky="w",
            )
            self.footer_buttons["cancel"].grid(
                row=1, column=0, sticky="e", padx=(0, 8),
            )
            self.footer_buttons["ok"].grid(
                row=1, column=1, sticky="e", padx=(0, 8),
            )
            self.footer_buttons["apply"].grid(
                row=1, column=2, sticky="e",
            )
        else:
            self.footer.configure(height=56)
            self.footer_buttons["power"].pack(side="left")
            self.footer_buttons["copyright"].pack(
                side="left", padx=(8, 0),
            )
            self.footer_buttons["cancel"].pack(
                side="right", padx=(8, 0),
            )
            self.footer_buttons["ok"].pack(side="right", padx=(8, 0))
            self.footer_buttons["apply"].pack(side="right")

    def _adapt_settings(self, available_width):
        if self.setting_cards is None:
            return
        columns = 1 if available_width < 560 else 2
        for column in range(2):
            self.setting_cards.columnconfigure(
                column, weight=1 if column < columns else 0,
            )
        for index, card in enumerate(self.setting_cards.winfo_children()):
            row, column = divmod(index, 2)
            card.grid_configure(
                row=row * 2 + column if columns == 1 else row,
                column=0 if columns == 1 else column,
            )
        for row in range(4):
            self.setting_cards.rowconfigure(row, weight=0)
        compact = available_width < 520
        if self.profile_row is not None:
            self.profile_combo.pack_forget()
            self.make_active_button.pack_forget()
            if compact:
                self.profile_combo.pack(side="top", fill="x")
                self.make_active_button.pack(
                    side="top", anchor="e", pady=(4, 0),
                )
            else:
                self.profile_combo.pack(side="left", fill="x", expand=True)
                self.make_active_button.pack(
                    side="left", padx=(10, 0),
                )
        if self.profile_info_row is not None:
            self.profile_info_label.configure(
                wraplength=max(120, available_width - 110),
            )
            self.profile_info_label.pack_forget()
            self.remove_profile_button.pack_forget()
            is_optimizer_profile = self.profile_var.get() in OPTIMIZER_PROFILES
            if compact:
                self.profile_info_label.pack(anchor="w", fill="x")
                if is_optimizer_profile:
                    self.remove_profile_button.pack(
                        anchor="w", pady=(2, 0),
                    )
            else:
                self.profile_info_label.pack(side="left")
                if is_optimizer_profile:
                    self.remove_profile_button.pack(
                        side="left", padx=(5, 0),
                    )
        for checkbox in self.checkbox_options:
            checkbox.configure(wraplength=max(160, available_width - 70))
        if self.processor_label is not None:
            self.processor_label.configure(
                wraplength=max(160, available_width - 48),
            )
        if self.cpu_row is not None and self.cpu_power_button is not None:
            self.cpu_power_button.pack_forget()
            self.cpu_power_button.pack(
                side="bottom" if compact else "right",
                anchor="e",
            )

    def _adapt_metrics(self, available_width):
        if self.status_label is not None:
            self.status_label.configure(
                wraplength=max(160, available_width - 44),
            )
        if self.metrics is None or self.freq_label is None or self.core_label is None:
            return
        self.freq_label.pack_forget()
        self.core_label.pack_forget()
        if available_width < 520:
            self.freq_label.pack(side="top", anchor="w")
            self.core_label.pack(side="top", anchor="w", padx=0)
        else:
            self.freq_label.pack(side="left")
            self.core_label.pack(side="left", padx=(22, 0))

    def _update_body_scroll(self, _event=None):
        if self._scroll_update_pending:
            return
        self._scroll_update_pending = True
        if self._scroll_after_id is not None:
            try:
                self.after_cancel(self._scroll_after_id)
            except (tk.TclError, ValueError):
                pass
        self._scroll_after_id = self.after(
            25,
            self._finish_body_scroll_update,
        )

    def _finish_body_scroll_update(self):
        self._scroll_after_id = None
        self._scroll_update_pending = False
        if self.body_canvas is None or self.body_frame is None:
            return
        try:
            canvas_width = self.body_canvas.winfo_width()
            canvas_height = self.body_canvas.winfo_height()
        except tk.TclError:
            return
        if canvas_width <= 1 or canvas_height <= 1:
            return

        try:
            self.body_canvas.itemconfigure(
                self.body_window,
                width=canvas_width,
            )
            self.body_frame.update_idletasks()
            content_height = self.body_frame.winfo_reqheight()
            self.body_canvas.configure(
                scrollregion=(0, 0, canvas_width, content_height),
            )
        except tk.TclError:
            return

        if content_height > canvas_height + 2:
            self.body_scrollbar.grid(row=0, column=1, sticky="ns")
        else:
            self.body_scrollbar.grid_remove()
            self.body_canvas.yview_moveto(0)

    def _on_mousewheel(self, event):
        if self.body_canvas is None:
            return
        canvas_left = self.body_canvas.winfo_rootx()
        canvas_top = self.body_canvas.winfo_rooty()
        if not (
            canvas_left <= event.x_root < canvas_left + self.body_canvas.winfo_width()
            and canvas_top <= event.y_root < canvas_top + self.body_canvas.winfo_height()
        ):
            return
        self.body_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        return "break"

    def _build_settings_panel(self, parent):
        panel = tk.Frame(parent, bg=WHITE, highlightbackground=BORDER,
                         highlightthickness=1)
        panel.pack(fill="both", expand=True)

        tk.Label(panel, text="CPU Settings for Power Profile ...",
                 bg=WHITE, fg=TEXT, font=("Segoe UI", 11, "bold")).pack(
                     anchor="w", padx=16, pady=(14, 8))

        self.profile_row = tk.Frame(panel, bg=WHITE)
        self.profile_row.pack(fill="x", padx=16)
        self.profile_combo = tk.Menubutton(
            self.profile_row,
            textvariable=self.profile_display_var,
            relief="solid",
            bd=1,
            bg=WHITE,
            fg=TEXT,
            activebackground=BLUE_LIGHT,
            activeforeground=BLUE_DARK,
            disabledforeground=MUTED,
            font=("Segoe UI", 10, "bold"),
            anchor="w",
            padx=10,
            pady=8,
            cursor="hand2",
            indicatoron=False,
            direction="below",
        )
        self.profile_combo.configure(highlightbackground=BLUE,
                                     highlightcolor=BLUE,
                                     highlightthickness=1)
        self.profile_combo.pack(side="left", fill="x", expand=True)
        self.profile_menu = tk.Menu(
            self.profile_combo,
            tearoff=0,
            bg=WHITE,
            fg=TEXT,
            activebackground=BLUE,
            activeforeground=FOREGROUND,
            selectcolor=BLUE,
            bd=1,
            relief="solid",
            font=("Segoe UI", 10),
        )
        self.profile_combo.configure(menu=self.profile_menu)
        self.make_active_button = self._button(
            self.profile_row, "Make active", self._make_active,
            outline=True,
        )
        self.make_active_button.pack(side="left", padx=(10, 0))

        cards = tk.Frame(panel, bg=WHITE)
        self.setting_cards = cards
        cards.pack(fill="x", padx=16, pady=14)
        for column in range(2):
            cards.columnconfigure(column, weight=1)
        self._setting_card(cards, "Parking AC", self.parking_ac_var,
                           self.parking_ac_percent, 0, 0)
        self._setting_card(cards, "Parking DC", self.parking_dc_var,
                           self.parking_dc_percent, 0, 1)
        self._setting_card(cards, "Freq Scaling AC", self.scaling_ac_var,
                           self.scaling_ac_percent, 1, 0)
        self._setting_card(cards, "Freq Scaling DC", self.scaling_dc_var,
                           self.scaling_dc_percent, 1, 1)

        info = tk.Frame(panel, bg=BLUE_LIGHT)
        info.pack(fill="x", padx=16, pady=(4, 14))
        self.profile_info_row = tk.Frame(info, bg=BLUE_LIGHT)
        self.profile_info_row.pack(fill="x", padx=12, pady=(8, 4))
        self.profile_info_label = tk.Label(
            self.profile_info_row,
            text="OptimizerNex profile is installed.",
            bg=BLUE_LIGHT,
            fg=TEXT,
            font=("Segoe UI", 9, "bold"),
        )
        self.profile_info_label.pack(side="left")
        self.remove_profile_button = tk.Button(
            self.profile_info_row,
            text="Remove",
            command=self._remove_selected_profile,
            bg=BLUE_LIGHT,
            fg=BLUE_DARK,
            activebackground=BLUE,
            activeforeground=FOREGROUND,
            relief="flat",
            bd=0,
            highlightthickness=0,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2",
            padx=4,
            pady=0,
        )
        self.remove_profile_button.pack(side="left", padx=(5, 0))
        options = tk.Frame(info, bg=BLUE_LIGHT)
        options.pack(fill="x", padx=12, pady=(0, 6))
        checkbox_options = (
            ("Dynamic Boost enabled", self.dynamic_boost_var,
             self._toggle_dynamic_boost),
            ("Show power plan change notifications", self.notifications_var,
             self._toggle_notifications),
            ("Show park settings in Windows Power Options", self.show_park_var,
             self._toggle_park_settings),
            ("Start OptimizerNex at sign-in", self.startup_var,
             self._toggle_startup),
        )
        for text, variable, command in checkbox_options:
            checkbox = tk.Checkbutton(
                options,
                text=text,
                variable=variable,
                command=command,
                bg=BLUE_LIGHT,
                fg=TEXT,
                activebackground=BLUE_LIGHT,
                activeforeground=TEXT,
                selectcolor=BLUE,
                relief="flat",
                bd=0,
                highlightthickness=0,
                font=("Segoe UI", 8),
            )
            checkbox.pack(anchor="w")
            self.checkbox_options.append(checkbox)

        self.cpu_row = tk.Frame(panel, bg=WHITE)
        self.cpu_row.pack(fill="x", padx=16, pady=(0, 14))
        self.processor_label = tk.Label(self.cpu_row, text="Detecting processor...",
                                        bg=WHITE, fg=TEXT,
                                        font=("Segoe UI", 9, "bold"))
        self.processor_label.pack(anchor="w")
        self.core_count_label = tk.Label(self.cpu_row, text="Total cores: --",
                                         bg=WHITE, fg=MUTED,
                                         font=("Segoe UI", 9))
        self.core_count_label.pack(anchor="w", pady=(2, 0))
        self.cpu_power_button = self._button(
            self.cpu_row, "Power Options", self._open_power_options,
            outline=True,
        )
        self.cpu_power_button.pack(side="right")

    def _setting_card(self, parent, title, enabled_var, percent_var, row, column):
        card = tk.Frame(parent, bg=WHITE, highlightbackground=BORDER,
                        highlightthickness=1)
        card.grid(row=row, column=column, sticky="nsew", padx=6, pady=6)
        tk.Label(card, text=title, bg=WHITE, fg=TEXT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=14,
                                                      pady=(12, 8))
        for text, value in (("Enabled", "enabled"), ("Disabled", "disabled")):
            tk.Radiobutton(
                card,
                text=text,
                variable=enabled_var,
                value=value,
                bg=WHITE,
                fg=TEXT,
                activebackground=BLUE_LIGHT,
                activeforeground=TEXT,
                selectcolor=BLUE,
                relief="flat",
                bd=0,
                highlightthickness=0,
                font=("Segoe UI", 9),
                cursor="hand2",
            ).pack(anchor="w", padx=14)
        value_row = tk.Frame(card, bg=WHITE)
        value_row.pack(anchor="w", padx=14, pady=(8, 12))
        entry = tk.Entry(
            value_row,
            textvariable=percent_var,
            width=6,
            justify="center",
            bg=WHITE,
            fg=TEXT,
            insertbackground=TEXT,
            relief="solid",
            bd=1,
            highlightbackground=BORDER,
            highlightcolor=BLUE,
            highlightthickness=1,
            font=("Segoe UI", 9),
        )
        entry.pack(side="left")
        tk.Label(value_row, text="%", bg=WHITE, fg=TEXT,
                 font=("Segoe UI", 9)).pack(side="left", padx=(4, 0))

    def _build_status_panel(self, parent):
        panel = tk.Frame(parent, bg=WHITE, highlightbackground=BORDER,
                         highlightthickness=1)
        panel.pack(fill="both", expand=True)
        tk.Label(panel, text="Current System Power Status", bg=WHITE, fg=TEXT,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=16,
                                                      pady=(14, 8))
        self.status_label = tk.Label(panel, text="Detecting...", bg=WHITE,
                                     fg=TEXT, font=("Segoe UI", 16, "bold"))
        self.status_label.pack(anchor="w", padx=16)

        self.metrics = tk.Frame(panel, bg=WHITE)
        self.metrics.pack(anchor="w", padx=16, pady=(14, 12))
        self.freq_label = tk.Label(self.metrics, text="0.00 GHz", bg=WHITE,
                                   fg=TEXT, font=("Segoe UI", 22, "bold"))
        self.freq_label.pack(side="left")
        self.core_label = tk.Label(self.metrics, text="0 of 0 cores", bg=WHITE,
                                   fg=TEXT, font=("Segoe UI", 22, "bold"))
        self.core_label.pack(side="left", padx=(22, 0))

        graph = tk.Frame(panel, bg=WHITE)
        graph.pack(fill="both", expand=True, padx=16, pady=(4, 16))
        tk.Label(graph, text="CPU % / Parking Status", bg=WHITE, fg=TEXT,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 6))
        self.core_canvas = tk.Canvas(graph, bg=WHITE,
                                     highlightbackground=BORDER,
                                     highlightthickness=1)
        self.core_canvas.pack(fill="both", expand=True)
        self.core_canvas.bind("<Configure>", lambda _event: self._draw_core_bars())

    def _button(self, parent, text, command, outline=False):
        bg = WHITE if outline else BLUE
        fg = BLUE_DARK if outline else FOREGROUND
        button = tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=BLUE_LIGHT,
            activeforeground=BLUE_DARK,
            relief="flat",
            bd=0,
            highlightthickness=0,
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=5,
            cursor="hand2",
        )
        button.configure(highlightbackground=BLUE, highlightthickness=1)
        return button

    def _set_windows_icon(self):
        icon_path = resource_path("logo.ico")
        try:
            self.iconbitmap(icon_path)
            self.iconphoto(True, self.logo_image)
        except tk.TclError:
            pass

        user32 = ctypes.windll.user32
        user32.GetAncestor.restype = ctypes.c_void_p
        user32.LoadImageW.argtypes = [
            ctypes.c_void_p,
            ctypes.c_wchar_p,
            ctypes.c_uint,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_uint,
        ]
        user32.LoadImageW.restype = ctypes.c_void_p
        user32.SendMessageW.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint,
            ctypes.c_size_t,
            ctypes.c_void_p,
        ]
        user32.SendMessageW.restype = ctypes.c_ssize_t
        user32.SetClassLongPtrW.argtypes = [
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.c_void_p,
        ]
        user32.SetClassLongPtrW.restype = ctypes.c_void_p
        hwnd = user32.GetAncestor(self.winfo_id(), 2)
        if not hwnd:
            return
        image_icon = 1
        load_from_file = 0x10
        default_size = 0x40
        hicon = user32.LoadImageW(
            None,
            icon_path,
            image_icon,
            0,
            0,
            load_from_file | default_size,
        )
        if not hicon:
            return
        wm_seticon = 0x80
        user32.SendMessageW(hwnd, wm_seticon, 0, hicon)
        user32.SendMessageW(hwnd, wm_seticon, 1, hicon)
        user32.SetClassLongPtrW(hwnd, -14, hicon)
        user32.SetClassLongPtrW(hwnd, -34, hicon)

    def _load_schemes(self):
        try:
            self._boost_saved = load_dynamic_boost_state()
            self.schemes = ensure_optimizer_profiles()
            if self._boost_saved:
                self._restore_legacy_dynamic_settings()
            self.active_guid = get_active_scheme_guid()
            names = [scheme["name"] for scheme in self.schemes]
            self.profile_menu.delete(0, "end")
            for name in names:
                self.profile_menu.add_command(
                    label=name,
                    command=lambda selected=name: self._select_profile(selected),
                )
            active = next(
                (scheme for scheme in self.schemes
                 if scheme["guid"].lower() == self.active_guid.lower()),
                None,
            )
            if active:
                self._set_profile_name(active["name"])
            else:
                self._set_profile_name("OptimizerNex High Performance")
            self._load_profile_settings()
            self._update_processor_label()
            self._notification_active_guid = get_active_scheme_guid()
            self._apply_dynamic_boost()
            self._apply_park_visibility()
        except (RuntimeError, OSError) as error:
            messagebox.showerror("OptimizerNex", str(error))

    def _selected_scheme(self):
        name = self.profile_var.get()
        for scheme in self.schemes:
            if scheme["name"] == name:
                return scheme
        raise RuntimeError("Select a valid Windows power scheme.")

    def _set_profile_name(self, name):
        self.profile_var.set(name)
        self.profile_display_var.set(f"{name}  \u25be")
        if self.profile_info_label is not None:
            is_optimizer_profile = name in OPTIMIZER_PROFILES
            self.profile_info_label.configure(
                text=f"{name} profile is installed."
                if is_optimizer_profile
                else "Windows power profile selected."
            )
            if is_optimizer_profile:
                self.remove_profile_button.pack(
                    side="left", padx=(5, 0))
            else:
                self.remove_profile_button.pack_forget()
            self.after_idle(self._adapt_layout)

    def _select_profile(self, name):
        self._set_profile_name(name)
        try:
            self._load_profile_settings()
            self._apply_dynamic_boost()
        except (RuntimeError, OSError) as error:
            messagebox.showerror("OptimizerNex", str(error))

    def _refresh_profile_menu(self):
        self.profile_menu.delete(0, "end")
        for scheme in self.schemes:
            self.profile_menu.add_command(
                label=scheme["name"],
                command=lambda selected=scheme["name"]:
                    self._select_profile(selected),
            )

    def _remove_selected_profile(self):
        try:
            scheme = self._selected_scheme()
            if scheme["name"] not in OPTIMIZER_PROFILES:
                messagebox.showinfo(
                    "OptimizerNex",
                    "Only OptimizerNex profiles can be removed.",
                )
                return
            if not messagebox.askyesno(
                    "OptimizerNex",
                    f"Remove {scheme['name']} from Windows?",
            ):
                return
            was_active = scheme["guid"].lower() == self.active_guid.lower()
            fallback = next(
                (item for item in self.schemes
                 if item["name"] in OPTIMIZER_PROFILES
                 and item["guid"] != scheme["guid"]),
                None,
            )
            if was_active and fallback:
                run_powercfg("/setactive", fallback["guid"])
                self.active_guid = fallback["guid"]
            run_powercfg("/delete", scheme["guid"])
            self.schemes.remove(scheme)
            self._refresh_profile_menu()
            if fallback:
                self._set_profile_name(fallback["name"])
                self._load_profile_settings()
                self._apply_dynamic_boost()
            messagebox.showinfo(
                "OptimizerNex",
                f"{scheme['name']} was removed.",
            )
        except (RuntimeError, OSError, ValueError) as error:
            messagebox.showerror("OptimizerNex", str(error))

    def _load_profile_settings(self):
        scheme = self._selected_scheme()
        parking = query_setting(scheme["guid"], CPMINCORES)
        scaling = query_setting(scheme["guid"], PROCTHROTTLEMIN)
        if parking is None:
            raise RuntimeError(
                f"Could not read core parking settings for {scheme['name']}."
            )
        if scaling is None:
            raise RuntimeError(
                f"Could not read frequency scaling settings for {scheme['name']}."
            )
        self._set_parking_vars(*parking)
        self._set_scaling_vars(*scaling)

    def _toggle_dynamic_boost(self):
        try:
            self._apply_dynamic_boost()
        except (RuntimeError, OSError) as error:
            messagebox.showerror("OptimizerNex", str(error))

    def _apply_dynamic_boost(self):
        scheme = self._selected_scheme()
        mode = 1 if self.dynamic_boost_var.get() else 0
        set_setting(scheme["guid"], PERFBOOSTMODE, mode, mode)
        if scheme["guid"].lower() == self.active_guid.lower():
            run_powercfg("/setactive", scheme["guid"])

    def _restore_legacy_dynamic_settings(self):
        settings = (
            ("parking", CPMINCORES),
            ("minimum", PROCTHROTTLEMIN),
            ("maximum", PROCTHROTTLEMAX),
        )
        existing_guids = {scheme["guid"].lower() for scheme in self.schemes}
        for guid, saved in self._boost_saved.items():
            if guid.lower() not in existing_guids:
                continue
            for name, setting_guid in settings:
                values = saved[name]
                set_setting(guid, setting_guid, *values)
        save_dynamic_boost_state({})
        self._boost_saved.clear()

    def _toggle_notifications(self):
        if self.notifications_var.get():
            self._show_notification("Power plan notifications enabled")

    def _show_notification(self, message):
        try:
            if self.tray_icon is not None:
                notify = getattr(self.tray_icon, "notify", None)
                if notify is not None:
                    notify(message, "OptimizerNex")
        except (AttributeError, OSError, RuntimeError) as error:
            messagebox.showerror("OptimizerNex", str(error))

    def _toggle_startup(self):
        try:
            if self.startup_var.get():
                register_startup_task()
                messagebox.showinfo(
                    "OptimizerNex",
                    "OptimizerNex will start at Windows sign-in.",
                )
            else:
                unregister_startup_task()
                messagebox.showinfo(
                    "OptimizerNex",
                    "Startup at Windows sign-in was disabled.",
                )
        except (OSError, RuntimeError) as error:
            self.startup_var.set(startup_task_exists())
            messagebox.showerror("OptimizerNex", str(error))

    def _toggle_park_settings(self):
        try:
            self._apply_park_visibility()
        except (RuntimeError, OSError) as error:
            messagebox.showerror("OptimizerNex", str(error))

    def _apply_park_visibility(self):
        attribute = "2" if self.show_park_var.get() else "1"
        key = (
            r"HKLM\SYSTEM\CurrentControlSet\Control\Power\PowerSettings"
            rf"\{SUB_PROCESSOR}\{CPMINCORES}"
        )
        result = subprocess.run(
            [
                "reg.exe",
                "add",
                key,
                "/v",
                "Attributes",
                "/t",
                "REG_DWORD",
                "/d",
                attribute,
                "/f",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout).strip()
            raise RuntimeError(detail or "Could not change park setting visibility.")

    def _set_parking_vars(self, ac, dc):
        self.parking_ac_var.set("enabled" if ac < 100 else "disabled")
        self.parking_dc_var.set("enabled" if dc < 100 else "disabled")
        self.parking_ac_percent.set(str(max(0, min(100, 100 - ac))))
        self.parking_dc_percent.set(str(max(0, min(100, 100 - dc))))

    def _set_scaling_vars(self, ac, dc):
        self.scaling_ac_var.set("enabled" if ac < 100 else "disabled")
        self.scaling_dc_var.set("enabled" if dc < 100 else "disabled")
        self.scaling_ac_percent.set(str(ac))
        self.scaling_dc_percent.set(str(dc))

    def _parse_percent(self, value, label):
        try:
            percent = int(value)
        except ValueError:
            raise RuntimeError(f"{label} must be a whole number from 0 to 100.")
        if percent < 0 or percent > 100:
            raise RuntimeError(f"{label} must be from 0 to 100.")
        return percent

    def _apply_settings(self):
        try:
            scheme = self._selected_scheme()
            parking_ac = self._parse_percent(
                self.parking_ac_percent.get(), "Parking AC")
            parking_dc = self._parse_percent(
                self.parking_dc_percent.get(), "Parking DC")
            scaling_ac = self._parse_percent(
                self.scaling_ac_percent.get(), "Freq Scaling AC")
            scaling_dc = self._parse_percent(
                self.scaling_dc_percent.get(), "Freq Scaling DC")

            parking_ac_value = (
                100 - parking_ac
                if self.parking_ac_var.get() == "enabled" else 100
            )
            parking_dc_value = (
                100 - parking_dc
                if self.parking_dc_var.get() == "enabled" else 100
            )
            scaling_ac_value = (
                scaling_ac
                if self.scaling_ac_var.get() == "enabled" else 100
            )
            scaling_dc_value = (
                scaling_dc
                if self.scaling_dc_var.get() == "enabled" else 100
            )

            set_setting(scheme["guid"], CPMINCORES,
                        parking_ac_value, parking_dc_value)
            set_setting(scheme["guid"], PROCTHROTTLEMIN,
                        scaling_ac_value, scaling_dc_value)
            self._apply_dynamic_boost()
            self._apply_park_visibility()
            if scheme["guid"].lower() == self.active_guid.lower():
                run_powercfg("/setactive", scheme["guid"])
            messagebox.showinfo("OptimizerNex", "CPU settings applied.")
            return True
        except (RuntimeError, OSError, ValueError) as error:
            messagebox.showerror("OptimizerNex", str(error))
            return False

    def _make_active(self):
        try:
            scheme = self._selected_scheme()
            run_powercfg("/setactive", scheme["guid"])
            self.active_guid = scheme["guid"]
            self.status_label.configure(text=scheme["name"])
            messagebox.showinfo("OptimizerNex",
                                f"{scheme['name']} is now active.")
        except (RuntimeError, OSError) as error:
            messagebox.showerror("OptimizerNex", str(error))

    def _apply_and_close(self):
        if self._apply_settings():
            self._hide_to_tray()

    def _open_power_options(self):
        try:
            subprocess.Popen(
                ["control.exe", "powercfg.cpl"],
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        except OSError as error:
            messagebox.showerror("OptimizerNex", str(error))

    def _open_copyright(self):
        box = tk.Toplevel(self)
        box.title("Copyright")
        box.geometry("360x250")
        box.resizable(False, False)
        box.configure(bg=WHITE)
        box.transient(self)
        box.grab_set()

        tk.Label(
            box,
            text="OptimizerNex Copyright",
            bg=WHITE,
            fg=TEXT,
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor="w", padx=18, pady=(18, 8))
        tk.Label(
            box,
            text="Created by B. Teja Sai Karthik",
            bg=WHITE,
            fg=MUTED,
            font=("Segoe UI", 9),
        ).pack(anchor="w", padx=18, pady=(0, 14))

        links = (
            ("LinkedIn", "https://www.linkedin.com/in/karthikumm"),
            ("GitHub", "https://github.com/karthikumm"),
            ("Instagram", "https://www.instagram.com/karthikumm/"),
        )
        for label, url in links:
            tk.Button(
                box,
                text=label,
                command=lambda selected=url: webbrowser.open(selected),
                bg=BLUE_LIGHT,
                fg=TEXT,
                activebackground=BLUE,
                activeforeground=FOREGROUND,
                relief="flat",
                bd=0,
                highlightthickness=0,
                font=("Segoe UI", 9, "bold"),
                cursor="hand2",
                padx=10,
                pady=5,
            ).pack(fill="x", padx=18, pady=(0, 9))

    def _update_processor_label(self):
        processor_name = platform.processor().strip()
        try:
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
            ) as key:
                processor_name = winreg.QueryValueEx(key, "ProcessorNameString")[0]
        except (OSError, TypeError):
            pass
        try:
            output = run_powercfg("/q")
            match = re.search(r"Processor:\s*(.+)", output)
            if match:
                processor_name = match.group(1).strip() or processor_name
        except RuntimeError:
            pass
        self.processor_label.configure(text=processor_name or "Windows Processor")
        total_cores = psutil.cpu_count(logical=False)
        if total_cores is None:
            total_cores = psutil.cpu_count(logical=True) or 0
        self.core_count_label.configure(text=f"Total cores: {total_cores}")

    def _refresh_status(self):
        try:
            current_guid = get_active_scheme_guid()
            if (
                self.notifications_var.get()
                and self._notification_active_guid
                and current_guid.lower()
                != self._notification_active_guid.lower()
            ):
                active = next(
                    (scheme for scheme in self.schemes
                     if scheme["guid"].lower() == current_guid.lower()),
                    None,
                )
                name = active["name"] if active else current_guid
                self._show_notification(f"Power plan changed to {name}")
            self._notification_active_guid = current_guid
            if self.schemes:
                active = next(
                    (scheme for scheme in self.schemes
                     if scheme["guid"].lower() == current_guid.lower()),
                    None,
                )
                if active:
                    self.status_label.configure(text=active["name"])
                    self.active_guid = current_guid
            frequency = psutil.cpu_freq(percpu=False)
            if frequency:
                self.freq_label.configure(
                    text=f"{frequency.current / 1000:.2f} GHz")
            logical = psutil.cpu_count(logical=True) or 0
            self.core_label.configure(text=f"{logical} of {logical} cores")
            self._draw_core_bars()
        except (OSError, RuntimeError):
            pass
        self.after(1000, self._refresh_status)

    def _draw_core_bars(self):
        if self.core_canvas is None:
            return
        width = max(1, self.core_canvas.winfo_width())
        self.core_canvas.delete("all")
        logical = psutil.cpu_count(logical=True) or 1
        usages = psutil.cpu_percent(percpu=True, interval=None)
        if len(usages) < logical:
            usages += [0] * (logical - len(usages))
        columns = max(1, min(logical, width // 110))
        rows = (logical + columns - 1) // columns
        required_height = max(80, rows * 28)
        if self._core_canvas_requested_height != required_height:
            self.core_canvas.configure(height=required_height)
            self._core_canvas_requested_height = required_height
        height = max(required_height, self.core_canvas.winfo_height())
        cell_width = width / columns
        cell_height = height / rows
        for index in range(logical):
            row = index // columns
            column = index % columns
            x1 = column * cell_width + 4
            y1 = row * cell_height + 4
            x2 = (column + 1) * cell_width - 4
            y2 = (row + 1) * cell_height - 4
            self.core_canvas.create_rectangle(
                x1, y1, x2, y2, outline=BORDER, fill=WHITE)
            usage = max(0, min(100, usages[index]))
            bar_height = (y2 - y1) * usage / 100
            self.core_canvas.create_rectangle(
                x1, y2 - bar_height, x2, y2,
                outline="", fill=GREEN if usage > 0 else GREEN_LIGHT)


if __name__ == "__main__":
    app = OptimizerNex(start_minimized="--minimized" in sys.argv[1:])
    app.mainloop()
