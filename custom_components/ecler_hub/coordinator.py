"""Data Update Coordinator per Ecler HUB Series.

Il Coordinator gestisce centralmente:
- La connessione al dispositivo Ecler
- L'aggiornamento periodico dello stato
- La distribuzione dei dati alle entità Home Assistant
- La gestione degli errori e della riconnessione
"""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_HOST,
    CONF_NUM_INPUTS,
    CONF_NUM_OUTPUTS,
    CONF_PORT,
    DEFAULT_PORT,
    DOMAIN,
    HUB1408_INPUTS,
    HUB1408_OUTPUTS,
    SCAN_INTERVAL,
)
from .protocol import DeviceState, TPNetProtocol

_LOGGER = logging.getLogger(__name__)


class EclerHubCoordinator(DataUpdateCoordinator[DeviceState]):
    """Coordinator per la gestione centralizzata del dispositivo Ecler HUB.

    Questa classe estende DataUpdateCoordinator per:
    - Mantenere una singola connessione TCP al dispositivo
    - Fornire dati aggiornati a tutte le entità
    - Gestire automaticamente errori e riconnessioni
    - Ottimizzare le richieste evitando duplicazioni
    """

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
    ) -> None:
        """Inizializza il coordinator.

        Args:
            hass: Istanza Home Assistant
            entry: Entry di configurazione
        """
        self.entry = entry
        self._host = entry.data[CONF_HOST]
        self._port = entry.data.get(CONF_PORT, DEFAULT_PORT)
        self._num_inputs = entry.data.get(CONF_NUM_INPUTS, HUB1408_INPUTS)
        self._num_outputs = entry.data.get(CONF_NUM_OUTPUTS, HUB1408_OUTPUTS)

        self.protocol = TPNetProtocol(
            host=self._host,
            port=self._port,
            num_inputs=self._num_inputs,
            num_outputs=self._num_outputs,
        )

        # Registra callback per aggiornamenti real-time
        self.protocol.register_callback(self._on_device_update)

        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{self._host}",
            update_interval=timedelta(seconds=SCAN_INTERVAL),
        )

    @property
    def host(self) -> str:
        """Restituisce l'host del dispositivo."""
        return self._host

    @property
    def num_inputs(self) -> int:
        """Restituisce il numero di ingressi."""
        return self._num_inputs

    @property
    def num_outputs(self) -> int:
        """Restituisce il numero di uscite."""
        return self._num_outputs

    @property
    def device_info(self) -> dict[str, Any]:
        """Restituisce le informazioni del dispositivo per il Device Registry."""
        return {
            "identifiers": {(DOMAIN, self._host)},
            "name": self.protocol.state.device_info.name or f"Ecler HUB {self._host}",
            "manufacturer": "Ecler",
            "model": self.protocol.state.device_info.model or "HUB Series",
            "sw_version": self.protocol.state.device_info.version,
            "configuration_url": f"http://{self._host}",
        }

    async def async_setup(self) -> bool:
        """Configura il coordinator e stabilisce la connessione.

        Returns:
            True se la configurazione è riuscita
        """
        _LOGGER.info("Configurazione Ecler HUB Coordinator per %s", self._host)

        if not await self.protocol.connect():
            _LOGGER.error("Impossibile connettersi a Ecler HUB %s", self._host)
            return False

        return True

    async def async_shutdown(self) -> None:
        """Chiude il coordinator e la connessione."""
        _LOGGER.info("Chiusura Ecler HUB Coordinator per %s", self._host)
        self.protocol.unregister_callback(self._on_device_update)
        await self.protocol.disconnect()

    @callback
    def _on_device_update(self, state: DeviceState) -> None:
        """Callback chiamato quando lo stato del dispositivo cambia.

        Questo metodo viene invocato dal protocollo ogni volta che
        arrivano nuovi dati dal dispositivo (sottoscrizioni real-time).

        Args:
            state: Nuovo stato del dispositivo
        """
        self.async_set_updated_data(state)

    async def _async_update_data(self) -> DeviceState:
        """Aggiorna i dati dal dispositivo (polling periodico).

        Questo metodo viene chiamato periodicamente dal coordinator
        come backup per le sottoscrizioni real-time.

        Returns:
            Stato aggiornato del dispositivo

        Raises:
            UpdateFailed: Se non è possibile ottenere i dati
        """
        if not self.protocol.connected:
            _LOGGER.warning("Dispositivo non connesso, tentativo di riconnessione...")
            if not await self.protocol.connect():
                raise UpdateFailed(f"Impossibile connettersi a {self._host}")

        return self.protocol.state

    # -------------------------------------------------------------------------
    # Metodi proxy per controllo dispositivo (usati dalle entità)
    # -------------------------------------------------------------------------

    async def async_set_input_level(self, input_idx: int, level: int) -> None:
        """Imposta il livello di un ingresso."""
        await self.protocol.set_input_level(input_idx, level)

    async def async_set_input_mute(self, input_idx: int, mute: bool) -> None:
        """Imposta il mute di un ingresso."""
        await self.protocol.set_input_mute(input_idx, mute)

    async def async_set_input_eq(
        self, input_idx: int, bass: int | None, mid: int | None, treble: int | None
    ) -> None:
        """Imposta l'equalizzazione di un ingresso."""
        if bass is not None:
            await self.protocol.set_input_bass(input_idx, bass)
        if mid is not None:
            await self.protocol.set_input_mid(input_idx, mid)
        if treble is not None:
            await self.protocol.set_input_treble(input_idx, treble)

    async def async_set_output_level(self, output_idx: int, level: int) -> None:
        """Imposta il livello di un'uscita."""
        await self.protocol.set_output_level(output_idx, level)

    async def async_set_output_mute(self, output_idx: int, mute: bool) -> None:
        """Imposta il mute di un'uscita."""
        await self.protocol.set_output_mute(output_idx, mute)

    async def async_set_output_eq(
        self, output_idx: int, bass: int | None, mid: int | None, treble: int | None
    ) -> None:
        """Imposta l'equalizzazione di un'uscita."""
        if bass is not None:
            await self.protocol.set_output_bass(output_idx, bass)
        if mid is not None:
            await self.protocol.set_output_mid(output_idx, mid)
        if treble is not None:
            await self.protocol.set_output_treble(output_idx, treble)

    async def async_set_output_source(self, output_idx: int, source_idx: int) -> None:
        """Imposta la sorgente per un'uscita."""
        await self.protocol.set_output_source(output_idx, source_idx)

    async def async_set_output_general_volume(self, output_idx: int, level: int) -> None:
        """Imposta il volume generale di un'uscita."""
        await self.protocol.set_output_general_volume(output_idx, level)

    async def async_set_output_general_mute(self, output_idx: int, mute: bool) -> None:
        """Imposta il mute generale di un'uscita."""
        await self.protocol.set_output_general_mute(output_idx, mute)

    async def async_recall_preset(self, preset: int) -> None:
        """Richiama un preset."""
        await self.protocol.recall_preset(preset)

    async def async_volume_up(self, output_idx: int) -> None:
        """Incrementa il volume di un'uscita."""
        await self.protocol.increment_output_level(output_idx, 5)

    async def async_volume_down(self, output_idx: int) -> None:
        """Decrementa il volume di un'uscita."""
        await self.protocol.decrement_output_level(output_idx, 5)
