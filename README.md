

<p align="center">
  <img width="1672" height="941" alt="OptimizerNex Windows Optimization Banner" src="https://github.com/user-attachments/assets/2081e251-266f-4774-8952-6045c1c86948" />



</p>

<p align="center">
  <strong>Fine-tune Windows CPU power-plan settings from one lightweight desktop app.</strong>
</p>

## ℹ️ Windows CPU Power-Plan Configuration Utility

OptimizerNex is a Windows desktop utility for tuning how power plans manage
your CPU. Configure core parking, minimum processor state, and processor boost
mode separately for AC power and battery. Browse Windows and OptimizerNex
profiles, then view live CPU status as you adjust settings.

These controls change Windows power policies; they do not guarantee a
particular CPU frequency, immediate core parking, or a performance increase.
Actual behavior depends on your hardware, workload, and Windows.

## 🏗️ Key Features:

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

## ⬇️ Downloads

<p align="center">
  <a href="https://github.com/karthikumm/OptimizerNex/releases/latest/download/OptimizerNex.Installer.exe"><img src="download-button.png" alt="Download OptimizerNex Installer"></a>
  <br>
  <a href="https://get.microsoft.com/installer/download/9p02hldrfjkt?referrer=appbadge" target="_self" >
	<img src="https://get.microsoft.com/images/en-us%20dark.svg" width="200"/>
</a>
</p>

The standalone [`OptimizerNex.exe`](https://github.com/karthikumm/OptimizerNex/releases/latest/download/OptimizerNex.exe)
is also available on the [Releases page](https://github.com/karthikumm/OptimizerNex/releases).

**Security note:** `OptimizerNex.Installer.exe` is not digitally signed. Verify
its SHA-256 checksum before running it:

`8449202CE8185005958CF3D557B397FC14340554BCB6FD2A5D249872B43FE8F4`

## 🖼️ Screenshots

View OptimizerNex in action in the [screenshots gallery](images.md).

## Quick start

1. Download the installer or standalone `OptimizerNex.exe` from the latest
   release.
2. Run it as Administrator when setting up or repairing startup registration
   or when Windows requests elevated permission for a setting.
3. Select a power plan and adjust its AC and battery settings.
4. Click **Apply** to save. **OK** applies and hides the app to the tray.

Startup registration is opt-in. Enable **Start OptimizerNex at sign-in** to
create a least-privilege Windows Scheduled Task that starts minimized to the
tray 15 seconds after your user signs in. It allows running on battery. Disable
the option or remove the `OptimizerNex` task in Task Scheduler to stop automatic
launch.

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
- [Social links](my-social-links.txt)

## ❤ Contributing

Bug reports, thoughtful feature requests, and pull requests are welcome. Please
include your Windows version, steps to reproduce, and relevant error details.
Do not post credentials, private data, or unredacted sensitive system
information. For security issues, follow the private reporting guidance in
[`SECURITY.md`](SECURITY.md).

## Support the project

If OptimizerNex is useful to you, consider starring the repository, sharing it
with someone who may benefit, or contributing an improvement. Stars and forks
are optional ways to support the project; they do not imply endorsement.

## 🌐 Join our Community

Be a part of our [Discord](https://discord.gg/PGxrXy8hUB) community.

## 🛡️ Security Policy

Learn about our security measures in the [Security Policy](SECURITY.md).

## ❤ License and author

Copyright (c) 2026 B. Teja Sai Karthik. OptimizerNex is released under the
[MIT License](LICENSE).

Find the author on [GitHub](https://github.com/karthikumm), [LinkedIn](https://www.linkedin.com/in/karthikumm),
[Instagram](https://www.instagram.com/karthikumm/), and
[Discord](https://discord.gg/Q5XZcsafBt).
