# -*- coding: utf-8 -*-
from . import transport
from invoke import exceptions
import re

TRACING = '/sys/kernel/debug/tracing'
OPTS = TRACING + '/options'

def set_current_tracer():
    assert get_current_tracer() == 'nop'
    transport.sh('echo hwiotrace > %s/current_tracer' % TRACING)

def unset_current_tracer():
    assert get_current_tracer() == 'hwiotrace'
    deactivate()
    transport.sh('echo nop > %s/current_tracer' % TRACING)

def get_current_tracer():
    return transport.sh('cat %s/current_tracer' % TRACING, hide=True).stdout.strip()

def activate(id=None, ctx=None, drv=None):
    assert id or ctx or drv
    assert get_current_tracer() == 'hwiotrace'
    if id:   set_id_filter(str(id))
    elif ctx: set_ctx_filter(str(ctx))
    elif drv: set_drv_filter(str(drv))

def deactivate():
    assert get_current_tracer() == 'hwiotrace'
    _, probes = get_available_probes()
    for p in probes:
        if p['state'] == 'TRACING':
            unset_id_filter(p['id'])

def is_active(id=None, ctx=None):
    assert id or ctx
    assert get_current_tracer() == 'hwiotrace'
    _, probes = get_available_probes()
    for p in probes:
        if id and id == p['id']:   return p['state'] == 'TRACING'
        if ctx and ctx == p['ctx']: return p['state'] == 'TRACING'
    return False

def trace(seconds=1):
    assert get_current_tracer() == 'hwiotrace'
    _, probes = get_active_probes()
    if len(probes) == 0:
        raise Exception('No active probes')
    transport.sh('echo 1 > %s/tracing_on' % TRACING)
    try:
        transport.sh('timeout %s cat %s/trace_pipe > %s/trace_pipe'
                     % (seconds, TRACING, transport.RDIR), echo=True, warn=True)
    except exceptions.UnexpectedExit as e:
        print(e)
    except KeyboardInterrupt as e:
        transport.sh('echo 0 > %s/tracing_on' % TRACING)
        raise e
    transport.sh('echo 0 > %s/tracing_on' % TRACING)
    probe_ctxs = ','.join([p['ctx'] for p in probes])
    transport.pull('%s/trace_pipe' % transport.RDIR, 'trace_pipe.%s' % probe_ctxs)

def is_tracing():
    return transport.sh('cat %s/tracing_on' % TRACING, hide=True).stdout.strip() == '1'

def pull_trace_pipe():
    transport.pull('%s/trace_pipe' % transport.RDIR, 'trace_pipe')

def get_active_probes():
    return get_available_probes(True)

def get_available_probes(active_only=False):
    probes = []
    ret = transport.sh('cat %s/hwio_available_probes' % OPTS, hide=True)
    lines = ret.stdout.strip().split('\n')
    columns = [c.lower() for c in lines.pop(0).split()]
    for i in range(1, len(lines)):
        tr = lines[-i].split()
        p = {}
        for j in range(0, len(columns)):
            p[columns[j]] = tr[j].strip()
        if active_only and p['state'] != 'TRACING':
            continue
        probes.append(p)
    return columns, probes

def get_available_mappings():
    mappings = []
    ret = transport.sh('cat %s/hwio_available_mappings' % OPTS, hide=True)
    lines = ret.stdout.strip().split('\n')
    columns = [c.lower() for c in lines.pop(0).split()]
    for i in range(1, len(lines)):
        tr = lines[-i].split()
        m = {}
        for j in range(0, len(columns)):
            m[columns[j]] = tr[j]
            if columns[j].isnumeric():
                m[columns[j]] = int(tr[j])
        mappings.append(m)
    return columns, mappings

def set_drv_filter(v):   transport.sh('echo %s > %s/hwio_drv_set_filter' % (v, OPTS))
def unset_drv_filter(v): transport.sh('echo %s > %s/hwio_drv_unset_filter' % (v, OPTS))
def set_ctx_filter(v):   transport.sh('echo %s > %s/hwio_ctx_set_filter' % (v, OPTS))
def unset_ctx_filter(v): transport.sh('echo %s > %s/hwio_ctx_unset_filter' % (v, OPTS))
def set_id_filter(v):    transport.sh('echo %s > %s/hwio_id_set_filter' % (v, OPTS))
def unset_id_filter(v):  transport.sh('echo %s > %s/hwio_id_unset_filter' % (v, OPTS))

NPU_PHYS = '0xfdab0000'   # base registri NPU (DT: npu@fdab0000), stabile tra i boot

def _ioremap_va_for_phys(phys=NPU_PHYS):
    key = phys.lower().replace('0x', '')
    ret = transport.sh('grep -i ioremap /proc/vmallocinfo', hide=True, warn=True)
    for line in ret.stdout.splitlines():
        if 'phys=' in line and key in line.lower():
            va = line.split('-')[0].strip()
            try:
                return int(va, 16)
            except ValueError:
                return None
    return None

def discover_npu_ctx(phys=None):
    # Identifica la NPU per NAME+TYPE+SIZE del probe: robusto all'hashing dei VA
    # in /proc/vmallocinfo e al cambio del ctx a ogni boot.
    if get_current_tracer() != 'hwiotrace':
        set_current_tracer()
    _, probes = get_available_probes()
    for p in probes:
        if (p.get('type') == 'MMIO'
                and p.get('name') == '__devm_ioremap.devm_ioremap.'
                and str(p.get('size')) == '65536'):
            return p['ctx']
    return None
