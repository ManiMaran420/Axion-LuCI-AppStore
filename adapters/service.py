"""Compile a restricted foreground procd stanza for offline review only."""
import re,shlex

def unit(text,approved):
    lines=[shlex.split(s,comments=True) for s in text.splitlines()]
    lines=[l for l in lines if l]
    if len(lines)!=3 or lines[0]!=['procd_open_instance'] or lines[2]!=['procd_close_instance']:
        raise ValueError('Only single foreground instances are supported')
    cmd=lines[1]
    if cmd[:2]!=['procd_set_param','command'] or len(cmd)<3 or cmd[2] not in approved:
        raise ValueError('Unreviewed service')
    executable,arguments=approved[cmd[2]]
    if cmd[3:]!=arguments or not executable.startswith('/usr/lib/axion/'):
        raise ValueError('Unreviewed arguments or path')
    if any(not re.fullmatch(r'[A-Za-z0-9_./=-]+',a) or '..' in a for a in [executable,*arguments]):
        raise ValueError('Nonliteral command')
    return """[Unit]
Description=Axion reviewed foreground process
[Service]
Type=simple
DynamicUser=yes
ProtectSystem=strict
ProtectHome=yes
PrivateNetwork=yes
PrivateDevices=yes
NoNewPrivileges=yes
CapabilityBoundingSet=
ExecStart="""+' '.join([executable,*arguments])+'\n'
