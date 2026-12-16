# Android Agent Toolkit

> **Experimental.** The complete fresh-phone procedure has not yet been verified end to end on a clean device. Test setup and recovery before relying on them.

This toolkit helps you set up an AI agent to work with your Android phone through authorized background shell connections. It walks through installing the apps, configuring wireless ADB and Termux SSH, checking the agent's access, and recovering the connections after interruptions.

## Follow the setup in order

1. **[Start with a fresh phone](docs/fresh-phone.md)** to install Mobile Codex, Termux, Termux:Boot, and Shizuku, then prepare the Linux environment and Android settings.
2. **[Set up and verify connections](#set-up-the-phone-and-agent)** to pair both ADB clients, configure SSH and recovery jobs, and test after reboot.
3. **[Give the agent its instructions](#give-the-agent-a-starting-point)** so it can use the connections for requested tasks.
4. **[Recover access](docs/recovery.md)** when ADB, SSH, Shizuku, or a Termux background job stops working.

The owner must complete Android prompts, account sign-in, pairing, and unlocking. Device behavior and app versions vary. The scripts are configurable templates, and background jobs depend on Android keeping their processes alive.

## Why this exists

This toolkit helps a Codex-style agent establish and use background access to an authorized Android phone. With a paired ADB shell, an authorized Shizuku shell bridge, or Termux over SSH, an agent can inspect the device, check service status, read logs, run scripts, and carry out other requested tasks supported by the available permissions. Use screen-based Phone Control for tasks that require an app's interface. Android approval prompts and unlocking still require your interaction.

[Mobile Codex](https://github.com/nokryong/mobile-codex) is the client used in the original setup. It runs the Codex process and command tools on the phone and offers optional accessibility-based Phone Control. The setup connects its command environment to Android and Termux. Included scripts help restore those connections after interruptions.

OpenCode is another option. The upstream [OpenCode for Android app](https://github.com/anomalyco/opencode-android) connects to an OpenCode server. A community build such as [OpenCode for Termux](https://github.com/guysoft/opencode-termux) can run the agent on the phone. Either setup needs access to an appropriately configured and authorized shell to use this kit. OpenCode integration has not been tested with this repository.

## Prerequisites

- Android 11 or newer, Wi-Fi, Developer options, Wireless debugging, and Shizuku.
- Compatible installations of Termux and Termux:Boot from the same distribution/signing source. Open Termux:Boot once after installation.
- A Linux environment with `adb` (mDNS support), `ssh`, `ssh-keygen`, and Python 3. The phone-side Termux ADB client uses its own key and pairing.
- The Termux:Boot and cron jobs run after the device has booted and unlocked; timing and background survival depend on Android and manufacturer settings.

## Dependency sources and recorded versions

Dependencies are installed separately; this repository does not include app installers, executable packages, private keys, or ADB pairing credentials. Termux resolves package dependencies through its configured repositories. Use releases signed by the same source for Termux and its add-ons.

- [Termux installation and releases](https://github.com/termux/termux-app#installation) and [Termux:Boot installation](https://github.com/termux/termux-boot#installation).
- [Termux packages repository](https://github.com/termux/termux-packages) supplies `openssh`, `android-tools`, `python`, `cronie`, `procps` (`pidof`), `git`, `nano`, and their dependencies, including `libc++`.
- [Shizuku installation and setup](https://shizuku.rikka.app/guide/setup/).
- [Android SDK Platform-Tools / Linux ADB](https://developer.android.com/tools/releases/platform-tools) and [wireless ADB setup](https://developer.android.com/tools/adb#connect-to-a-device-over-wi-fi). Use an ADB build compatible with the Linux machine and supporting mDNS.
- [OpenSSH](https://www.openssh.com/) and [Python 3](https://www.python.org/) for the Linux client; install them through the Linux distribution's package manager.

On the original phone, the installed Termux versions were: `android-tools 37.0.1`, `cronie 1.7.2-4`, `libc++ 30`, `openssh 10.6p2`, `procps 3.3.17-5`, and `python 3.14.10-1`. These are a reference, not pinned requirements or a guarantee of compatibility on a new device. No third-party Python modules are used by the recovery scripts.

## Set up the phone and agent

<a id="set-up-a-replacement-phone"></a>

Complete the [fresh-phone setup](docs/fresh-phone.md) first, or verify that the same prerequisites are already in place. Here, **Linux** means the agent's Linux environment or another authorized Linux client, and **Termux** means the terminal app on the phone. Run commands in the stated environment.

1. **Download the toolkit and install dependencies.** In Termux, run:

   ```sh
   pkg update
   pkg install git nano openssh android-tools python cronie procps
   git clone https://github.com/liongalahad/android-agent-toolkit.git ~/android-agent-toolkit
   cd ~/android-agent-toolkit
   mkdir -p ~/.termux/boot ~/.ssh
   chmod 700 ~/.ssh
   ```

   In Linux, clone the toolkit separately and enter its directory. If either checkout already exists, use that checkout.

   ```sh
   git clone https://github.com/liongalahad/android-agent-toolkit.git ~/android-agent-toolkit
   cd ~/android-agent-toolkit
   ```

   If the ADB executable reports a C++ symbol error, update `libc++` and `android-tools` together. Package updates can affect existing Termux software.

2. **Set up SSH**. On Linux, generate a new dedicated key if you do not already have one:

   ```sh
   ssh-keygen -t ed25519 -f ~/.ssh/codex_termux_ed25519
   cat ~/.ssh/codex_termux_ed25519.pub
   ```

   Copy the displayed public key line into Termux using a trusted local method. In Termux, open `nano ~/.ssh/authorized_keys`, append the complete line, save with Ctrl+O and Enter, and exit with Ctrl+X. Preserve existing lines. Run `chmod 600 ~/.ssh/authorized_keys`. Never transfer the private key. In Termux, install the SSH boot script and start the server for the current session.

   ```sh
   cp termux/boot-sshd.sh ~/.termux/boot/codex-sshd
   chmod 700 ~/.termux/boot/codex-sshd
   sshd -o ListenAddress=127.0.0.1
   whoami
   ```

   In Termux, record the public fingerprint of its SSH host key for the first Linux connection. The default OpenSSH package location for host keys is `$PREFIX/etc/ssh`.

   ```sh
   ssh-keygen -lf "$PREFIX/etc/ssh/ssh_host_ed25519_key.pub"
   ```

   Record the Termux username from `whoami` for the Linux helper. The SSH server listens only on phone loopback; its default Termux port is 8022.

3. **Pair both clients separately.** In Android Settings, enable Wireless debugging, choose **Pair device with pairing code**, and enter the displayed address, pairing port, and one-time code into Linux `adb pair ADDRESS:PAIRING_PORT`. Repeat with a new pairing code for the Termux client, using `adb -P 5038 pair ADDRESS:PAIRING_PORT`. The pairing port differs from the connection port. Keep Android's pairing screen open while pairing. For a client on the same phone, use split screen if supported so you can enter the code without closing the pairing dialog. Don't share codes or copy ADB private keys into this repository.

   For quick access, open **Developer options → Quick settings developer tiles** and enable **Wireless debugging**. Swipe down twice to open the Quick Settings drawer. If the tile is off the first page, use **Edit** (the pencil icon) to move it there. You can then toggle Wireless debugging from the drawer. [Android developer options guide](https://developer.android.com/studio/debug/dev-options).

4. On Linux, run `adb mdns services` and record the phone's `_adb-tls-connect._tcp` instance name (for example, `adb-SERIAL-INSTANCE`). Also identify the current connection address for manual troubleshooting. Connect to it if needed with `adb connect ADDRESS:CONNECTION_PORT`; check `adb devices -l`. If discovery fails, use the address on the main Wireless debugging screen. The automated recovery scripts require a discoverable mDNS instance, so resolve discovery before continuing with those steps. Replace `PHONE_TARGET` in later commands with the exact first-column value for the connected phone. Verify it with `adb -s PHONE_TARGET shell id`.

5. **Install phone recovery.** In Termux, copy the recovery files. When the editor opens, replace `REPLACE_WITH_ADB_INSTANCE` with the exact instance from step 4, then save and exit. Run the wrapper once to check discovery and pairing.

   ```sh
   cp termux/adb-recover.py ~/.termux-adb-recover.py
   cp termux/run-recovery.sh ~/.termux-run-adb-recovery.sh
   nano ~/.termux-run-adb-recovery.sh
   chmod 700 ~/.termux-run-adb-recovery.sh
   ~/.termux-run-adb-recovery.sh
   ```

   The script sends a multicast DNS query, tests matching local ports using the Termux ADB server on port 5038, and starts the installed Shizuku starter only when its server is absent. It records start attempts in `~/.termux-shizuku-start.log`.

6. **Schedule recovery.** If you already run `crond` at boot, keep that startup and skip the commands below. Otherwise, install and run the toolkit's startup script in Termux. Preserve existing cron entries.

   ```sh
   cp termux/boot-cron.sh ~/.termux/boot/start-cron
   chmod 700 ~/.termux/boot/start-cron
   ~/.termux/boot/start-cron
   ```

   Add this line with `EDITOR=nano crontab -e`:

   ```cron
   * * * * * /data/data/com.termux/files/home/.termux-run-adb-recovery.sh > /data/data/com.termux/files/home/.termux-adb-recover.log 2>&1
   ```

   The standalone boot script has not yet been verified on a fresh phone. Avoid starting duplicate cron daemons. Check `crontab -l` and the recovery log after a minute.

7. **Verify the first SSH connection and install the reconnect helper.** Use an interactive Linux terminal for the first SSH connection so you can review its host-key prompt. From the toolkit checkout, set the values for your phone and create the ADB forward. Replace all placeholders before running these commands.

   ```sh
   export ADB_INSTANCE='adb-SERIAL-INSTANCE'
   export TERMUX_USER='REPLACE_WITH_TERMUX_USERNAME'
   adb -s PHONE_TARGET forward --no-rebind tcp:18022 tcp:8022
   ssh -i ~/.ssh/codex_termux_ed25519 -p 18022 "${TERMUX_USER}@127.0.0.1" id
   ```

   If the forward reports that port 18022 is already in use, inspect `adb forward --list` and the owning process before proceeding. The helper uses this fixed port and may replace an existing ADB forward.

   Compare the SSH prompt's fingerprint with the one recorded in Termux before accepting it. If the prompt shows a different key type, obtain that key type's fingerprint in Termux first. For a passphrase-protected key, use `ssh-add ~/.ssh/codex_termux_ed25519` with an SSH agent available to the Linux shell that will run the helper. The helper uses batch mode and relies on the verified host-key entry and available key.

   ```sh
   install -d ~/.local/bin
   install -m 700 linux/connect-termux.py ~/.local/bin/connect-termux
   ~/.local/bin/connect-termux
   ```

   When mDNS discovery is unavailable, use the manual ADB connection and SSH command above while troubleshooting discovery. The helper requires mDNS and will not use a manually connected endpoint by itself. The helper discovers the phone, forwards Linux port 18022 to Termux port 8022, and runs `id` over SSH. Set `TERMUX_SSH_KEY` if you used a different key path. Set the two environment variables again in a new Linux session, or save them in your private Linux shell configuration. For direct SSH after a successful check, use the same `ssh` command without the trailing `id`.

8. **Verify after reboot.** Unlock the phone, reconnect to trusted Wi-Fi, and enable **Wireless debugging** from the Quick Settings tile. Approve any Android prompt, then wait at least a minute. From the agent's Linux environment, check `adb devices -l`. If the phone is missing, use the [ADB recovery checks](docs/recovery.md#linux-adb-cannot-find-or-connect-to-the-phone) to reconnect, then identify the current target and run:

   ```sh
   adb -s PHONE_TARGET shell id
   adb -s PHONE_TARGET shell pidof shizuku_server
   ~/.local/bin/connect-termux
   ```

   Success means the Android shell returns an identity, Shizuku reports a process ID, and the helper returns the Termux account's identity. In Termux, check that `~/.termux-adb-recover.log` was updated after reboot. The Shizuku start log is updated only when the recovery job attempts a start. For a failure, follow the [recovery guide](docs/recovery.md).

## Optional: use local ADB without Wi-Fi

[Enable local ADB for a temporary session](docs/local-adb.md) to access the phone through `127.0.0.1:5555` after turning off Wi-Fi and Wireless debugging. This was tested on one Android 16 Motorola; the listener is exposed on all interfaces, and reboot persistence is unverified. Read the security and cleanup instructions before enabling it.

## Give the agent a starting point

In the agent's project instructions or first task, name the authorized phone, the Linux environment containing its paired ADB client, the Termux SSH helper, and the [recovery guide](docs/recovery.md). Keep endpoint details and credentials in the appropriate local configuration.

Record the Termux username, ADB mDNS instance, SSH host-key fingerprint, and app sources in a private setup note. For background work, use the authorized Shizuku shell when it works in the current runtime. If the bridge is unavailable, run `adb devices -l` from the paired Linux environment, verify the target, and use `adb -s PHONE_TARGET shell`. For Termux commands, run the SSH helper and connect to the forwarded port. If discovery fails, check the recorded mDNS instance and ask the owner for the current Wireless debugging connection address when needed. Ask the owner to handle Android prompts or enable Phone Control for tasks that require the screen.

For example, after verifying the target with `adb devices -l`, the agent can use `adb -s PHONE_TARGET shell id` to verify Android shell access. After the SSH helper succeeds, it can run a Termux command with `ssh -i ~/.ssh/codex_termux_ed25519 -p 18022 "${TERMUX_USER}@127.0.0.1" id`. The owner can then request actual tasks and review their results.

## Automation boundaries

`linux/reconnect-monitor.sh` is an optional polling example, **not a working persistent service on the original Linux environment**: background processes did not survive the command session and systemd was unavailable. A suitable external service manager would be needed for unattended Linux-side reconnect. The phone-side cron does not make the Linux environment run, and an assistant does not initiate work unprompted.

The local Linux and Termux ADB servers are distinct (ports 5037 and 5038). Avoid mixing their keys or terminating a server used by other work. USB/Wi-Fi debugging, Shizuku and SSH provide powerful access; trust only devices and networks you intend to authorize.
