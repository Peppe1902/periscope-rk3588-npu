def parse(tracefile):
    # Adattamento NPU: gli accessi MMIO avvengono in contesto processo,
    # fuori dai marker softirq START/END -> non richiediamo 'started' e
    # raccogliamo l'intera cattura come un unico task. Solo le READ sono
    # input fuzzabile (le write le esegue il driver con valori propri).
    tasks = list()
    buffers = dict()
    accesses = list()
    try:
        trace = open(tracefile, 'r')
        for line in trace:
            columns = line.split()
            if not columns:
                continue
            kind = columns[0]
            if kind == 'MAP':
                map_id = columns[2]
                buffers[map_id] = {
                    'size': int(columns[5], 16),
                    'ctx': int(columns[6], 16),
                }
            elif kind == 'UNMAP':
                buffers.pop(columns[2], None)
            elif kind == 'R':
                map_id = columns[3]
                if map_id in buffers:
                    accesses.append({
                        'kind': 'R',
                        'map_id': map_id,
                        'ctx': int(columns[7], 16),
                        'offset': int(columns[4], 16),
                        'vaddr': int(columns[5], 16),
                        'width': int(columns[1]),
                        'value': int(columns[6], 16),
                    })
    finally:
        trace.close()
    if accesses and buffers:
        tasks.append({'buffers': dict(buffers), 'accesses': accesses})
    return tasks
