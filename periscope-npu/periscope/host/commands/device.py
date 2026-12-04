# -*- coding: utf-8 -*-
from . import transport

def get_proc_version():
    return transport.sh('cat /proc/version', hide=True).stdout.strip()

def get_available_tracers():
    return transport.sh('cat /sys/kernel/debug/tracing/available_tracers', hide=True).stdout.strip().split(' ')

def print_list():
    transport.sh('uname -a')

def reboot(bootimg=''):
    transport.sh('reboot', warn=True)

def unset_kptr_restrict():
    transport.sh('echo 0 > /proc/sys/kernel/kptr_restrict', warn=True)

def pull_kallsyms():
    unset_kptr_restrict()
    transport.sh('cat /proc/kallsyms > %s/kallsyms' % transport.RDIR)
    transport.pull('%s/kallsyms' % transport.RDIR, 'kallsyms')

def read_pstore():
    ret = transport.sh('ls /var/lib/systemd/pstore 2>/dev/null', hide=True, warn=True)
    records = [e for e in ret.stdout.split() if 'ramoops' in e]
    blob = ''
    for r in records:
        out = transport.sh('cat /var/lib/systemd/pstore/%s' % r, hide=True, warn=True)
        blob += '\n===== %s =====\n' % r + out.stdout
    return records, blob

def clear_pstore():
    transport.sh('rm -f /var/lib/systemd/pstore/*', warn=True)
