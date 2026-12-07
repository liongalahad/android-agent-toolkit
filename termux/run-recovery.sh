#!/data/data/com.termux/files/usr/bin/sh
# Set this to your phone's mDNS instance name, e.g. adb-SERIAL-INSTANCE.
export ADB_INSTANCE='REPLACE_WITH_ADB_INSTANCE'
exec /data/data/com.termux/files/usr/bin/python "$HOME/.termux-adb-recover.py"
