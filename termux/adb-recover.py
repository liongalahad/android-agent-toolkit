#!/data/data/com.termux/files/usr/bin/python
import os, socket, struct, subprocess, time
# Cron and SSH may not provide Termux's temporary-directory environment.
os.environ['TMPDIR'] = '/data/data/com.termux/files/usr/tmp'
os.makedirs(os.environ['TMPDIR'], exist_ok=True)
ADB='/data/data/com.termux/files/usr/bin/adb'
INSTANCE=os.environ.get('ADB_INSTANCE', '').lower()
if not INSTANCE:
    raise SystemExit('Set ADB_INSTANCE to the wireless ADB mDNS instance name')
def name(data, pos):
    labels=[]; end=None; seen=set()
    while True:
        if pos in seen or pos >= len(data): raise ValueError('bad DNS name')
        seen.add(pos); n=data[pos]
        if n & 0xc0 == 0xc0:
            if end is None: end=pos+2
            pos=((n & 0x3f)<<8)|data[pos+1]; continue
        pos+=1
        if n==0: return '.'.join(labels).lower(), end or pos
        labels.append(data[pos:pos+n].decode('utf8','replace')); pos+=n
def discover():
    labels='_adb-tls-connect._tcp.local'.split('.')
    query=b''.join(bytes([len(x)])+x.encode() for x in labels)+b'\0'
    packet=struct.pack('!HHHHHH',0,0,1,0,0,0)+query+struct.pack('!HH',12,0x8001)
    ports=set()
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.settimeout(2); s.sendto(packet,('224.0.0.251',5353)); deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            try: data,_=s.recvfrom(9000)
            except socket.timeout: continue
            try:
                _,_,qd,an,ns,ar=struct.unpack_from('!HHHHHH',data); p=12
                for _ in range(qd): _,p=name(data,p); p+=4
                for _ in range(an+ns+ar):
                    owner,p=name(data,p); typ,cls,ttl,length=struct.unpack_from('!HHIH',data,p); p+=10
                    if typ==33 and owner.startswith(INSTANCE) and length>=6:
                        ports.add(struct.unpack_from('!H',data,p+4)[0])
                    p+=length
            except (ValueError,IndexError,struct.error): continue
    return ports

def adb(*args): return subprocess.run([ADB,'-P','5038',*args],capture_output=True,text=True,timeout=12)
ports=discover()
if not ports: print('Wireless debugging service not found'); raise SystemExit(0)
target=None
for port in ports:
    candidate=f'127.0.0.1:{port}'
    r=adb('connect',candidate)
    if r.stdout.startswith(('connected to','already connected to')):
        target=candidate; break
if not target: print('No discovered ADB port accepted a connection'); raise SystemExit(1)
r=adb('-s',target,'shell','pidof shizuku_server')
if r.returncode==0 and r.stdout.strip(): print('ADB connected; Shizuku already running'); raise SystemExit(0)
command='p=$(pm path moe.shizuku.privileged.api | head -n 1); p=${p#package:}; d=${p%/*}; for f in "$d"/lib/arm64/libshizuku.so "$d"/lib/arm/libshizuku.so; do if [ -x "$f" ]; then "$f"; exit $?; fi; done; if [ -f /sdcard/Android/data/moe.shizuku.privileged.api/start.sh ]; then sh /sdcard/Android/data/moe.shizuku.privileged.api/start.sh; else echo "Shizuku starter missing"; exit 1; fi'
r=adb('-s',target,'shell',command)
with open(os.path.expanduser('~/.termux-shizuku-start.log'), 'a') as log: print(time.strftime('%Y-%m-%d %H:%M:%S'), 'Shizuku start:', r.returncode, r.stdout.strip(), r.stderr.strip(), file=log)
print('Shizuku start:',r.returncode,r.stdout.strip(),r.stderr.strip())
raise SystemExit(r.returncode)
