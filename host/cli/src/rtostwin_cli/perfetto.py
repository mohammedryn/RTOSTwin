"""Chrome Trace Event JSON import for Perfetto; observations are instant events."""


def export_perfetto(capture):
    traces, domains = [], []
    current = {}
    omitted_unknown = omitted_range = 0
    for event in capture.events:
        frequency = event.frequency_hz
        if not frequency or event.epoch is None or event.timestamp == 0xffffffffffffffff:
            omitted_unknown += 1
            continue
        key = (event.session_id, event.epoch, frequency)
        domain = current.get(key)
        if domain is None or event.timestamp < domain['last_ticks']:
            domain = {'pid': len(domains) + 1, 'session_id': event.session_id, 'epoch': event.epoch,
                      'frequency_hz': frequency, 'origin_ticks': str(event.timestamp),
                      'last_ticks': event.timestamp}
            current[key] = domain
            domains.append(domain)
            traces.append({'ph': 'M', 'name': 'process_name', 'pid': domain['pid'], 'tid': 1,
                           'args': {'name': f"session {event.session_id:08x}, epoch {event.epoch}, domain {domain['pid']}"}})
        domain['last_ticks'] = event.timestamp
        # Integer microseconds avoid IEEE-754 precision loss. Original ticks are
        # retained as decimal strings; sub-microsecond positions round down.
        microseconds = (event.timestamp - int(domain['origin_ticks'])) * 1000000 // frequency
        if microseconds > 2**53 - 1:
            omitted_range += 1
            continue
        traces.append({'ph': 'i', 's': 't', 'name': f'event 0x{event.id:04x}', 'cat': 'rtostwin',
                       'pid': domain['pid'], 'tid': 1, 'ts': microseconds,
                       'args': {'timestamp_ticks': str(event.timestamp), 'sequence': event.sequence,
                                'id': event.id, 'flags': event.flags, 'arg0': event.arg0, 'arg1': event.arg1,
                                'object_name': event.object_name, 'session_id': event.session_id,
                                'epoch': event.epoch}})
    return {'traceEvents': traces, 'displayTimeUnit': 'ms',
            'metadata': {'format': 'RTOSTwin instant observations, schema 1', 'raw_sha256': capture.raw_sha256,
                         'cross_domain_alignment': 'unavailable', 'timestamp_rounding': 'down to integer microseconds',
                         'domains': [{k: v for k, v in d.items() if k != 'last_ticks'} for d in domains],
                         'omitted_unknown_time_events': omitted_unknown, 'omitted_out_of_range_events': omitted_range,
                         'limitations': list(capture.limitations) + [
                             'Each clock domain starts at zero independently; do not compare timing across domains.',
                             'Instant records do not establish task execution durations or Linux scheduler intervals.']}}
