"""Piattaforma Number per Ecler HUB Series.

Fornisce entità number per il controllo granulare di:
- Livelli input
- Equalizzazione input (Bass, Mid, Treble)
- Equalizzazione output (Bass, Mid, Treble)
- Volume generale output
"""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import DeviceInfo, EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, EQ_GAIN_MAX, EQ_GAIN_MIN, LEVEL_MAX, LEVEL_MIN
from .coordinator import EclerHubCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Configura le entità number dalla config entry."""
    coordinator: EclerHubCoordinator = hass.data[DOMAIN][entry.entry_id]

    entities: list[NumberEntity] = []

    # Entità per ogni input
    for input_idx in range(1, coordinator.num_inputs + 1):
        # Livello input
        entities.append(
            EclerInputLevelNumber(coordinator, input_idx)
        )
        # EQ Input
        entities.append(
            EclerInputEQNumber(coordinator, input_idx, "bass")
        )
        entities.append(
            EclerInputEQNumber(coordinator, input_idx, "mid")
        )
        entities.append(
            EclerInputEQNumber(coordinator, input_idx, "treble")
        )

    # Entità per ogni output
    for output_idx in range(1, coordinator.num_outputs + 1):
        # EQ Output
        entities.append(
            EclerOutputEQNumber(coordinator, output_idx, "bass")
        )
        entities.append(
            EclerOutputEQNumber(coordinator, output_idx, "mid")
        )
        entities.append(
            EclerOutputEQNumber(coordinator, output_idx, "treble")
        )
        # Volume generale
        entities.append(
            EclerOutputGeneralVolumeNumber(coordinator, output_idx)
        )

    async_add_entities(entities)


class EclerInputLevelNumber(CoordinatorEntity[EclerHubCoordinator], NumberEntity):
    """Controllo livello di un ingresso."""

    _attr_has_entity_name = True
    _attr_native_min_value = LEVEL_MIN
    _attr_native_max_value = LEVEL_MAX
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_device_class = NumberDeviceClass.POWER_FACTOR
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self,
        coordinator: EclerHubCoordinator,
        input_idx: int,
    ) -> None:
        """Inizializza l'entità."""
        super().__init__(coordinator)
        self._input_idx = input_idx
        self._attr_unique_id = f"{coordinator.host}_input_{input_idx}_level"

    @property
    def device_info(self) -> DeviceInfo:
        """Restituisce informazioni sul dispositivo."""
        return self.coordinator.device_info

    @property
    def name(self) -> str:
        """Restituisce il nome dell'entità."""
        input_ch = self.coordinator.protocol.state.inputs.get(self._input_idx)
        input_name = input_ch.name if input_ch and input_ch.name else f"Input {self._input_idx}"
        return f"{input_name} Livello"

    @property
    def available(self) -> bool:
        """Restituisce True se disponibile."""
        return self.coordinator.protocol.connected

    @property
    def native_value(self) -> float | None:
        """Restituisce il valore corrente."""
        input_ch = self.coordinator.protocol.state.inputs.get(self._input_idx)
        if input_ch:
            return float(input_ch.level)
        return None

    async def async_set_native_value(self, value: float) -> None:
        """Imposta il valore."""
        await self.coordinator.async_set_input_level(self._input_idx, int(value))


class EclerInputEQNumber(CoordinatorEntity[EclerHubCoordinator], NumberEntity):
    """Controllo EQ di un ingresso (Bass/Mid/Treble)."""

    _attr_has_entity_name = True
    _attr_native_min_value = EQ_GAIN_MIN
    _attr_native_max_value = EQ_GAIN_MAX
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self,
        coordinator: EclerHubCoordinator,
        input_idx: int,
        eq_band: str,
    ) -> None:
        """Inizializza l'entità."""
        super().__init__(coordinator)
        self._input_idx = input_idx
        self._eq_band = eq_band  # "bass", "mid", "treble"
        self._attr_unique_id = f"{coordinator.host}_input_{input_idx}_{eq_band}"

    @property
    def device_info(self) -> DeviceInfo:
        """Restituisce informazioni sul dispositivo."""
        return self.coordinator.device_info

    @property
    def name(self) -> str:
        """Restituisce il nome dell'entità."""
        input_ch = self.coordinator.protocol.state.inputs.get(self._input_idx)
        input_name = input_ch.name if input_ch and input_ch.name else f"Input {self._input_idx}"
        band_names = {"bass": "Bassi", "mid": "Medi", "treble": "Alti"}
        return f"{input_name} {band_names.get(self._eq_band, self._eq_band)}"

    @property
    def icon(self) -> str:
        """Restituisce l'icona."""
        icons = {
            "bass": "mdi:sine-wave",
            "mid": "mdi:waveform",
            "treble": "mdi:triangle-wave",
        }
        return icons.get(self._eq_band, "mdi:equalizer")

    @property
    def available(self) -> bool:
        """Restituisce True se disponibile."""
        return self.coordinator.protocol.connected

    @property
    def native_value(self) -> float | None:
        """Restituisce il valore corrente."""
        input_ch = self.coordinator.protocol.state.inputs.get(self._input_idx)
        if input_ch:
            if self._eq_band == "bass":
                return float(input_ch.bass_gain)
            elif self._eq_band == "mid":
                return float(input_ch.mid_gain)
            elif self._eq_band == "treble":
                return float(input_ch.treble_gain)
        return None

    async def async_set_native_value(self, value: float) -> None:
        """Imposta il valore."""
        bass = int(value) if self._eq_band == "bass" else None
        mid = int(value) if self._eq_band == "mid" else None
        treble = int(value) if self._eq_band == "treble" else None
        await self.coordinator.async_set_input_eq(self._input_idx, bass, mid, treble)


