# -*- coding: utf-8 -*-
import os, glob, shutil, filecmp
from . import transport

def run():
    kill()
    transport.sh('setsid nohup %s/run-afl.sh </dev/null >/dev/null 2>&1 &' % transport.RDIR, warn=True)

def check():
    proc_ids = []
    try:
        ret = transport.sh('ps -ef | grep -v grep | grep fuzzer', hide=True, warn=True)
        for proc in ret.stdout.strip().split('\n'):
            cols = proc.split()
            if len(cols) > 1:
                proc_ids.append(cols[1])
    except BaseException as e:
        print(e)
    return proc_ids

def kill():
    ids = check()
    if ids:
        try: transport.sh('kill ' + ' '.join(ids), warn=True)
        except BaseException as e: print(e)

def minimize_corpus(dir_host):
    if dir_host.endswith('/'): dir_host = dir_host[:-1]
    if not os.path.isdir(dir_host):
        raise Exception("corpus dir " + dir_host + " invalid")
    kill()
    dir_dev = '%s/%s' % (transport.RDIR, os.path.basename(dir_host))
    transport.sh('rm -rf %s' % dir_dev, warn=True)
    transport.push(dir_host, transport.RDIR)
    bak, mn = dir_dev + '.bak', dir_dev + '.min'
    transport.sh('rm -rf %s' % mn, warn=True)
    transport.sh('%s/afl-cmin -i %s -o %s -- %s/executor @@'
                 % (transport.RDIR, dir_dev, mn, transport.RDIR), echo=True, warn=True)
    transport.sh('rm -rf %s' % bak, warn=True)
    transport.sh('mv %s %s' % (dir_dev, bak), warn=True)
    transport.sh('mv %s %s' % (mn, dir_dev), warn=True)
    mh = dir_host + '.min'
    if os.path.exists(mh): shutil.rmtree(mh)
    transport.pull(dir_dev, mh)

def get_fuzzer_stats():
    return transport.sh('cat %s/out/fuzzer_stats' % transport.RDIR, hide=True, warn=True).stdout.strip()

def push_executor(basedir):
    transport.ensure_rdir()
    transport.push(os.path.join(basedir, 'bin/arm64/executor'), transport.RDIR)
    transport.sh('chmod +x %s/executor' % transport.RDIR)

def push_fuzzer(basedir):
    transport.ensure_rdir()
    transport.push(os.path.join(basedir, 'bin/arm64/fuzzer'), transport.RDIR)
    transport.sh('chmod +x %s/fuzzer' % transport.RDIR)

def push_fuzzer_scripts(basedir):
    transport.ensure_rdir()
    for name, src in [('run-afl.sh','fuzzer/run-afl.sh'),
                      ('afl-cmin','bin/arm64/afl-cmin'),
                      ('afl-showmap','bin/arm64/afl-showmap')]:
        transport.push(os.path.join(basedir, src), transport.RDIR)
        transport.sh('chmod +x %s/%s' % (transport.RDIR, name))

def push_executables(basedir):
    push_executor(basedir); push_fuzzer(basedir); push_fuzzer_scripts(basedir)

def push_seed(seeddir):
    base = os.path.basename(os.path.relpath(seeddir))
    transport.ensure_rdir()
    transport.sh('rm -rf %s/%s' % (transport.RDIR, base), warn=True)
    transport.push(seeddir, transport.RDIR)

def pull_corpus():
    if os.path.exists('./queue'): shutil.rmtree('./queue')
    ret = transport.sh('test -d %s/out/queue && echo yes' % transport.RDIR, hide=True, warn=True)
    if 'yes' not in ret.stdout:
        return
    transport.pull('%s/out/queue' % transport.RDIR, '.')

def check_queue_len():
    pull_corpus(); return len(glob.glob('./queue/*'))

def remove_from_corpus(cur_input):
    if not os.path.exists(cur_input):
        raise Exception("cur_input missing")
    pull_corpus()
    for e in glob.glob('./queue/*'):
        if filecmp.cmp(cur_input, e):
            transport.sh('rm %s/out/queue/%s' % (transport.RDIR, os.path.basename(e)), warn=True)
            return True
    return False

def remove_from_corpus_all(path):
    if not os.path.isdir(path): raise Exception("dir missing")
    pull_corpus()
    for item in glob.glob(os.path.join(path, '*')):
        for c in glob.glob('./queue/*'):
            if filecmp.cmp(item, c):
                transport.sh('rm %s/out/queue/%s' % (transport.RDIR, os.path.basename(c)), warn=True)

def pull_cur_input():
    if os.path.exists('.cur_input'): os.remove('.cur_input')
    transport.pull('%s/out/.cur_input' % transport.RDIR, '.cur_input')

def blacklist(input):
    transport.sh('mkdir -p %s/out/blacklist' % transport.RDIR, warn=True)
    transport.push(input, '%s/out/blacklist' % transport.RDIR)

def check_crashes():
    return transport.sh('ls %s/out/crashes' % transport.RDIR, warn=True).stdout.strip()
