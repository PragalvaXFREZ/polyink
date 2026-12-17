# reMarkable Paper Pro adapter (experimental)

This directory runs the Polyink engine's QML on a reMarkable Paper Pro as a native Qt Quick app. A Mac cross-builds the launcher, stages it in a private `/tmp` directory on the tablet and starts a supervised session. The session ends with Xochitl, the stock reMarkable app, running again. Nothing is installed on the tablet, no settings change and a reboot leaves the tablet stock.

Run every command from the repository root.

## Requirements

The Mac needs:

- Apple silicon (`uname -m` is `arm64`). `try-on-tablet` refuses any other host.
- Apple clang from the Xcode command line tools, plus `zstd`, `xxd`, `curl`, `unzip` and `shasum`.
- The repository's `.venv` with the demo's dependencies, so that `.venv/bin/python demo/study.py --export FILE` works.
- The engine's QML in `engine/ui/`: `Study.qml`, `Library.qml`, `Profiles.qml`, `Welcome.qml` and `NavBar.qml`.
- The official firmware-matched SDK installer `remarkable-production-image-6.0.112-ferrari-public-aarch64-toolchain.sh` in the cache directory. The build checks its SHA-256 and extracts only the target sysroot, once.
- A dedicated SSH key for root on the tablet, and the tablet's host key recorded in `~/.ssh/known_hosts` for `10.11.99.1`.

The tablet needs:

- Model `reMarkable Ferrari` (Paper Pro), OS `6.0.112`, software `3.29.1.0` and Qt `6.10.3`.
- The `libepaper.so` hash recorded in `try-on-tablet`.
- Developer Mode with root SSH over the USB network. Enabling Developer Mode resets the tablet and weakens secure boot.
- A battery at 30% or more, exactly one Xochitl process and no leftover trial.

On the first build, `build-tablet-probe` downloads a pinned Zig wheel from PyPI for its `ld.lld` and checks its hash. Later builds are offline. Nothing is installed system-wide.

## Settings

| Variable | Default | Effect |
|---|---|---|
| `JP_CACHE` | `~/Library/Caches/polyink` | SDK installer, extracted sysroot, Zig and build output. |
| `JP_SSH_KEY` | `~/.ssh/polyink-remarkable` | The key every tablet command uses, with no agent. |
| `JP_TRANSPORT` | `usb` | `wifi` uses an ssh alias instead of `root@10.11.99.1`. |
| `JP_WIFI_HOST` | `polyink-remarkable` | The ssh alias for Wi-Fi. Only its `HostName` is read from `~/.ssh/config`. |
| `JP_FAST_INK` | `pen` | Panel refresh. `0` keeps the standard refresh. `text-pen`, `1`, `ui`, `mono` and `animation` pick another fast mode. |

Wi-Fi forces the same key, batch mode and the host key recorded for `10.11.99.1`. Before it touches the tablet, it checks that the session arrives on the tablet's `wlan0`. `test-tablet-probe` and `test-tablet-study` use USB only.

## Commands

| Command | Tablet contact | Effect |
|---|---|---|
| `devices/remarkable/build-tablet-probe [tablet-probe\|tablet-study\|tablet-trial]` | None | Cross-builds one launcher into `$JP_CACHE/build` and prints its path. |
| `devices/remarkable/test-trial-recovery [shell ...]` | None | Runs the supervisor and `reload-study` against mock `systemctl`, `pidof`, `ssh` and app, under `sh` and `bash` by default. |
| `devices/remarkable/try-on-tablet` | Read only | Builds, exports the course and checks the host, link, firmware, model, Qt, e-paper plugin, battery, Xochitl and leftovers. |
| `devices/remarkable/try-on-tablet --go [--minutes N] [--marker [MAP]]` | Takes the display | Runs one tethered session of up to N minutes (default 10, at most 60). |
| `devices/remarkable/try-on-tablet --go --save` | Takes the display | Same, and keeps progress and ink on the tablet. |
| `devices/remarkable/try-on-tablet --go --portable --minutes 60` | Takes the display | Enables saves and the Marker, then releases the Mac after the app's second heartbeat. |
| `devices/remarkable/reload-study --discard-ink` | Running trial | Restarts the running trial on the current `engine/ui/Study.qml`. The ink on the page is lost. |
| `devices/remarkable/test-tablet-probe` | Private `/tmp` dir | Checks the course and the Qt runtime without a window. |
| `devices/remarkable/test-tablet-study` | Private `/tmp` dir | Renders `Study.qml` offscreen and copies a 1620 × 2160 PNG to `$JP_CACHE/screenshots/`. |
| `devices/remarkable/test-tablet-trial [--benchmark]` | Private `/tmp` dir | Runs the trial launcher offscreen: ink cache stress, self-test, time limit, saves across two processes, introduction layout and argument guards. |