class EclerOutputEQNumber(CoordinatorEntity[EclerHubCoordinator], NumberEntity):
    """Controllo EQ di un'uscita (Bass/Mid/Treble)."""

    _attr_has_entity_name = True
    _attr_native_min_value = EQ_GAIN_MIN
    _attr_native_max_value = EQ_GAIN_MAX
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self,
        coordinator: EclerHubCoordinator,
        output_idx: int,
        eq_band: str,
    ) -> None:
        """Inizializza l'entità."""
        super().__init__(coordinator)
        self._output_idx = output_idx
        self._eq_band = eq_band
        self._attr_unique_id = f"{coordinator.host}_output_{output_idx}_{eq_band}"

    @property
    def device_info(self) -> DeviceInfo:
        """Restituisce informazioni sul dispositivo."""
        return self.coordinator.device_info

    @property
    def name(self) -> str:
        """Restituisce il nome dell'entità."""
        output = self.coordinator.protocol.state.outputs.get(self._output_idx)
        output_name = output.name if output and output.name else f"Zona {self._output_idx}"
        band_names = {"bass": "Bassi", "mid": "Medi", "treble": "Alti"}
        return f"{output_name} {band_names.get(self._eq_band, self._eq_band)}"

    @property
    def icon(self) -> str:
        """Restituisce l'icona."""
        icons = {
            "bass": "mdi:sine-wave",
            "mid": "mdi:waveform",
            "treble": "mdi:triangle-wave",
        }
        return icons.get(self._eq_band, "mdi:equalizer")

    @property
    def available(self) -> bool:
        """Restituisce True se disponibile."""
        return self.coordinator.protocol.connected

    @property
    def native_value(self) -> float | None:
        """Restituisce il valore corrente."""
        output = self.coordinator.protocol.state.outputs.get(self._output_idx)
        if output:
            if self._eq_band == "bass":
                return float(output.bass_gain)
            elif self._eq_band == "mid":
                return float(output.mid_gain)
            elif self._eq_band == "treble":
                return float(output.treble_gain)
        return None

    async def async_set_native_value(self, value: float) -> None:
        """Imposta il valore."""
        bass = int(value) if self._eq_band == "bass" else None
        mid = int(value) if self._eq_band == "mid" else None
        treble = int(value) if self._eq_band == "treble" else None
        await self.coordinator.async_set_output_eq(self._output_idx, bass, mid, treble)


class EclerOutputGeneralVolumeNumber(CoordinatorEntity[EclerHubCoordinator], NumberEntity):
    """Controllo volume generale di un'uscita."""

    _attr_has_entity_name = True
    _attr_native_min_value = LEVEL_MIN
    _attr_native_max_value = LEVEL_MAX
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_icon = "mdi:volume-high"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self,
        coordinator: EclerHubCoordinator,
        output_idx: int,
    ) -> None:
        """Inizializza l'entità."""
        super().__init__(coordinator)
        self._output_idx = output_idx
        self._attr_unique_id = f"{coordinator.host}_output_{output_idx}_genvol"

    @property
    def device_info(self) -> DeviceInfo:
        """Restituisce informazioni sul dispositivo."""
        return self.coordinator.device_info

    @property
    def name(self) -> str:
        """Restituisce il nome dell'entità."""
        output = self.coordinator.protocol.state.outputs.get(self._output_idx)
        output_name = output.name if output and output.name else f"Zona {self._output_idx}"
        return f"{output_name} Volume Generale"

    @property
    def available(self) -> bool:
        """Restituisce True se disponibile."""
        return self.coordinator.protocol.connected

    @property
    def native_value(self) -> float | None:
        """Restituisce il valore corrente."""
        output = self.coordinator.protocol.state.outputs.get(self._output_idx)
        if output:
            return float(output.general_volume)
        return None

    async def async_set_native_value(self, value: float) -> None:
        """Imposta il valore."""
        await self.coordinator.async_set_output_general_volume(self._output_idx, int(value))
