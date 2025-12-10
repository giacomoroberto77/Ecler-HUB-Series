"""Piattaforma Media Player per Ecler HUB Series.

Ogni zona di uscita del dispositivo Ecler HUB viene rappresentata come
un'entità media_player in Home Assistant, permettendo:
- Controllo volume e mute
- Selezione sorgente audio
- Visualizzazione stato in tempo reale
- Integrazione con automazioni e interfacce Lovelace
"""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.media_player import (
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    ATTR_BASS_GAIN,
    ATTR_GENERAL_VOLUME,
    ATTR_MID_GAIN,
    ATTR_SOURCE_SELECTION,
    ATTR_TREBLE_GAIN,
    ATTR_VU_METER,
    DOMAIN,
)
from .coordinator import EclerHubCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Configura le entità media_player dalla config entry.

    Crea un'entità EclerHubZone per ogni uscita (zona) del dispositivo.

    Args:
        hass: Istanza Home Assistant
        entry: Entry di configurazione
        async_add_entities: Callback per aggiungere entità
    """
    coordinator: EclerHubCoordinator = hass.data[DOMAIN][entry.entry_id]

    entities = []
    for output_idx in range(1, coordinator.num_outputs + 1):
        entities.append(
            EclerHubZone(
                coordinator=coordinator,
                output_idx=output_idx,
            )
        )

    async_add_entities(entities)


class EclerHubZone(CoordinatorEntity[EclerHubCoordinator], MediaPlayerEntity):
    """Rappresenta una zona di uscita audio del dispositivo Ecler HUB.

    Ogni zona supporta:
    - Controllo volume (0-100%)
    - Mute on/off
    - Selezione sorgente tra gli ingressi disponibili
    - Attributi extra per equalizzazione e VU meter

    L'entità si aggiorna automaticamente tramite il coordinator
    che riceve notifiche real-time dal dispositivo.
    """

    _attr_has_entity_name = True
    _attr_supported_features = (
        MediaPlayerEntityFeature.VOLUME_SET
        | MediaPlayerEntityFeature.VOLUME_MUTE
        | MediaPlayerEntityFeature.VOLUME_STEP
        | MediaPlayerEntityFeature.SELECT_SOURCE
        | MediaPlayerEntityFeature.TURN_ON
        | MediaPlayerEntityFeature.TURN_OFF
    )

    def __init__(
        self,
        coordinator: EclerHubCoordinator,
        output_idx: int,
    ) -> None:
        """Inizializza l'entità zona.

        Args:
            coordinator: Coordinator del dispositivo
            output_idx: Indice dell'uscita (1-based)
        """
        super().__init__(coordinator)
        self._output_idx = output_idx
        self._attr_unique_id = f"{coordinator.host}_output_{output_idx}"

    @property
    def device_info(self) -> DeviceInfo:
        """Restituisce informazioni sul dispositivo."""
        return self.coordinator.device_info

    @property
    def name(self) -> str:
        """Restituisce il nome della zona."""
        output = self.coordinator.protocol.state.outputs.get(self._output_idx)
        if output and output.name:
            return output.name
        return f"Zona {self._output_idx}"

    @property
    def available(self) -> bool:
        """Restituisce True se la zona è disponibile."""
        return self.coordinator.protocol.connected

    @property
    def state(self) -> MediaPlayerState:
        """Restituisce lo stato corrente della zona."""
        if not self.coordinator.protocol.connected:
            return MediaPlayerState.OFF

        output = self.coordinator.protocol.state.outputs.get(self._output_idx)
        if output and output.mute:
            return MediaPlayerState.IDLE

        return MediaPlayerState.PLAYING

    @property
    def volume_level(self) -> float | None:
        """Restituisce il livello volume (0.0-1.0)."""
        output = self.coordinator.protocol.state.outputs.get(self._output_idx)
        if output:
            return output.level / 100.0
        return None

    @property
    def is_volume_muted(self) -> bool | None:
        """Restituisce True se il mute è attivo."""
        output = self.coordinator.protocol.state.outputs.get(self._output_idx)
        if output:
            return output.mute
        return None

    @property
    def source(self) -> str | None:
        """Restituisce la sorgente corrente."""
        output = self.coordinator.protocol.state.outputs.get(self._output_idx)
        if output:
            source_idx = output.source_selection
            # Cerca il nome dell'input corrispondente
            input_ch = self.coordinator.protocol.state.inputs.get(source_idx)
            if input_ch and input_ch.name:
                return input_ch.name
            return f"Input {source_idx}"
        return None

    @property
    def source_list(self) -> list[str]:
        """Restituisce la lista delle sorgenti disponibili."""
        sources = []
        for idx in range(1, self.coordinator.num_inputs + 1):
            input_ch = self.coordinator.protocol.state.inputs.get(idx)
            if input_ch and input_ch.name:
                sources.append(input_ch.name)
            else:
                sources.append(f"Input {idx}")
        return sources

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Restituisce attributi extra della zona."""
        output = self.coordinator.protocol.state.outputs.get(self._output_idx)
        if not output:
            return {}

        return {
            ATTR_SOURCE_SELECTION: output.source_selection,
            ATTR_BASS_GAIN: output.bass_gain,
            ATTR_MID_GAIN: output.mid_gain,
            ATTR_TREBLE_GAIN: output.treble_gain,
            ATTR_VU_METER: output.vu_meter,
            ATTR_GENERAL_VOLUME: output.general_volume,
            "general_volume_mute": output.general_volume_mute,
        }

    async def async_set_volume_level(self, volume: float) -> None:
        """Imposta il livello del volume.

        Args:
            volume: Livello volume (0.0-1.0)
        """
        level = int(volume * 100)
        await self.coordinator.async_set_output_level(self._output_idx, level)

    async def async_mute_volume(self, mute: bool) -> None:
        """Attiva o disattiva il mute.

        Args:
            mute: True per attivare mute
        """
        await self.coordinator.async_set_output_mute(self._output_idx, mute)

    async def async_volume_up(self) -> None:
        """Incrementa il volume."""
        await self.coordinator.async_volume_up(self._output_idx)

    async def async_volume_down(self) -> None:
        """Decrementa il volume."""
        await self.coordinator.async_volume_down(self._output_idx)

    async def async_select_source(self, source: str) -> None:
        """Seleziona la sorgente audio.

        Args:
            source: Nome della sorgente da selezionare
        """
        # Trova l'indice della sorgente dal nome
        for idx in range(1, self.coordinator.num_inputs + 1):
            input_ch = self.coordinator.protocol.state.inputs.get(idx)
            input_name = input_ch.name if input_ch and input_ch.name else f"Input {idx}"
            if input_name == source:
                await self.coordinator.async_set_output_source(self._output_idx, idx)
                return

        _LOGGER.warning("Sorgente non trovata: %s", source)

    async def async_turn_on(self) -> None:
        """Accende la zona (disattiva mute)."""
        await self.coordinator.async_set_output_mute(self._output_idx, False)

    async def async_turn_off(self) -> None:
        """Spegne la zona (attiva mute)."""
        await self.coordinator.async_set_output_mute(self._output_idx, True)

    @callback
    def _handle_coordinator_update(self) -> None:
        """Gestisce aggiornamenti dal coordinator."""
        self.async_write_ha_state()
