"""Integrazione Ecler HUB Series per Home Assistant.

Questa integrazione permette il controllo completo dei processori audio
Ecler della serie HUB (Digital Zoner) tramite il protocollo TP-NET.

Dispositivi supportati:
- Ecler HUB 1408 (14 ingressi, 8 uscite)
- Ecler HUB 1616 (16 ingressi, 16 uscite)
- Ecler HUB 0808 (8 ingressi, 8 uscite)

Funzionalità:
- Controllo volume e mute per ogni zona
- Selezione sorgente audio
- Equalizzazione a 3 bande (Bassi, Medi, Alti)
- Monitoraggio VU meter in tempo reale
- Richiamo preset
- Feedback real-time tramite sottoscrizioni TP-NET

Sviluppato da: Domus Tech S.r.l.s.
Autore: Giacomo Accardi
Versione: 1.0.0
"""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr
import voluptuous as vol

from .const import (
    DOMAIN,
    SERVICE_RECALL_PRESET,
    SERVICE_SET_INPUT_EQ,
    SERVICE_SET_INPUT_LEVEL,
    SERVICE_SET_OUTPUT_EQ,
    SERVICE_SET_SOURCE_SELECTION,
)
from .coordinator import EclerHubCoordinator

_LOGGER = logging.getLogger(__name__)

# Piattaforme da caricare
PLATFORMS: list[Platform] = [
    Platform.MEDIA_PLAYER,
    Platform.NUMBER,
    Platform.SWITCH,
    Platform.SENSOR,
]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Configura l'integrazione Ecler HUB da una config entry.

    Args:
        hass: Istanza Home Assistant
        entry: Entry di configurazione

    Returns:
        True se la configurazione è riuscita

    Raises:
        ConfigEntryNotReady: Se non è possibile connettersi al dispositivo
    """
    _LOGGER.info("Configurazione integrazione Ecler HUB: %s", entry.data)

    # Crea il coordinator
    coordinator = EclerHubCoordinator(hass, entry)

    # Tenta la connessione
    if not await coordinator.async_setup():
        raise ConfigEntryNotReady(
            f"Impossibile connettersi a Ecler HUB {entry.data.get('host')}"
        )

    # Primo refresh dei dati
    await coordinator.async_config_entry_first_refresh()

    # Salva il coordinator
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = coordinator

    # Registra il dispositivo
    device_registry = dr.async_get(hass)
    device_registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        **coordinator.device_info,
    )

    # Carica le piattaforme
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Registra i servizi
    await _async_register_services(hass)

    # Listener per aggiornamenti configurazione
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))

    _LOGGER.info("Integrazione Ecler HUB configurata con successo")
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Scarica una config entry.

    Args:
        hass: Istanza Home Assistant
        entry: Entry di configurazione

    Returns:
        True se lo scaricamento è riuscito
    """
    _LOGGER.info("Scaricamento integrazione Ecler HUB: %s", entry.entry_id)

    # Scarica le piattaforme
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unload_ok:
        # Chiudi il coordinator
        coordinator: EclerHubCoordinator = hass.data[DOMAIN].pop(entry.entry_id)
        await coordinator.async_shutdown()

    return unload_ok


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Ricarica la config entry quando le opzioni cambiano."""
    await hass.config_entries.async_reload(entry.entry_id)


async def _async_register_services(hass: HomeAssistant) -> None:
    """Registra i servizi custom dell'integrazione."""

    # Evita registrazione duplicata
    if hass.services.has_service(DOMAIN, SERVICE_RECALL_PRESET):
        return

    async def async_recall_preset(call: ServiceCall) -> None:
        """Servizio per richiamare un preset."""
        entity_id = call.data.get("entity_id")
        preset = call.data.get("preset")

        # Trova il coordinator dall'entity_id
        for entry_id, coordinator in hass.data[DOMAIN].items():
            if isinstance(coordinator, EclerHubCoordinator):
                await coordinator.async_recall_preset(preset)
                return

    async def async_set_input_level(call: ServiceCall) -> None:
        """Servizio per impostare il livello di un ingresso."""
        input_idx = call.data.get("input")
        level = call.data.get("level")

        for entry_id, coordinator in hass.data[DOMAIN].items():
            if isinstance(coordinator, EclerHubCoordinator):
                await coordinator.async_set_input_level(input_idx, level)
                return

    async def async_set_input_eq(call: ServiceCall) -> None:
        """Servizio per impostare l'EQ di un ingresso."""
        input_idx = call.data.get("input")
        bass = call.data.get("bass")
        mid = call.data.get("mid")
        treble = call.data.get("treble")

        for entry_id, coordinator in hass.data[DOMAIN].items():
            if isinstance(coordinator, EclerHubCoordinator):
                await coordinator.async_set_input_eq(input_idx, bass, mid, treble)
                return

    async def async_set_output_eq(call: ServiceCall) -> None:
        """Servizio per impostare l'EQ di un'uscita."""
        output_idx = call.data.get("output")
        bass = call.data.get("bass")
        mid = call.data.get("mid")
        treble = call.data.get("treble")

        for entry_id, coordinator in hass.data[DOMAIN].items():
            if isinstance(coordinator, EclerHubCoordinator):
                await coordinator.async_set_output_eq(output_idx, bass, mid, treble)
                return

    async def async_set_source_selection(call: ServiceCall) -> None:
        """Servizio per impostare la selezione sorgente."""
        output_idx = call.data.get("output")
        source_idx = call.data.get("source")

        for entry_id, coordinator in hass.data[DOMAIN].items():
            if isinstance(coordinator, EclerHubCoordinator):
                await coordinator.async_set_output_source(output_idx, source_idx)
                return

    # Registra i servizi
    hass.services.async_register(
        DOMAIN,
        SERVICE_RECALL_PRESET,
        async_recall_preset,
        schema=vol.Schema(
            {
                vol.Required("preset"): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=20)
                ),
            }
        ),
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_INPUT_LEVEL,
        async_set_input_level,
        schema=vol.Schema(
            {
                vol.Required("input"): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=16)
                ),
                vol.Required("level"): vol.All(
                    vol.Coerce(int), vol.Range(min=0, max=100)
                ),
            }
        ),
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_INPUT_EQ,
        async_set_input_eq,
        schema=vol.Schema(
            {
                vol.Required("input"): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=16)
                ),
                vol.Optional("bass"): vol.All(
                    vol.Coerce(int), vol.Range(min=0, max=100)
                ),
                vol.Optional("mid"): vol.All(
                    vol.Coerce(int), vol.Range(min=0, max=100)
                ),
                vol.Optional("treble"): vol.All(
                    vol.Coerce(int), vol.Range(min=0, max=100)
                ),
            }
        ),
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_OUTPUT_EQ,
        async_set_output_eq,
        schema=vol.Schema(
            {
                vol.Required("output"): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=16)
                ),
                vol.Optional("bass"): vol.All(
                    vol.Coerce(int), vol.Range(min=0, max=100)
                ),
                vol.Optional("mid"): vol.All(
                    vol.Coerce(int), vol.Range(min=0, max=100)
                ),
                vol.Optional("treble"): vol.All(
                    vol.Coerce(int), vol.Range(min=0, max=100)
                ),
            }
        ),
    )

    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_SOURCE_SELECTION,
        async_set_source_selection,
        schema=vol.Schema(
            {
                vol.Required("output"): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=16)
                ),
                vol.Required("source"): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=16)
                ),
            }
        ),
    )

    _LOGGER.debug("Servizi Ecler HUB registrati")
