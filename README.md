# OptimizerNex

<p align="center">
  <img src="logo.png" alt="OptimizerNex logo" width="160">
</p>

<p align="center">
  <strong>Fine-tune Windows CPU power-plan settings from one lightweight desktop app.</strong>
</p>

<p align="center">
  <a href="https://github.com/karthikumm/OptimizerNex/releases"><img src="https://img.shields.io/github/v/release/karthikumm/OptimizerNex?display_name=tag&label=release" alt="Latest release"></a>
  <a href="https://github.com/karthikumm/OptimizerNex/stargazers"><img src="https://img.shields.io/github/stars/karthikumm/OptimizerNex?style=social" alt="GitHub stars"></a>
  <a href="https://github.com/karthikumm/OptimizerNex/network/members"><img src="https://img.shields.io/github/forks/karthikumm/OptimizerNex?style=social" alt="GitHub forks"></a>
  <a href="https://github.com/karthikumm/OptimizerNex/watchers"><img src="https://img.shields.io/github/watchers/karthikumm/OptimizerNex?style=social" alt="GitHub watchers"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/karthikumm/OptimizerNex" alt="MIT license"></a>
</p>

OptimizerNex helps you view and adjust CPU-related settings in Windows power
plans. It includes live CPU information, separate AC and battery controls, and
optional startup-to-tray behavior.

## Features

- View Windows power plans and OptimizerNex profiles; create the app's High
  Performance, Low, and Balanced profiles when they are missing.
- Configure core parking and minimum processor state separately for AC power
  and battery.
- Toggle Windows processor performance boost mode for the selected plan.
- See the active plan, CPU frequency, processor name, core count, and live CPU
  usage.
- Optionally show power-plan change notifications and the core-parking control
  in Windows Power Options.
- Keep the app in the system tray and optionally start it after Windows sign-in.

## Download

Get the latest Windows executable from
[GitHub Releases](https://github.com/karthikumm/OptimizerNex/releases). The
standalone executable does not require a separate installer.

## Quick start

1. Download `OptimizerNex.exe` from the latest release.
2. Run it as Administrator when setting up or repairing startup registration
   or when Windows requests elevated permission for a setting.
3. Select a power plan and adjust its AC and battery settings.
4. Click **Apply** to save. **OK** applies and hides the app to the tray.

The app can register a Windows Scheduled Task to start minimized to the tray
15 seconds after your user signs in. It allows running on battery. To disable
automatic launch, disable or remove the `OptimizerNex` task in Task Scheduler.

## What the percentages mean

- **Parking** is the percentage of cores Windows is allowed to park. Windows
  decides when idle cores actually park; the percentage does not guarantee
  immediate parking.
- **Frequency Scaling** sets the Windows minimum processor state from 0% to
  100%. This is not a fixed CPU frequency.
- **Dynamic Boost** controls Windows processor performance boost mode
  separately from those percentages.

Windows retains power-plan settings independently of OptimizerNex. Review your
current plan values before applying changes if you may want to restore them.

## Build from source

Requirements: Windows and Python with the packages listed in
[`requirements.txt`](requirements.txt).

```powershell
python -m pip install -r requirements.txt
.\build.bat
```

The executable is written to `dist\OptimizerNex.exe`. To run the test suite:

```powershell
python -m unittest discover -s tests
```

## Documentation

- [Before you start](Before%20Installation.txt)
- [App information and settings](Information.txt)
- [Security policy](SECURITY.md)
- [Social links](my-social-links.txt)

## Contributing

Bug reports, thoughtful feature requests, and pull requests are welcome. Please
include your Windows version, steps to reproduce, and relevant error details.
Do not post credentials, private data, or unredacted sensitive system
information. For security issues, follow the private reporting guidance in
[`SECURITY.md`](SECURITY.md).

## Support the project

If OptimizerNex is useful to you, consider starring the repository, sharing it
with someone who may benefit, or contributing an improvement. Stars and forks
are optional ways to support the project; they do not imply endorsement.

## License and author

Copyright (c) 2026 B. Teja Sai Karthik. OptimizerNex is released under the
[MIT License](LICENSE).

Find the author on [GitHub](https://github.com/karthikumm), [LinkedIn](https://www.linkedin.com/in/karthikumm),
[Instagram](https://www.instagram.com/karthikumm/), and
[Discord](https://discord.gg/Q5XZcsafBt).
