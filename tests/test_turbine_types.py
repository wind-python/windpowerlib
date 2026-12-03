"""
SPDX-License-Identifier: MIT
"""

import pandas as pd
import pytest

from windpowerlib.data import get_turbine_types


@pytest.mark.filterwarnings("error::FutureWarning")
@pytest.mark.parametrize("nullable", [False, True])
def test_turbine_types_curve_flags(monkeypatch, nullable):
    """Missing flags are false and both curve types survive the outer join."""
    data = pd.DataFrame(
        {
            "manufacturer": ["A", "B", "C", "D", "E"],
            "turbine_type": ["power", "cp", "both", "neither", "missing"],
            "has_power_curve": [True, False, True, False, None],
            "has_cp_curve": [None, True, True, False, None],
        }
    )
    if nullable:
        data = data.astype(
            {"has_power_curve": "boolean", "has_cp_curve": "boolean"}
        )
    monkeypatch.setattr(
        "windpowerlib.data.fetch_turbine_data_from_oedb", lambda: data.copy()
    )

    result = get_turbine_types("oedb", print_out=False)
    expected = pd.DataFrame(
        {
            "manufacturer": ["A", "B", "C"],
            "turbine_type": ["power", "cp", "both"],
            "has_power_curve": [True, False, True],
            "has_cp_curve": [False, True, True],
        }
    )
    pd.testing.assert_frame_equal(
        result[expected.columns].reset_index(drop=True), expected
    )


@pytest.mark.filterwarnings("error::FutureWarning")
def test_local_turbine_types_curve_flags():
    """The bundled catalog returns boolean curve flags without warnings."""
    result = get_turbine_types(print_out=False)
    flags = result[["has_power_curve", "has_cp_curve"]]
    assert (flags.dtypes == bool).all()
    assert flags.any(axis=1).all()
