# -*- coding: utf-8 -*-
import os, json, invoke
try:
    from pipes import quote
except ImportError:
    from shlex import quote

def _load_cfg():
    for path in [os.environ.get('PERISCOPE_CFG'), 'default.cfg',
                 os.path.join(os.path.dirname(__file__), '..', '..', 'default.cfg')]:
        if path and os.path.exists(path):
            try:
                return json.load(open(path))
            except Exception:
                pass
    return {}

_cfg = _load_cfg()
HOST = os.environ.get('PERISCOPE_SSH', _cfg.get('ssh', 'root@192.168.137.50'))
RDIR = os.environ.get('PERISCOPE_RDIR', _cfg.get('target_dir', '/home/orangepi/periscope'))
SSH_OPTS = _cfg.get('ssh_opts', '-o StrictHostKeyChecking=no -o ConnectTimeout=10 -o ServerAliveInterval=5 -o ServerAliveCountMax=3')

def sh(cmd, **kw):
    return invoke.run('ssh %s %s %s' % (SSH_OPTS, HOST, quote(cmd)), **kw)

def push(local, remote):
    return invoke.run('scp %s -r %s %s:%s' % (SSH_OPTS, local, HOST, remote))

def pull(remote, local='.'):
    return invoke.run('scp %s -r %s:%s %s' % (SSH_OPTS, HOST, remote, local))

def ensure_rdir():
    return sh('mkdir -p %s' % RDIR)
