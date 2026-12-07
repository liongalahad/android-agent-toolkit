#!/usr/bin/env python3
import os, subprocess, sys

def run(*args):
    return subprocess.run(args, text=True, capture_output=True, timeout=15)

services = run('adb', 'mdns', 'services')
targets = [line.split()[-1] for line in services.stdout.splitlines() if os.environ['ADB_INSTANCE'] in line and '_adb-tls-connect._tcp' in line]
for target in targets:
    run('adb', 'connect', target)
    state = run('adb', '-s', target, 'get-state')
    if state.returncode != 0 or state.stdout.strip() != 'device':
        continue
    if run('adb', '-s', target, 'forward', 'tcp:18022', 'tcp:8022').returncode:
        continue
    result = run('ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=5', '-o', 'UpdateHostKeys=no', '-i', os.path.expanduser(os.environ.get('TERMUX_SSH_KEY', '~/.ssh/codex_termux_ed25519')), '-p', '18022', os.environ['TERMUX_USER'] + '@127.0.0.1', 'id')
    if result.returncode == 0:
        print('Connected to', target)
        print(result.stdout.strip())
        sys.exit(0)
    print('SSH failed:', result.stderr.strip(), file=sys.stderr)
print('Connection failed. Check Wireless debugging, network discovery, and Termux sshd.', file=sys.stderr)
sys.exit(1)
