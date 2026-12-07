#!/bin/sh
while :; do
  "$HOME/.local/bin/connect-termux" >> "$HOME/.local/termux-reconnect.log" 2>&1
  sleep 30
done
