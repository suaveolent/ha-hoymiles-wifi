"""Check the raw temperature words supplied by single and three phase inverters."""

from dataclasses import replace
from datetime import timedelta
from unittest.mock import AsyncMock

from hoymiles_wifi.protobuf.RealDataNew_pb2 import RealDataNewReqDTO
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.hoymiles_wifi.const import CONF_DTU_SERIAL_NUMBER, DOMAIN
from custom_components.hoymiles_wifi.coordinator import (
    HoymilesRealDataUpdateCoordinator,
)
from custom_components.hoymiles_wifi.sensor import HoymilesDataSensorEntity
from custom_components.hoymiles_wifi.sensor_descriptions import HOYMILES_SENSORS


@pytest.mark.parametrize("group", ["sgs_data", "tgs_data"])
async def test_inverter_temperature(hass, group):
    """Decode unsigned temperature words without changing already signed data."""
    serial = "4143A01B0514"
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_DTU_SERIAL_NUMBER: serial})
    entry.add_to_hass(hass)
    coordinator = HoymilesRealDataUpdateCoordinator(
        hass=hass,
        dtu=AsyncMock(),
        config_entry=entry,
        update_interval=timedelta(seconds=35),
    )
    description = next(
        d for d in HOYMILES_SENSORS if d.key == f"{group}[<inverter_count>].temperature"
    )
    sensor = HoymilesDataSensorEntity(
        entry,
        replace(description, key=f"{group}[0].temperature", serial_number=serial),
        coordinator,
    )
    coordinator.data = RealDataNewReqDTO()
    sensor.update_state_value()
    assert sensor.native_value is None
    inverter = getattr(coordinator.data, group).add()
    for raw, celsius in [
        (0, 0),
        (235, 23.5),
        (-12, -1.2),
        (65535, -0.1),
        (65413, -12.3),
    ]:
        inverter.temperature = raw
        sensor.update_state_value()
        assert sensor.native_value == pytest.approx(celsius)
        assert inverter.temperature == raw
    await coordinator.async_shutdown()
