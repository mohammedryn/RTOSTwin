import pytest
from rtostwin_cli.hardware import HardwareError, resolve_hardware
from rtostwin_cli.resources import validate_resources
from test_hardware_schema import reference_sections


def test_conflicting_declared_reservation_is_rejected():
    model = resolve_hardware(reference_sections())
    report = validate_resources(model, [{'id': 'pin:PA2', 'owner': 'console', 'access': 'exclusive'}])
    assert not report.ok and 'pin:PA2' in report.errors[0]
    assert report.unavailable_hardware_checks


def test_shared_uart_cannot_claim_an_unimplemented_arbiter():
    model = resolve_hardware(reference_sections())
    report = validate_resources(model, [{'id': 'uart:USART2', 'owner': 'console',
                                        'access': 'shared', 'arbiter': 'my_mux'}])
    assert not report.ok


def test_owned_mode_requires_every_explicit_grant():
    data = reference_sections(); data['hardware']['mode'] = 'owned'
    model = resolve_hardware(data)
    assert not validate_resources(model, []).ok
    data['hardware']['grants'] = list(model.required_resources)
    assert validate_resources(resolve_hardware(data), []).ok
    data['hardware']['grants'].append('system_clock')
    with pytest.raises(HardwareError, match='grants'):
        resolve_hardware(data)


def test_undeclared_resources_and_live_register_state_remain_unavailable():
    model = resolve_hardware(reference_sections())
    report = validate_resources(model, [])
    assert report.ok
    assert any('undeclared' in s.lower() for s in report.unavailable_hardware_checks)
    assert all(c['status'] in ('proven', 'user_asserted', 'unavailable') for c in report.coverage)


def test_duplicate_or_malformed_reservations_are_field_errors():
    model = resolve_hardware(reference_sections())
    reservation = {'id': 'pin:PA1', 'owner': 'application', 'access': 'exclusive'}
    assert not validate_resources(model, [reservation, reservation]).ok
    assert not validate_resources(model, [{'id': 'pin:PA2', 'owner': True}]).ok
