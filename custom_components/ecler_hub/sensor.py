"""Piattaforma Sensor per Ecler HUB Series.

Fornisce entità sensor per il monitoraggio:
- VU meter input
- VU meter output
- Stato connessione
"""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import DeviceInfo, EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import EclerHubCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Configura le entità sensor dalla config entry."""
    coordinator: EclerHubCoordinator = hass.data[DOMAIN][entry.entry_id]

    entities: list[SensorEntity] = []

    # Sensore stato connessione
    entities.append(EclerConnectionSensor(coordinator))

    # VU meter per ogni input
    for input_idx in range(1, coordinator.num_inputs + 1):
        entities.append(
            EclerInputVUSensor(coordinator, input_idx)
        )

    # VU meter per ogni output
    for output_idx in range(1, coordinator.num_outputs + 1):
        entities.append(
            EclerOutputVUSensor(coordinator, output_idx)
        )

    async_add_entities(entities)


class EclerConnectionSensor(CoordinatorEntity[EclerHubCoordinator], SensorEntity):
    """Sensore per lo stato di connessione."""

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:lan-connect"

    def __init__(self, coordinator: EclerHubCoordinator) -> None:
        """Inizializza l'entità."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.host}_connection"
        self._attr_name = "Stato Connessione"

    @property
    def device_info(self) -> DeviceInfo:
        """Restituisce informazioni sul dispositivo."""
        return self.coordinator.device_info

    @property
    def native_value(self) -> str:
        """Restituisce lo stato corrente."""
        return "Connesso" if self.coordinator.protocol.connected else "Disconnesso"

    @property
    def icon(self) -> str:
        """Restituisce l'icona basata sullo stato."""
        return "mdi:lan-connect" if self.coordinator.protocol.connected else "mdi:lan-disconnect"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Restituisce attributi extra."""
        info = self.coordinator.protocol.state.device_info
        return {
            "host": self.coordinator.host,
            "model": info.model,
            "firmware": info.version,
            "mac_address": info.mac_address,
        }


class EclerInputVUSensor(CoordinatorEntity[EclerHubCoordinator], SensorEntity):
    """Sensore VU meter per un ingresso."""

    _attr_has_entity_name = True
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:volume-vibrate"

    def __init__(
        self,
        coordinator: EclerHubCoordinator,
        input_idx: int,
    ) -> None:
        """Inizializza l'entità."""
        super().__init__(coordinator)
        self._input_idx = input_idx
        self._attr_unique_id = f"{coordinator.host}_input_{input_idx}_vu"

    @property
    def device_info(self) -> DeviceInfo:
        """Restituisce informazioni sul dispositivo."""
        return self.coordinator.device_info

    @property
    def name(self) -> str:
        """Restituisce il nome dell'entità."""
        input_ch = self.coordinator.protocol.state.inputs.get(self._input_idx)
        input_name = input_ch.name if input_ch and input_ch.name else f"Input {self._input_idx}"
        return f"{input_name} VU"

    @property
    def available(self) -> bool:
        """Restituisce True se disponibile."""
        return self.coordinator.protocol.connected

    @property
    def native_value(self) -> int | None:
        """Restituisce il valore VU corrente."""
        input_ch = self.coordinator.protocol.state.inputs.get(self._input_idx)
        if input_ch:
            return input_ch.vu_meter
        return None


class EclerOutputVUSensor(CoordinatorEntity[EclerHubCoordinator], SensorEntity):
    """Sensore VU meter per un'uscita."""

    _attr_has_entity_name = True
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:volume-vibrate"

    def __init__(
        self,
        coordinator: EclerHubCoordinator,
        output_idx: int,
    ) -> None:
        """Inizializza l'entità."""
        super().__init__(coordinator)
        self._output_idx = output_idx
        self._attr_unique_id = f"{coordinator.host}_output_{output_idx}_vu"

    @property
    def device_info(self) -> DeviceInfo:
        """Restituisce informazioni sul dispositivo."""
        return self.coordinator.device_info

    @property
    def name(self) -> str:
        """Restituisce il nome dell'entità."""
        output = self.coordinator.protocol.state.outputs.get(self._output_idx)
        output_name = output.name if output and output.name else f"Zona {self._output_idx}"
        return f"{output_name} VU"

    @property
    def available(self) -> bool:
        """Restituisce True se disponibile."""
        return self.coordinator.protocol.connected

    @property
    def native_value(self) -> int | None:
        """Restituisce il valore VU corrente."""
        output = self.coordinator.protocol.state.outputs.get(self._output_idx)
        if output:
            return output.vu_meter
        return None
