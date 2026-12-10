# Android Agent Toolkit

> **Experimental.** This toolkit is still in the experimental phase. Test the recovery workflow on your device before relying on it.

A recovery and migration guide for Android wireless ADB, a Termux SSH server, and Shizuku. The phone-side recovery reconnects a separately paired Termux ADB client and starts Shizuku if needed. The Linux helper discovers the phone, forwards a local port and connects to Termux SSH.

This is a sanitized, configurable copy of a working setup. Private keys, pairing credentials, identifiers, personal data and banking automations are intentionally excluded. The scripts in this repository are templates; configure and verify them on the new device before relying on them. They do not turn on Wireless debugging after reboot or start an interactive assistant without a request.

## Why this exists

This kit restores the connections a Codex-style agent can use to work on an authorized Android phone in the background. With a paired ADB shell, an authorized Shizuku shell bridge, or Termux over SSH, an agent can check service status, read logs, run scripts, and restart supported services without navigating the phone's screen. Use screen-based Phone Control for tasks that require an app's interface. Android approval prompts and unlocking still require your interaction.

[Mobile Codex](https://github.com/nokryong/mobile-codex) is the client used in the original setup. It runs the Codex process and command tools on the phone and offers optional accessibility-based Phone Control. The recovery scripts help restore the shell connections that its command environment can use.

OpenCode is another option. The upstream [OpenCode for Android app](https://github.com/anomalyco/opencode-android) connects to an OpenCode server. A community build such as [OpenCode for Termux](https://github.com/guysoft/opencode-termux) can run the agent on the phone. Either setup needs access to an appropriately configured and authorized shell to use this kit. OpenCode integration has not been tested with this repository.

## Prerequisites

- Android 11 or newer, Wi-Fi, Developer options, Wireless debugging, and Shizuku.
- Compatible installations of Termux and Termux:Boot from the same distribution/signing source. Open Termux:Boot once after installation.
- A Linux environment with `adb` (mDNS support), `ssh`, `ssh-keygen`, and Python 3. The phone-side Termux ADB client uses its own key and pairing.
- The Termux:Boot and cron jobs run after the device has booted and unlocked; timing and background survival depend on Android and manufacturer settings.

## Dependency sources and recorded versions

Dependencies are installed separately; this repository does not include app installers, executable packages, private keys, or ADB pairing credentials. Termux resolves package dependencies through its configured repositories. Use releases signed by the same source for Termux and its add-ons.

- [Termux installation and releases](https://github.com/termux/termux-app#installation) and [Termux:Boot installation](https://github.com/termux/termux-boot#installation).
- [Termux packages repository](https://github.com/termux/termux-packages) supplies `openssh`, `android-tools`, `python`, `cronie`, `procps` (`pidof`), and their dependencies, including `libc++`.
- [Shizuku installation and setup](https://shizuku.rikka.app/guide/setup/).
- [Android SDK Platform-Tools / Linux ADB](https://developer.android.com/tools/releases/platform-tools) and [wireless ADB setup](https://developer.android.com/tools/adb#connect-to-a-device-over-wi-fi). Use an ADB build compatible with the Linux machine and supporting mDNS.
- [OpenSSH](https://www.openssh.com/) and [Python 3](https://www.python.org/) for the Linux client; install them through the Linux distribution's package manager.

On the original phone, the installed Termux versions were: `android-tools 37.0.1`, `cronie 1.7.2-4`, `libc++ 30`, `openssh 10.6p2`, `procps 3.3.17-5`, and `python 3.14.10-1`. These are a reference, not pinned requirements or a guarantee of compatibility on a new device. No third-party Python modules are used by the recovery scripts.

## Set up a replacement phone

1. Open Termux:Boot once. In Termux, install prerequisites:

   ```sh
   pkg update
   pkg install openssh android-tools python cronie procps
   mkdir -p ~/.termux/boot ~/.ssh
   chmod 700 ~/.ssh
   ```

   If the ADB executable reports a C++ symbol error, update `libc++` and `android-tools` together. Package updates can affect existing Termux software.

2. **Set up SSH**. On Linux, generate a new dedicated key if you do not already have one:

   ```sh
   ssh-keygen -t ed25519 -f ~/.ssh/codex_termux_ed25519
   cat ~/.ssh/codex_termux_ed25519.pub
   ```

   Append the public key (one line) to Termux's `~/.ssh/authorized_keys`, then run `chmod 600 ~/.ssh/authorized_keys`. Never upload the private key. Copy `termux/boot-sshd.sh` to `~/.termux/boot/codex-sshd`, make it executable, and start the server for the current session:

   ```sh
   chmod 700 ~/.termux/boot/codex-sshd
   sshd -o ListenAddress=127.0.0.1
   whoami
   ```

   Record the Termux username from `whoami` for the Linux helper. The SSH server listens only on phone loopback; its default Termux port is 8022.

3. **Pair both clients separately.** In Android Settings, enable Wireless debugging, choose **Pair device with pairing code**, and enter the displayed address, pairing port, and one-time code into Linux `adb pair ADDRESS:PAIRING_PORT`. Repeat with a new pairing code for the Termux client, using `adb -P 5038 pair ADDRESS:PAIRING_PORT`. The pairing port differs from the connection port. Keep Android's pairing screen open while pairing. Don't share codes or copy ADB private keys into this repository.

   For quick access, open **Developer options → Quick settings developer tiles** and enable **Wireless debugging**. Swipe down twice to open the Quick Settings drawer. If the tile is off the first page, use **Edit** (the pencil icon) to move it there. You can then toggle Wireless debugging from the drawer. [Android developer options guide](https://developer.android.com/studio/debug/dev-options).

4. On Linux, run `adb mdns services` and record the phone's `_adb-tls-connect._tcp` instance name (for example, `adb-SERIAL-INSTANCE`). Also identify the current connection address for manual troubleshooting. Connect to it if needed with `adb connect ADDRESS:CONNECTION_PORT`; check `adb devices -l`.

5. **Install phone recovery.** Copy `termux/adb-recover.py` to `~/.termux-adb-recover.py` and `termux/run-recovery.sh` to `~/.termux-run-adb-recovery.sh`. Edit the latter and replace `REPLACE_WITH_ADB_INSTANCE` with the exact instance from step 4. Make the wrapper executable. Run it once to check discovery and pairing:

   ```sh
   chmod 700 ~/.termux-run-adb-recovery.sh
   ~/.termux-run-adb-recovery.sh
   ```

   The script sends a multicast DNS query, tests matching local ports using the Termux ADB server on port 5038, and starts the installed Shizuku starter only when its server is absent. It records start attempts in `~/.termux-shizuku-start.log`.

6. **Schedule recovery.** Ensure `crond` starts after boot. If there is no existing scheduler startup, copy `termux/boot-cron.sh` to `~/.termux/boot/start-cron` and make it executable; start `crond` once for the current session. Preserve all existing cron entries. Add this line with `crontab -e`:

   ```cron
   * * * * * /data/data/com.termux/files/home/.termux-run-adb-recovery.sh > /data/data/com.termux/files/home/.termux-adb-recover.log 2>&1
   ```

   On the original phone, the existing scheduler startup belongs to a separate automation. The optional boot script above provides a standalone alternative and has not been verified on a replacement phone. Avoid starting duplicate cron daemons. Check `crontab -l` and the recovery log after a minute.

7. **Set up Linux reconnect.** Copy `linux/connect-termux.py` to `~/.local/bin/connect-termux` and make it executable. Set the instance name and Termux username in the environment, then run:

   ```sh
   export ADB_INSTANCE='adb-SERIAL-INSTANCE'
   export TERMUX_USER='REPLACE_WITH_TERMUX_USERNAME'
   ~/.local/bin/connect-termux
   ```

   The helper uses `~/.ssh/codex_termux_ed25519` by default; override with `TERMUX_SSH_KEY`. It forwards Linux port 18022 to Termux port 8022 and checks SSH. Confirm the SSH host key fingerprint through a trusted local channel on first connection. If discovery fails, find the current connection address in Wireless debugging and connect manually. Verify the intended phone before running commands.

8. **Verify after reboot.** After unlocking, turn on Wireless debugging from its Quick Settings tile or from Developer options, approve any Android prompt, then allow at least a minute. Check `~/.termux-adb-recover.log`, `~/.termux-shizuku-start.log`, and Shizuku's app status. From Linux, run the helper again. Battery optimization exemptions and a Termux wake lock can improve reliability but may use more battery and do not guarantee uninterrupted operation.

## Automation boundaries

`linux/reconnect-monitor.sh` is an optional polling example, **not a working persistent service on the original Linux environment**: background processes did not survive the command session and systemd was unavailable. A suitable external service manager would be needed for unattended Linux-side reconnect. The phone-side cron does not make the Linux environment run, and an assistant does not initiate work unprompted.

The local Linux and Termux ADB servers are distinct (ports 5037 and 5038). Avoid mixing their keys or terminating a server used by other work. USB/Wi-Fi debugging, Shizuku and SSH provide powerful access; trust only devices and networks you intend to authorize.

## Background interruptions and recovery

On the original phone, Android recorded `Foreground kill` / `KILL UID` events for Termux even though it was battery-exempt. In one event the Termux app and its wake lock stopped while `crond` and `sshd` survived; in another, the scheduler and SSH server were absent. The event records did not identify the requester. An app capable of closing apps was removed afterward, but causation and long-term reliability remain unverified. Boot startup is not a watchdog: it does not guarantee recovery if the app is killed later.

If wireless ADB is enabled and the installed Termux build is **debuggable**, the following shell command can restart the existing scheduler and loopback SSH server without opening a screen. Replace `PHONE_TARGET` with the exact target from `adb devices -l`. This uses Android's `run-as`; a non-debuggable Termux build will reject it. Use the normal app or widget workflow in that case. Do not assume SSH is absent before running `sshd`.

```sh
adb -s PHONE_TARGET shell 'run-as com.termux /system/bin/sh -c '\''export HOME=/data/data/com.termux/files/home; export PATH=/data/data/com.termux/files/usr/bin:/system/bin; "$HOME/.bank-sync-start"; pidof sshd >/dev/null || sshd -o ListenAddress=127.0.0.1'\'''
```

This command refers to the banking scheduler on the original phone; it is not included in this connection-only repository. Verify the applicable scheduler exists and check its status before using it on another device. `run-as` restores processes at the time it is invoked; it does not keep them running automatically.

For diagnosis, `adb -s PHONE_TARGET shell dumpsys activity exit-info com.termux` can show Android's recorded exit reason, but often not the initiating app. A bounded system-log capture can help if it includes events around the interruption; logs may contain private data. Review process status and the Termux wake lock separately, since a running `crond` does not prove that the wake lock is held.
