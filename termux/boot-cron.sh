#!/data/data/com.termux/files/usr/bin/sh
# Optional standalone scheduler startup for systems without a running crond.
export PATH="/data/data/com.termux/files/usr/bin:$PATH"
pidof crond >/dev/null 2>&1 || crond
