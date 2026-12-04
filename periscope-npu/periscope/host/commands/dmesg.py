# -*- coding: utf-8 -*-
import os
from . import transport

# firme cercate nel dmesg vivo (niente pstore / seriale)
CRASH_MARKERS = ['BUG:', 'KASAN:', 'Unable to handle kernel', 'Internal error:', 'kernel BUG at', 'WARNING: CPU:']

def show(s, num_lines=10):
    if s: transport.sh('dmesg | grep %s' % s, warn=True)
    else: transport.sh('dmesg | tail -%d' % num_lines)

def pull():
    # NIENTE warn: deve sollevare se la board e' offline (serve al manager)
    transport.sh('dmesg > %s/dmesg' % transport.RDIR)
    return transport.pull('%s/dmesg' % transport.RDIR, 'dmesg')

def has_crash(dmesgfile='dmesg'):
    try: data = open(dmesgfile).read()
    except IOError: return False
    return any(m in data for m in CRASH_MARKERS)

def check_last_dmesg():
    return has_crash('dmesg')

def pull_last_dmesg():
    # dmesg vivo + dettagli dei leak da kmemleak
    transport.sh('echo scan > /sys/kernel/debug/kmemleak 2>/dev/null; '
                 '( dmesg; echo; cat /sys/kernel/debug/kmemleak 2>/dev/null ) '
                 '> %s/last_dmesg' % transport.RDIR, warn=True)
    transport.pull('%s/last_dmesg' % transport.RDIR, 'last_dmesg')

def clear():
    # svuota ring buffer + leak gia' visti: il prossimo crash e' "nuovo"
    transport.sh('dmesg -C 2>/dev/null; echo clear > /sys/kernel/debug/kmemleak 2>/dev/null',
                 warn=True)
