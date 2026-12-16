# Optional: local ADB without Wi-Fi

Legacy ADB over TCP can keep an authorized local ADB connection working after Wi-Fi and Wireless debugging are turned off. This is an optional, temporary session mode; it does not replace initial pairing or automate recovery. On a Motorola edge 70 fusion running Android 16, Linux ADB and Termux's ADB could run Android shell commands through `127.0.0.1:5555` with Wi-Fi and Wireless debugging off and mobile data enabled. Termux was tested by running its binaries under its app identity, not through the terminal UI. Other devices may behave differently. Reboot persistence was not tested; expect to repeat setup after a restart or daemon interruption.

**Security:** The tested daemon listened on `*:5555`, not only localhost. Other devices may reach it through available network interfaces when routing and firewall rules permit. Choosing `127.0.0.1` as the client address does not restrict the listener. The device reported `ro.adb.secure=1`, but rejection of an unauthorized key was not tested. No rootless method to bind the daemon only to localhost was verified. Use this mode only when you accept that exposure, and turn it off when finished. Do not disable ADB authentication, share keys, or expose the port deliberately.

## Activate

Start with a working, authorized ADB connection as described in the [main setup](../README.md#set-up-the-phone-and-agent). On Linux, identify the exact connected target from `adb devices -l`, then replace `PHONE_TARGET` below with its first-column value. Verify mobile internet first if your agent needs an online connection while Wi-Fi is off; changing networks can interrupt your session.

```sh
adb -s PHONE_TARGET shell id
adb -s PHONE_TARGET tcpip 5555
adb connect 127.0.0.1:5555
adb -s 127.0.0.1:5555 shell id
```

If the local connection is unauthorized, follow the device's authorization prompt; do not copy private ADB keys between clients. Once the local shell succeeds, turn off Wireless debugging in Android Settings, then verify `adb -s 127.0.0.1:5555 shell id` again. Turn off Wi-Fi and repeat the check. If any step fails, restore Wi-Fi and Wireless debugging and use the [recovery guide](recovery.md).

To use Termux's separate ADB server, run in Termux:

```sh
adb -P 5038 connect 127.0.0.1:5555
adb -P 5038 -s 127.0.0.1:5555 shell id
```

The Termux client needs its own authorized key. ADB access is distinct from Termux SSH access; existing discovery-based helpers may require Wi-Fi and do not automatically select this connection.

## Deactivate and verify

While the local connection is still available, run from Linux:

```sh
adb -s 127.0.0.1:5555 usb
```

This restarts adbd in USB mode and drops the local connection. Check that port 5555 is closed from Linux:

```sh
python3 -c 'import socket; s = socket.socket(); s.settimeout(3); r = s.connect_ex(("127.0.0.1", 5555)); s.close(); print("closed (connection refused)" if r == 111 else "result:", r)'
```

A timeout or another error is not proof that the listener has closed. Restore Wi-Fi and Wireless debugging as needed, reconnect via the original paired connection, and check `adb -s PHONE_TARGET shell 'ss -lnt | grep :5555'`: no matching listener confirms the port is closed. The command `adb disconnect 127.0.0.1:5555` alone only disconnects a client; it does not stop the daemon listening. Avoid deleting keys or revoking pairings during cleanup.
