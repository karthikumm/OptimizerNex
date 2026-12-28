import os
import tempfile
import unittest
from types import MethodType, SimpleNamespace
from unittest.mock import patch

import OptimizerNex as optimizer


class Variable:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class Canvas:
    def __init__(self):
        self.configured_heights = []
        self.height = 70

    def winfo_width(self):
        return 200

    def winfo_height(self):
        return self.height

    def cget(self, _option):
        return "7c"

    def configure(self, **options):
        self.configured_heights.append(options["height"])
        self.height = options["height"]

    def delete(self, _tag):
        pass

    def create_rectangle(self, *_args, **_kwargs):
        pass


class OptimizerFeatureTests(unittest.TestCase):
    def test_parser_does_not_read_values_from_the_next_setting(self):
        output = (
            "Power Setting GUID: aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa "
            "(Missing values)\n"
            "Power Setting GUID: bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb "
            "(Available)\n"
            "  Current AC Power Setting Index: 0x14\n"
            "  Current DC Power Setting Index: 0x1e\n"
        )

        self.assertIsNone(optimizer.parse_setting_values(
            output, "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        ))
        self.assertEqual(
            optimizer.parse_setting_values(
                output, "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
            ),
            (20, 30),
        )

    def test_dynamic_boost_toggles_native_mode_without_changing_ranges(self):
        scheme = {"guid": "profile-one", "name": "Profile One"}
        instance = SimpleNamespace(
            dynamic_boost_var=Variable(True),
            active_guid="another-profile",
        )
        instance._selected_scheme = lambda: scheme
        writes = []

        with patch.object(
            optimizer, "set_setting",
            side_effect=lambda *args: writes.append(args),
        ):
            optimizer.OptimizerNex._apply_dynamic_boost(instance)
            instance.dynamic_boost_var.set(False)
            optimizer.OptimizerNex._apply_dynamic_boost(instance)

        self.assertEqual(writes, [
            ("profile-one", optimizer.PERFBOOSTMODE, 1, 1),
            ("profile-one", optimizer.PERFBOOSTMODE, 0, 0),
        ])

    def test_dynamic_boost_refreshes_the_active_plan(self):
        scheme = {"guid": "profile-one", "name": "Profile One"}
        instance = SimpleNamespace(
            dynamic_boost_var=Variable(True),
            active_guid="profile-one",
        )
        instance._selected_scheme = lambda: scheme

        with patch.object(optimizer, "set_setting") as set_setting, patch.object(
            optimizer, "run_powercfg",
        ) as run_powercfg:
            optimizer.OptimizerNex._apply_dynamic_boost(instance)

        set_setting.assert_called_once_with(
            "profile-one", optimizer.PERFBOOSTMODE, 1, 1,
        )
        run_powercfg.assert_called_once_with("/setactive", "profile-one")

    def test_dynamic_boost_state_persists_and_clears(self):
        state = {
            "profile-one": {
                "parking": (70, 80),
                "minimum": (20, 30),
                "maximum": (90, 95),
            },
        }
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "dynamic-boost.json")
            with patch.object(optimizer, "BOOST_STATE_PATH", path):
                optimizer.save_dynamic_boost_state(state)
                self.assertEqual(optimizer.load_dynamic_boost_state(), state)
                optimizer.save_dynamic_boost_state({})
                self.assertEqual(optimizer.load_dynamic_boost_state(), {})

    def test_old_dynamic_boost_backup_is_migrated(self):
        instance = SimpleNamespace(
            schemes=[{"guid": "profile-one"}],
            _boost_saved={
                "profile-one": {
                    "parking": (40, 50),
                    "minimum": (10, 20),
                    "maximum": (90, 95),
                },
            },
        )
        writes = []
        with patch.object(
            optimizer, "set_setting",
            side_effect=lambda *args: writes.append(args),
        ), patch.object(
            optimizer, "save_dynamic_boost_state",
        ) as save_state:
            optimizer.OptimizerNex._restore_legacy_dynamic_settings(instance)

        self.assertEqual(writes, [
            ("profile-one", optimizer.CPMINCORES, 40, 50),
            ("profile-one", optimizer.PROCTHROTTLEMIN, 10, 20),
            ("profile-one", optimizer.PROCTHROTTLEMAX, 90, 95),
        ])
        save_state.assert_called_once_with({})
        self.assertEqual(instance._boost_saved, {})

    def test_notification_toggle_only_shows_when_enabled(self):
        messages = []
        instance = SimpleNamespace(
            notifications_var=Variable(True),
            _show_notification=messages.append,
        )

        optimizer.OptimizerNex._toggle_notifications(instance)
        instance.notifications_var.set(False)
        optimizer.OptimizerNex._toggle_notifications(instance)

        self.assertEqual(messages, ["Power plan notifications enabled"])

    def test_park_visibility_checkbox_writes_registry_attribute(self):
        instance = SimpleNamespace(show_park_var=Variable(False))
        results = SimpleNamespace(returncode=0, stderr="", stdout="")

        with patch.object(optimizer.subprocess, "run", return_value=results) as run:
            optimizer.OptimizerNex._apply_park_visibility(instance)
            instance.show_park_var.set(True)
            optimizer.OptimizerNex._apply_park_visibility(instance)

        self.assertEqual(run.call_count, 2)
        commands = [call.args[0] for call in run.call_args_list]
        self.assertEqual([command[command.index("/d") + 1] for command in commands], [
            "1",
            "2",
        ])

    def test_core_chart_handles_tk_dimension_units(self):
        canvas = Canvas()
        instance = SimpleNamespace(
            core_canvas=canvas,
            _core_canvas_requested_height=None,
        )
        with patch.object(optimizer.psutil, "cpu_count", return_value=8), patch.object(
            optimizer.psutil, "cpu_percent", return_value=[10] * 8,
        ):
            optimizer.OptimizerNex._draw_core_bars(instance)
            optimizer.OptimizerNex._draw_core_bars(instance)

        self.assertEqual(canvas.configured_heights, [224])

    def test_applying_zero_and_hundred_applies_exact_power_setting_values(self):
        scheme = {"guid": "profile-one", "name": "Profile One"}
        instance = SimpleNamespace(
            dynamic_boost_var=Variable(True),
            parking_ac_var=Variable("enabled"),
            parking_dc_var=Variable("enabled"),
            scaling_ac_var=Variable("enabled"),
            scaling_dc_var=Variable("enabled"),
            parking_ac_percent=Variable("0"),
            parking_dc_percent=Variable("100"),
            scaling_ac_percent=Variable("0"),
            scaling_dc_percent=Variable("100"),
            active_guid="other-profile",
            _load_profile_settings=lambda: None,
            _apply_park_visibility=lambda: None,
        )
        instance._selected_scheme = lambda: scheme
        instance._parse_percent = MethodType(
            optimizer.OptimizerNex._parse_percent, instance,
        )
        instance._apply_dynamic_boost = MethodType(
            optimizer.OptimizerNex._apply_dynamic_boost, instance,
        )
        expected_writes = []

        with patch.object(
            optimizer, "set_setting",
            side_effect=lambda *args: expected_writes.append(args),
        ), patch.object(
            optimizer, "save_dynamic_boost_state",
        ), patch.object(optimizer.messagebox, "showinfo"), patch.object(
            optimizer.messagebox, "showerror",
        ) as showerror:
            succeeded = optimizer.OptimizerNex._apply_settings(instance)

        self.assertTrue(succeeded)
        showerror.assert_not_called()
        self.assertEqual(expected_writes, [
            ("profile-one", optimizer.CPMINCORES, 100, 0),
            ("profile-one", optimizer.PROCTHROTTLEMIN, 0, 100),
            ("profile-one", optimizer.PERFBOOSTMODE, 1, 1),
        ])

    def test_loaded_percentages_keep_ui_and_windows_semantics(self):
        instance = SimpleNamespace(
            parking_ac_var=Variable(""),
            parking_dc_var=Variable(""),
            parking_ac_percent=Variable(""),
            parking_dc_percent=Variable(""),
            scaling_ac_var=Variable(""),
            scaling_dc_var=Variable(""),
            scaling_ac_percent=Variable(""),
            scaling_dc_percent=Variable(""),
        )

        optimizer.OptimizerNex._set_parking_vars(instance, 100, 0)
        optimizer.OptimizerNex._set_scaling_vars(instance, 0, 100)

        self.assertEqual(
            (instance.parking_ac_percent.get(), instance.parking_dc_percent.get()),
            ("0", "100"),
        )
        self.assertEqual(
            (instance.scaling_ac_percent.get(), instance.scaling_dc_percent.get()),
            ("0", "100"),
        )

    def test_startup_command_launches_frozen_app_minimized(self):
        executable = r"C:\Program Files\OptimizerNex\OptimizerNex.exe"
        with patch.object(optimizer.sys, "frozen", True, create=True), patch.object(
            optimizer.sys, "executable", executable,
        ):
            command = optimizer.startup_task_command()

        self.assertEqual(
            command,
            optimizer.subprocess.list2cmdline([executable, "--minimized"]),
        )

    def test_startup_task_is_registered_for_logon_at_highest_privilege(self):
        result = SimpleNamespace(returncode=0, stderr="", stdout="")
        with patch.object(
            optimizer, "startup_task_xml", return_value=b"<Task />",
        ), patch.object(
            optimizer.subprocess, "run", return_value=result,
        ) as run:
            optimizer.register_startup_task()

        command = run.call_args.args[0]
        self.assertEqual(command[command.index("/Create")], "/Create")
        self.assertEqual(command[command.index("/TN") + 1], "OptimizerNex")
        self.assertIn("/XML", command)
        self.assertIn("/F", command)

    def test_startup_task_xml_allows_battery_and_stays_minimized(self):
        executable = r"C:\Program Files\OptimizerNex\OptimizerNex.exe"
        with patch.dict(
            optimizer.os.environ,
            {"USERNAME": "tejak", "USERDOMAIN": "COMPUTER"},
            clear=False,
        ), patch.object(optimizer.sys, "frozen", True, create=True), patch.object(
            optimizer.sys, "executable", executable,
        ):
            xml_bytes = optimizer.startup_task_xml()

        root = optimizer.ET.fromstring(xml_bytes)
        namespace = {"task": "http://schemas.microsoft.com/windows/2004/02/mit/task"}
        find = lambda name: root.find(f".//task:{name}", namespace).text
        self.assertEqual(find("UserId"), "COMPUTER\\tejak")
        self.assertEqual(find("LogonType"), "InteractiveToken")
        self.assertEqual(find("RunLevel"), "HighestAvailable")
        self.assertEqual(find("Delay"), "PT15S")
        self.assertEqual(find("DisallowStartIfOnBatteries"), "false")
        self.assertEqual(find("StopIfGoingOnBatteries"), "false")
        self.assertEqual(find("StartWhenAvailable"), "true")
        self.assertEqual(find("ExecutionTimeLimit"), "PT0S")
        self.assertEqual(find("Command"), executable)
        self.assertEqual(find("Arguments"), "--minimized")
        self.assertEqual(find("WorkingDirectory"), os.path.dirname(executable))

    def test_failed_startup_task_registration_is_reported(self):
        result = SimpleNamespace(
            returncode=1,
            stderr="Access is denied.",
            stdout="",
        )
        with patch.object(
            optimizer, "startup_task_command", return_value="OptimizerNex.exe",
        ), patch.object(optimizer.subprocess, "run", return_value=result):
            with self.assertRaisesRegex(RuntimeError, "Access is denied"):
                optimizer.register_startup_task()

    def test_close_hides_the_window_instead_of_destroying_it(self):
        hidden = []
        instance = SimpleNamespace(
            tray_icon=object(),
            _start_tray_icon=lambda: None,
            withdraw=lambda: hidden.append(True),
        )

        optimizer.OptimizerNex._hide_to_tray(instance)

        self.assertEqual(hidden, [True])


if __name__ == "__main__":
    unittest.main()
