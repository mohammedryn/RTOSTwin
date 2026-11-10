"""Declared ownership checks; no discovery of undeclared application use."""
from dataclasses import asdict, dataclass, field
from .hardware import HardwareError, _fields, _text


@dataclass
class ResourceValidationReport:
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    unavailable_hardware_checks: list = field(default_factory=lambda: [
        'Undeclared resource use and live register state cannot be discovered from configuration.',
        'Board clock, transport, DMA and timing still require physical verification.'])
    coverage: list = field(default_factory=list)

    @property
    def ok(self): return not self.errors

    def to_dict(self): return dict(asdict(self), ok=self.ok)


def validate_resources(model, reservations=None):
    report = ResourceValidationReport(coverage=[asdict(c) for c in model.checks])
    hardware = model.definition.hardware
    entries = hardware['reservations'] if reservations is None else reservations
    if type(entries) is not list or len(entries) > 128:
        report.errors.append('hardware.reservations: must be an array of at most 128 entries')
        return report
    seen = set()
    for index, entry in enumerate(entries):
        path = f'hardware.reservations[{index}]'
        try:
            _fields(entry, path, ('id', 'owner', 'access'), ('arbiter',))
            for name in ('id', 'owner'): _text(entry[name], path+'.'+name)
            if entry['id'] in seen: raise HardwareError(path+'.id: duplicate reservation')
            seen.add(entry['id'])
            if entry['access'] not in ('exclusive', 'shared'): raise HardwareError(path+'.access: choose exclusive or shared')
            if entry['access'] == 'shared':
                _text(entry.get('arbiter'), path+'.arbiter')
            elif 'arbiter' in entry:
                raise HardwareError(path+'.arbiter: applies only to shared resources')
            if entry['id'] in model.required_resources and (entry['owner'] != 'rtostwin' or entry['access'] != 'exclusive'):
                raise HardwareError(path+'.id: '+entry['id']+' conflicts with the dedicated selected backend; no shared driver arbiter is implemented')
        except HardwareError as error:
            report.errors.append(str(error))
    if hardware['mode'] == 'owned':
        for resource in model.required_resources:
            if resource not in hardware['grants']:
                report.errors.append('hardware.grants: missing explicit exclusive grant for '+resource)
    elif hardware['grants']:
        report.errors.append('hardware.grants: initialization grants require mode owned')
    return report
