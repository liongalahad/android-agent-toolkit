#!/data/data/com.termux/files/usr/bin/sh
pidof sshd >/dev/null 2>&1 || sshd -o ListenAddress=127.0.0.1
