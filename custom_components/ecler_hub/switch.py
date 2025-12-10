"""Piattaforma Switch per Ecler HUB Series.

Fornisce entità switch per il controllo dei mute:
- Mute input
- Mute output (generale)
"""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity
from homeassistant.config_entries import ConfigEntry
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
    """Configura le entità switch dalla config entry."""
    coordinator: EclerHubCoordinator = hass.data[DOMAIN][entry.entry_id]

    entities: list[SwitchEntity] = []

    # Mute per ogni input
    for input_idx in range(1, coordinator.num_inputs + 1):
        entities.append(
            EclerInputMuteSwitch(coordinator, input_idx)
        )

    # Mute generale per ogni output
    for output_idx in range(1, coordinator.num_outputs + 1):
        entities.append(
            EclerOutputGeneralMuteSwitch(coordinator, output_idx)
        )

    async_add_entities(entities)


class EclerInputMuteSwitch(CoordinatorEntity[EclerHubCoordinator], SwitchEntity):
    """Switch per il mute di un ingresso."""

    _attr_has_entity_name = True
    _attr_device_class = SwitchDeviceClass.SWITCH
    _attr_icon = "mdi:volume-off"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self,
        coordinator: EclerHubCoordinator,
        input_idx: int,
    ) -> None:
        """Inizializza l'entità."""
        super().__init__(coordinator)
        self._input_idx = input_idx
        self._attr_unique_id = f"{coordinator.host}_input_{input_idx}_mute"

    @property
    def device_info(self) -> DeviceInfo:
        """Restituisce informazioni sul dispositivo."""
        return self.coordinator.device_info

    @property
    def name(self) -> str:
        """Restituisce il nome dell'entità."""
        input_ch = self.coordinator.protocol.state.inputs.get(self._input_idx)
        input_name = input_ch.name if input_ch and input_ch.name else f"Input {self._input_idx}"
        return f"{input_name} Mute"

    @property
    def available(self) -> bool:
        """Restituisce True se disponibile."""
        return self.coordinator.protocol.connected

    @property
    def is_on(self) -> bool | None:
        """Restituisce True se il mute è attivo."""
        input_ch = self.coordinator.protocol.state.inputs.get(self._input_idx)
        if input_ch:
            return input_ch.mute
        return None

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Attiva il mute."""
        await self.coordinator.async_set_input_mute(self._input_idx, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disattiva il mute."""
        await self.coordinator.async_set_input_mute(self._input_idx, False)


class EclerOutputGeneralMuteSwitch(CoordinatorEntity[EclerHubCoordinator], SwitchEntity):
    """Switch per il mute generale di un'uscita."""

    _attr_has_entity_name = True
    _attr_device_class = SwitchDeviceClass.SWITCH
    _attr_icon = "mdi:volume-off"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self,
        coordinator: EclerHubCoordinator,
        output_idx: int,
    ) -> None:
        """Inizializza l'entità."""
        super().__init__(coordinator)
        self._output_idx = output_idx
        self._attr_unique_id = f"{coordinator.host}_output_{output_idx}_genmute"

    @property
    def device_info(self) -> DeviceInfo:
        """Restituisce informazioni sul dispositivo."""
        return self.coordinator.device_info

    @property
    def name(self) -> str:
        """Restituisce il nome dell'entità."""
        output = self.coordinator.protocol.state.outputs.get(self._output_idx)
        output_name = output.name if output and output.name else f"Zona {self._output_idx}"
        return f"{output_name} Mute Generale"

    @property
    def available(self) -> bool:
        """Restituisce True se disponibile."""
        return self.coordinator.protocol.connected

    @property
    def is_on(self) -> bool | None:
        """Restituisce True se il mute è attivo."""
        output = self.coordinator.protocol.state.outputs.get(self._output_idx)
        if output:
            return output.general_volume_mute
        return None

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Attiva il mute generale."""
        await self.coordinator.async_set_output_general_mute(self._output_idx, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disattiva il mute generale."""
        await self.coordinator.async_set_output_general_mute(self._output_idx, False)
