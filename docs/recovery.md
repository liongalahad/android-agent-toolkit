# Recover background access

Use these checks from the agent's paired Linux shell or from Termux, as indicated. After each fix, rerun the failed check. Keep the phone owner available when Android requires an unlock, a permission decision, or a new pairing.

## After a reboot

1. Unlock the phone, reconnect to trusted Wi-Fi, and enable **Wireless debugging** from the Quick Settings tile. Review any Android prompt. Allow at least a minute for the Termux job.
2. In Linux, run `adb devices -l`. If the expected device is missing, follow the ADB checks below.
3. Run `~/.local/bin/connect-termux` with the configured `ADB_INSTANCE` and `TERMUX_USER`. In Termux, check the recovery logs and the Shizuku process if SSH or Shizuku is still unavailable.

## Linux ADB cannot find or connect to the phone

- Run `adb mdns services` and look for the expected `_adb-tls-connect._tcp` instance. If mDNS returns nothing, read the connection address on the main **Wireless debugging** screen and run `adb connect ADDRESS:CONNECTION_PORT` from Linux. The pairing dialog shows a different port. The reconnect helper and phone recovery script still require mDNS discovery. A manual connection alone does not provide their automatic discovery.
- If the device is offline, disconnect only the stale endpoint with `adb disconnect OLD_ADDRESS:OLD_PORT`, then connect to the current endpoint. If Android has lost the pairing, pair the affected client again with a fresh code. Recheck with `adb devices -l` and run `adb -s PHONE_TARGET shell id` against the verified target.
- If the Linux and Termux clients behave differently, check both servers separately. Use `adb -P 5038 devices -l` in Termux and `adb devices -l` in Linux. Each client has its own pairing.

## Linux ADB works but Termux SSH fails

1. In Termux, run `pidof sshd` and `whoami`. If the server is absent, run `sshd -o ListenAddress=127.0.0.1`. Check that the username matches `TERMUX_USER` and that `~/.ssh/authorized_keys` contains the Linux client's public key.
2. In Linux, run `adb -s PHONE_TARGET forward --list`. Confirm that your phone owns the `tcp:18022` to `tcp:8022` mapping. Inspect any port conflict before changing another connection's forward.
3. For a missing host-key entry, follow the [first SSH connection procedure](../README.md#set-up-the-phone-and-agent). If the key changed after reinstalling Termux or changing phones, verify the new fingerprint locally before removing the stale `[127.0.0.1]:18022` entry with `ssh-keygen -R '[127.0.0.1]:18022'`. If the private key has a passphrase, load it into an SSH agent available to the same Linux shell before running the helper.
4. Rerun the helper. A successful result displays the target and the Termux account's `id` output.

## Shizuku is stopped or the agent bridge fails

- In Termux, run `~/.termux-run-adb-recovery.sh` and inspect `~/.termux-shizuku-start.log`. A message about missing wireless debugging service points to discovery or Wireless debugging. Check the exact instance in the wrapper and whether the Termux ADB pairing still works.
- From the verified Linux target, run `adb -s PHONE_TARGET shell pidof shizuku_server`. If the starter script is missing or the installed Shizuku version doesn't work with the recovery script, start Shizuku through its app and recheck. [Shizuku setup and troubleshooting](https://shizuku.rikka.app/guide/setup/).
- If Shizuku is running but the shell bridge fails, check the client's authorization in Shizuku and verify that the bridge works from the client's current runtime. Use paired Linux ADB while diagnosing the bridge.

## Termux boot jobs or cron stopped

1. Open Termux and Termux:Boot, then check `ls -l ~/.termux/boot`, `crontab -l`, `pidof crond`, and `pidof sshd` in Termux. Review `~/.termux-adb-recover.log` and `~/.termux-shizuku-start.log`. The cron entry overwrites its recovery log on each run.
2. When the toolkit's boot scripts are installed, run `~/.termux/boot/start-cron` and `~/.termux/boot/codex-sshd` for the current session. If another scheduler manages those services, use its existing start command. Wait for a cron tick and confirm the log advances.
3. Review the device's battery and background settings for Termux, Termux:Boot, and Shizuku if failures recur. A wake lock and battery exemptions can improve reliability and may increase battery use. Boot scripts run at startup and do not continuously supervise later process exits.
4. If ADB is still available, `adb -s PHONE_TARGET shell dumpsys activity exit-info com.termux` can show recorded exit reasons. On the reference phone, both full service stops and cases where `sshd` and `crond` survived were observed. Treat Android's exit reason as evidence about the exit, and check the individual processes before restarting them.

For a Termux build that already permits Android's `run-as`, ADB can invoke the installed toolkit boot scripts without opening the Termux UI. Verify the target and try `adb -s PHONE_TARGET shell run-as com.termux id` first. If Android rejects `run-as`, open Termux and use the commands above.

```sh
adb -s PHONE_TARGET shell 'run-as com.termux /system/bin/sh -c '"'"'export HOME=/data/data/com.termux/files/home; export PATH=/data/data/com.termux/files/usr/bin:/system/bin; "$HOME/.termux/boot/start-cron" && "$HOME/.termux/boot/codex-sshd"'"'"''
```

This example assumes you installed both toolkit boot scripts and use their default names. Verify the processes and confirm SSH from Linux afterward.

## Recover when every shell route is down

Ask the owner to unlock the phone, enable Wireless debugging, and open Termux or Shizuku as needed. Pair any missing client from Android Settings. Resume with a harmless shell check before restarting services. The kit's phone-side cron can restore Shizuku only while Termux is running and Android permits the paired ADB connection.
