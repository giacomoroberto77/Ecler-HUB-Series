"""Config flow per l'integrazione Ecler HUB Series.

Permette la configurazione dell'integrazione tramite l'interfaccia
utente di Home Assistant, con:
- Inserimento indirizzo IP e porta
- Selezione modello dispositivo
- Test di connessione
- Configurazione opzioni avanzate
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_MODEL,
    CONF_NAME,
    CONF_NUM_INPUTS,
    CONF_NUM_OUTPUTS,
    DEFAULT_PORT,
    DOMAIN,
    HUB1408_INPUTS,
    HUB1408_OUTPUTS,
    SUPPORTED_MODELS,
)
from .protocol import TPNetProtocol

_LOGGER = logging.getLogger(__name__)

# Schema per il primo step di configurazione
STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT)
        ),
        vol.Optional(CONF_PORT, default=DEFAULT_PORT): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=1,
                max=65535,
                mode=selector.NumberSelectorMode.BOX,
            )
        ),
        vol.Optional(CONF_NAME, default=""): selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT)
        ),
        vol.Required(CONF_MODEL, default="HUB1408"): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[
                    selector.SelectOptionDict(value="HUB1408", label="HUB 1408 (14 IN / 8 OUT)"),
                    selector.SelectOptionDict(value="HUB1616", label="HUB 1616 (16 IN / 16 OUT)"),
                    selector.SelectOptionDict(value="HUB0808", label="HUB 0808 (8 IN / 8 OUT)"),
                ],
                mode=selector.SelectSelectorMode.DROPDOWN,
            )
        ),
    }
)

# Mappatura modello -> configurazione I/O
MODEL_CONFIG = {
    "HUB1408": {"inputs": 14, "outputs": 8},
    "HUB1616": {"inputs": 16, "outputs": 16},
    "HUB0808": {"inputs": 8, "outputs": 8},
}


class EclerHubConfigFlow(ConfigFlow, domain=DOMAIN):
    """Gestisce il flusso di configurazione per Ecler HUB."""

    VERSION = 1

    def __init__(self) -> None:
        """Inizializza il config flow."""
        self._host: str | None = None
        self._port: int = DEFAULT_PORT
        self._name: str | None = None
        self._model: str = "HUB1408"
        self._device_info: dict[str, Any] = {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Gestisce il primo step iniziato dall'utente."""
        errors: dict[str, str] = {}

        if user_input is not None:
            self._host = user_input[CONF_HOST]
            self._port = int(user_input.get(CONF_PORT, DEFAULT_PORT))
            self._name = user_input.get(CONF_NAME, "")
            self._model = user_input.get(CONF_MODEL, "HUB1408")

            # Verifica che l'host non sia già configurato
            await self.async_set_unique_id(self._host)
            self._abort_if_unique_id_configured()

            # Test connessione
            can_connect, device_info = await self._test_connection()

            if can_connect:
                self._device_info = device_info

                # Determina configurazione I/O dal modello
                model_cfg = MODEL_CONFIG.get(self._model, MODEL_CONFIG["HUB1408"])

                # Crea entry
                title = self._name or device_info.get("name", f"Ecler {self._model}")

                return self.async_create_entry(
                    title=title,
                    data={
                        CONF_HOST: self._host,
                        CONF_PORT: self._port,
                        CONF_NAME: title,
                        CONF_MODEL: self._model,
                        CONF_NUM_INPUTS: model_cfg["inputs"],
                        CONF_NUM_OUTPUTS: model_cfg["outputs"],
                    },
                )
            else:
                errors["base"] = "cannot_connect"

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
            description_placeholders={
                "default_port": str(DEFAULT_PORT),
            },
        )

    async def _test_connection(self) -> tuple[bool, dict[str, Any]]:
        """Testa la connessione al dispositivo.

        Returns:
            Tupla (successo, info_dispositivo)
        """
        if not self._host:
            return False, {}

        model_cfg = MODEL_CONFIG.get(self._model, MODEL_CONFIG["HUB1408"])

        protocol = TPNetProtocol(
            host=self._host,
            port=self._port,
            num_inputs=model_cfg["inputs"],
            num_outputs=model_cfg["outputs"],
        )

        try:
            if await protocol.connect():
                # Attendi un momento per ricevere le info
                await asyncio.sleep(1)

                device_info = {
                    "name": protocol.state.device_info.name,
                    "model": protocol.state.device_info.model,
                    "version": protocol.state.device_info.version,
                    "mac": protocol.state.device_info.mac_address,
                }

                await protocol.disconnect()
                return True, device_info

        except Exception as ex:
            _LOGGER.error("Errore test connessione: %s", ex)

        try:
            await protocol.disconnect()
        except Exception:
            pass

        return False, {}

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: ConfigEntry,
    ) -> EclerHubOptionsFlowHandler:
        """Restituisce il gestore del flusso opzioni."""
        return EclerHubOptionsFlowHandler(config_entry)


class EclerHubOptionsFlowHandler(OptionsFlow):
    """Gestisce le opzioni di configurazione per Ecler HUB."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Inizializza l'options flow handler."""
        self.config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Gestisce il passo iniziale delle opzioni."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        # Schema opzioni
        options_schema = vol.Schema(
            {
                vol.Optional(
                    "polling_interval",
                    default=self.config_entry.options.get("polling_interval", 30),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=10,
                        max=300,
                        unit_of_measurement="secondi",
                        mode=selector.NumberSelectorMode.SLIDER,
                    )
                ),
                vol.Optional(
                    "subscribe_vu",
                    default=self.config_entry.options.get("subscribe_vu", True),
                ): selector.BooleanSelector(),
            }
        )

        return self.async_show_form(
            step_id="init",
            data_schema=options_schema,
        )
