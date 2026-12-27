"""
Testing the wind_turbine module.

SPDX-FileCopyrightText: 2019 oemof developer group <contact@oemof.org>
SPDX-License-Identifier: MIT
"""

import os

import numpy as np
import pandas as pd
import pytest

from windpowerlib import power_output
from windpowerlib.tools import WindpowerlibUserWarning
from windpowerlib.wind_turbine import (
    WindTurbine,
    WindTurbineGroup,
    get_turbine_data_from_file,
)


class TestWindTurbine:
    @classmethod
    def setup_class(cls):
        """Setup default values"""
        cls.source = os.path.join(os.path.dirname(__file__), "data")

    def test_warning(self, recwarn):
        test_turbine_data = {
            "hub_height": 100,
            "rotor_diameter": 80,
            "turbine_type": "turbine_not_in_file",
            "path": self.source,
        }
        assert WindTurbine(**test_turbine_data).power_curve is None
        assert recwarn.pop(WindpowerlibUserWarning)

    def test_get_turbine_data_from_file(self):
        # Raise FileNotFoundError due to missing
        with pytest.raises(FileNotFoundError):
            get_turbine_data_from_file(turbine_type="...", path="not_existent")

    @pytest.mark.filterwarnings("ignore:The WindTurbine")
    def test_string_representation_of_wind_turbine(self):
        assert "Wind turbine: ['hub height=120 m'" in repr(WindTurbine(120))

    def test_power_curve_is_of_wrong_type(self):
        """Error raising due to wrong type of WindTurbine.power_curve."""
        test_turbine_data = {
            "hub_height": 100,
            "rotor_diameter": 80,
            "turbine_type": "test_type",
            "power_curve": "string",
        }
        with pytest.raises(TypeError):
            WindTurbine(**test_turbine_data)

    def test_power_coefficient_curve_is_of_wrong_type(self):
        """Error raising due to wrong type of
        WindTurbine.power_coefficient_curve."""
        test_turbine_data = {
            "hub_height": 100,
            "rotor_diameter": 80,
            "turbine_type": "test_type",
            "power_coefficient_curve": "string",
        }
        with pytest.raises(TypeError):
            WindTurbine(**test_turbine_data)

    def test_to_group_method(self):
        example_turbine = {
            "hub_height": 100,
            "rotor_diameter": 70,
            "turbine_type": "DUMMY 3",
            "path": self.source,
        }
        e_t_1 = WindTurbine(**example_turbine)
        assert isinstance(e_t_1.to_group(), WindTurbineGroup)
        assert e_t_1.to_group(5).number_of_turbines == 5
        assert e_t_1.to_group(number_turbines=5).number_of_turbines == 5
        assert e_t_1.to_group(total_capacity=3e6).number_of_turbines == 2.0

    def test_wrongly_defined_to_group_method(self):
        example_turbine = {
            "hub_height": 100,
            "rotor_diameter": 70,
            "turbine_type": "DUMMY 3",
            "path": self.source,
        }
        e_t_1 = WindTurbine(**example_turbine)
        with pytest.raises(
            ValueError,
            match="The 'number' and the 'total_capacity' "
            "parameter are mutually exclusive.",
        ):
            e_t_1.to_group(5, 3000)

    def test_power_curve_is_sorted_by_wind_speed(self):
        """Power (coefficient) curves must be sorted by wind speed.

        Unsorted curves silently lead to wrong power output as
        :py:func:`numpy.interp` requires increasing wind speeds.
        """
        wind_speeds = [25.0, 20.0, 15.0, 10.0, 5.0, 0.0]
        power_values = [0.0, 2e6, 2e6, 1.5e6, 2e5, 0.0]
        cp_values = [0.1, 0.15, 0.3, 0.45, 0.4, 0.0]
        turbine = WindTurbine(
            hub_height=100,
            rotor_diameter=80,
            nominal_power=2e6,
            path=None,
            power_curve=pd.DataFrame(
                {"wind_speed": wind_speeds, "value": power_values}
            ),
            power_coefficient_curve={
                "wind_speed": wind_speeds,
                "value": cp_values,
            },
        )
        assert turbine.power_curve["wind_speed"].is_monotonic_increasing
        assert turbine.power_coefficient_curve[
            "wind_speed"
        ].is_monotonic_increasing
        # linear interpolation of the given value pairs
        assert power_output.power_curve(
            np.array([7.5]),
            turbine.power_curve["wind_speed"],
            turbine.power_curve["value"],
        ) == pytest.approx(np.array([8.5e5]))

    def test_create_unphysical_turbine(self):
        err_msg = "1/2rotor_diameter cannot be greater than hub_height"
        char = {
            "hub_height": 80,
            "rotor_diameter": 160,
            "turbine_type": "DUMMY 3",
            "path": self.source,
        }
        with pytest.raises(ValueError, match=err_msg):
            WindTurbine(**char)
