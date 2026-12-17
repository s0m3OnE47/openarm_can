"""Stop-search guard tests with a stub binding and no bus or devices."""

import runpy
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest


@pytest.fixture
def calibration(monkeypatch):
    monkeypatch.setitem(sys.modules, 'openarm_can',
                        SimpleNamespace(MITParam=lambda *params: params))
    script = Path(__file__).parents[1] / \
        'setup/openarm-can-zero-position-calibration'
    module = runpy.run_path(str(script))
    monkeypatch.setattr(module['time'], 'sleep', lambda _: None)
    return SimpleNamespace(**module)


@pytest.mark.parametrize('name,count,span', [('J1', 7, 280), ('GRIPPER', 1, 60)])
def test_a_missing_stop_aborts(calibration, name, count, span):
    calls = []
    motor = SimpleNamespace(get_position=lambda: 0, get_velocity=lambda: 0,
                            get_torque=lambda: 0)
    component = SimpleNamespace(get_motors=lambda: [motor] * count,
                                mit_control_one=lambda i, p: calls.append((i, p)))
    with pytest.raises(RuntimeError, match='no stop detected'):
        calibration.bump_to_limit(
            SimpleNamespace(recv_all=lambda: None), component,
            getattr(calibration.JointID, name), calibration.MECH_LIM_V1,
            step_deg=10)
    assert all(i == 0 for i, _ in calls)
    assert len(calls) == int(1.2 * span / 10)
    assert np.degrees(calls[-1][1][2]) <= 1.2 * span
    if name == 'GRIPPER':
        assert calls[-1][1][:2] == (15, 0.5)


def test_distinct_joint_keys(calibration):
    assert len(calibration.MECH_LIM_V1) == 8
    assert len(calibration.MECH_LIM_V2_RIGHT) == 8
    assert len(calibration.MECH_LIM_V2_LEFT) == 8