The three `test-tablet-*` scripts never stop Xochitl or use the display, and each one removes its directory when it finishes. `test-tablet-study` and `test-tablet-trial` also fail if Xochitl's state or PID changes, or if a file changes in `/tmp`, the fontconfig cache or root's cache, config or local folders.

## How a session stays recoverable

`try-on-tablet --go` stages the launcher, the course export, the QML components and `tablet-trial-run` in `/tmp/jp-trial.XXXXXX` and checks their hashes. It arms a transient rescue timer first. It then starts `tablet-trial-run` as a transient systemd unit, so a dropped USB link or SSH session cannot stop it.

The supervisor repeats the offscreen self-test before it stops Xochitl, and it refuses to start without the rescue timer. It ends the app on any of these:

- **Exit to notebooks** in the app.
- A crash.
- The time limit.
- A heartbeat older than 20 seconds.
- A Mac lease older than 30 seconds, in tethered mode.
- A closed cover, in portable mode after the handoff.
- A stop request, which Ctrl-C on the Mac sends.

The supervisor then confirms that no `tablet-trial` process remains, counts notebook files changed while Xochitl was stopped and starts Xochitl once. If the supervisor dies, the rescue timer stops its unit and starts Xochitl.

`reload-study` uploads a candidate `Study.qml` under a temporary name and checks its hash. The supervisor self-tests it offscreen while the current app keeps running. A candidate that fails is refused, and the page and its ink stay as they were. A candidate that passes but crashes or stops beating during probation is replaced once by the previous QML, with a fresh page.

## Saves

Without `--save` or `--portable`, ink and progress stay in memory and the app's home is its temporary directory. With either flag, the app writes one JSON file per key to `/home/root/japanese-paper/owner` through `JP_STORE`. File names are `k` followed by the hex of the UTF-8 key, then `.json`. This adapter keeps the directory and the key encoding of the earlier Japanese Paper prototype. Saves from that prototype load unchanged as long as the engine's QML keeps the same keys.

## Files

- `tablet-trial.cpp` is the interactive launcher. `tablet-trial-store.h` holds saves and `tablet-trial-refresh.h` holds refresh timing and fast refresh. `tablet-course.h` loads the course export.
- `tablet-study.cpp` is the offscreen renderer and `tablet-probe.cpp` is the headless runtime check.
- `ActionSemantics.qml` replaces the engine's copy on the tablet. The Paper Pro SDK builds Qt Quick without the `Accessible` attached type, so this copy keeps the same interface without it.
- `study-components` lists the QML files that each session stages. Update it when `engine/ui/` gains or renames a component that `Study.qml` loads.
- `InkStress.qml` and `RenderBenchmark.qml` drive `test-tablet-trial`.
- `tablet-link` and `paper-usb` pick and check the SSH route.

## Device limitations

- The launchers run only on firmware 3.29.1.0. A firmware update makes every preflight refuse until the build targets the new SDK.
- The stock e-paper platform delivers touch only. `--marker` reads the Elan Marker device directly. Pressure and tilt are not supported. The Marker tail erases.
- While the Marker is near the display, touch on the writing cells is ignored. Lift the pen away before you tap a control with a finger.
- If Marker ink is offset, correct it with `--marker swap|noswap[,flipx][,flipy]`. The first contacts are logged for this check.
- The e-paper scene graph ignores the device pixel ratio. The app runs at the native 1620 × 2160 at scale 1. It exits with code 10 if the panel reports anything else.
- The stock lock screen is unavailable while the app owns the display. Exit before you leave the tablet unattended.
- The tablet has no Hiragino or serif fonts. Japanese text falls back to Noto Sans JP and Georgia falls back to sans serif. The ↶ on **Undo** renders as a missing glyph.
- Only local QML URLs load. The app has no network access.

## What has been checked

From this directory, on the Mac:

- All three launchers cross-build as AArch64 PIE executables with no Mac paths inside.
- `test-trial-recovery` passes under `sh` and `bash`.

With the same sources in the earlier Japanese Paper prototype, on a Paper Pro with firmware 3.29.1.0:

- The on-device offscreen self-test passed.
- The app opened on the panel at 1620 × 2160 and scale 1 with Pen refresh and Marker input.
- A portable session handed off to the tablet. Xochitl returned with zero notebook files changed.

Not yet checked:

- Any run of this directory against a tablet, and any run with the engine and demo in this repository.
- Touch rotation, ghosting, and refresh speed on the redesigned pages.
- Cover, sleep, reboot, and the lock screen after Xochitl restarts.
