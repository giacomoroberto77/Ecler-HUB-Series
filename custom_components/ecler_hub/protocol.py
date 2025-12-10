"""Modulo protocollo TP-NET per comunicazione con dispositivi Ecler HUB Series.

Questo modulo implementa il protocollo TP-NET utilizzato dai dispositivi Ecler
per il controllo remoto via TCP/IP. Il protocollo utilizza messaggi di testo
ASCII con campi separati da spazio e terminati da LF (0x0A).

Struttura messaggi:
    TYPE PARAM1 PARAM2 PARAM3 PARAM4\n

Tipi di messaggio:
    - SYSTEM: Comandi di sistema (CONNECT, DISCONNECT, PING, PONG)
    - GET: Richiesta lettura parametro
    - SET: Impostazione parametro
    - INC: Incremento valore
    - DEC: Decremento valore
    - SUBSCRIBE: Attivazione notifiche real-time
    - UNSUBSCRIBE: Disattivazione notifiche
    - DATA: Risposta dal dispositivo
    - ERROR: Errore dal dispositivo
"""
from __future__ import annotations

import asyncio
import logging
from asyncio import StreamReader, StreamWriter
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from .const import (
    CMD_SUBSCRIBE_ALL,
    CMD_SYSTEM_CONNECT_PINGPONG,
    CMD_SYSTEM_DISCONNECT,
    CMD_SYSTEM_PING,
    CMD_SYSTEM_PONG,
    CMD_SYSTEM_SUBSCRIPTION_RATE,
    DEFAULT_PORT,
    DEFAULT_TIMEOUT,
    MSG_TERMINATOR,
    RECONNECT_INTERVAL,
    RESPONSE_DATA,
    RESPONSE_ERROR,
    SUBSCRIPTION_RATE,
)

_LOGGER = logging.getLogger(__name__)


@dataclass
class DeviceInfo:
    """Informazioni identificative del dispositivo Ecler."""

    name: str = ""
    model: str = ""
    version: str = ""
    mac_address: str = ""
    ip_address: str = ""


@dataclass
class InputChannel:
    """Stato di un canale di ingresso."""

    index: int
    name: str = ""
    level: int = 0
    mute: bool = False
    bass_gain: int = 50
    mid_gain: int = 50
    treble_gain: int = 50
    vu_meter: int = 0


@dataclass
class OutputChannel:
    """Stato di un canale di uscita (zona)."""

    index: int
    name: str = ""
    level: int = 0
    mute: bool = False
    bass_gain: int = 50
    mid_gain: int = 50
    treble_gain: int = 50
    vu_meter: int = 0
    source_selection: int = 1
    general_volume: int = 100
    general_volume_mute: bool = False


@dataclass
class DeviceState:
    """Stato completo del dispositivo Ecler HUB."""

    device_info: DeviceInfo = field(default_factory=DeviceInfo)
    inputs: dict[int, InputChannel] = field(default_factory=dict)
    outputs: dict[int, OutputChannel] = field(default_factory=dict)
    preset: int = 0
    connected: bool = False


class TPNetProtocol:
    """Gestisce la comunicazione TP-NET con dispositivi Ecler HUB Series.

    Questa classe implementa:
    - Connessione TCP asincrona con supporto PINGPONG
    - Parsing dei messaggi TP-NET
    - Gestione sottoscrizioni per aggiornamenti real-time
    - Riconnessione automatica in caso di disconnessione
    - Callback per notifiche di stato
    """

    def __init__(
        self,
        host: str,
        port: int = DEFAULT_PORT,
        num_inputs: int = 14,
        num_outputs: int = 8,
    ) -> None:
        """Inizializza il protocollo TP-NET.

        Args:
            host: Indirizzo IP o hostname del dispositivo Ecler
            port: Porta TCP (default 5800)
            num_inputs: Numero di canali di ingresso
            num_outputs: Numero di canali di uscita (zone)
        """
        self._host = host
        self._port = port
        self._num_inputs = num_inputs
        self._num_outputs = num_outputs

        self._reader: StreamReader | None = None
        self._writer: StreamWriter | None = None
        self._connected = False
        self._reconnect_task: asyncio.Task | None = None
        self._receive_task: asyncio.Task | None = None
        self._ping_task: asyncio.Task | None = None

        self._state = DeviceState()
        self._initialize_channels()

        self._callbacks: list[Callable[[DeviceState], None]] = []
        self._response_queue: asyncio.Queue[str] = asyncio.Queue()
        self._lock = asyncio.Lock()

    def _initialize_channels(self) -> None:
        """Inizializza le strutture dati per i canali."""
        for i in range(1, self._num_inputs + 1):
            self._state.inputs[i] = InputChannel(index=i, name=f"Input {i}")

        for i in range(1, self._num_outputs + 1):
            self._state.outputs[i] = OutputChannel(index=i, name=f"Output {i}")

    @property
    def connected(self) -> bool:
        """Restituisce True se connesso al dispositivo."""
        return self._connected

    @property
    def state(self) -> DeviceState:
        """Restituisce lo stato corrente del dispositivo."""
        return self._state

    @property
    def host(self) -> str:
        """Restituisce l'indirizzo host del dispositivo."""
        return self._host

    @property
    def port(self) -> int:
        """Restituisce la porta TCP del dispositivo."""
        return self._port

    def register_callback(self, callback: Callable[[DeviceState], None]) -> None:
        """Registra un callback per le notifiche di stato.

        Args:
            callback: Funzione da chiamare quando lo stato cambia
        """
        self._callbacks.append(callback)

    def unregister_callback(self, callback: Callable[[DeviceState], None]) -> None:
        """Rimuove un callback registrato.

        Args:
            callback: Funzione da rimuovere
        """
        if callback in self._callbacks:
            self._callbacks.remove(callback)

    def _notify_callbacks(self) -> None:
        """Notifica tutti i callback registrati."""
        for callback in self._callbacks:
            try:
                callback(self._state)
            except Exception as ex:
                _LOGGER.error("Errore nel callback: %s", ex)

    async def connect(self) -> bool:
        """Stabilisce la connessione TCP con il dispositivo.

        Returns:
            True se la connessione è riuscita, False altrimenti
        """
        if self._connected:
            return True

        try:
            _LOGGER.info(
                "Connessione a Ecler HUB %s:%s in corso...", self._host, self._port
            )

            self._reader, self._writer = await asyncio.wait_for(
                asyncio.open_connection(self._host, self._port),
                timeout=DEFAULT_TIMEOUT,
            )

            # Invia comando di connessione con PINGPONG
            await self._send_command(CMD_SYSTEM_CONNECT_PINGPONG)

            # Attendi risposta di connessione
            response = await self._read_response(timeout=5.0)
            if not response or RESPONSE_ERROR in response:
                _LOGGER.error("Connessione rifiutata dal dispositivo: %s", response)
                await self._close_connection()
                return False

            self._connected = True
            self._state.connected = True

            # Configura rate di sottoscrizione
            await self._send_command(f"{CMD_SYSTEM_SUBSCRIPTION_RATE} {SUBSCRIPTION_RATE}")

            # Attiva sottoscrizioni per aggiornamenti real-time
            await self._send_command(CMD_SUBSCRIBE_ALL)

            # Avvia task di ricezione e ping
            self._receive_task = asyncio.create_task(self._receive_loop())
            self._ping_task = asyncio.create_task(self._ping_loop())

            # Richiedi stato iniziale
            await self._request_initial_state()

            _LOGGER.info("Connesso a Ecler HUB %s:%s", self._host, self._port)
            self._notify_callbacks()

            return True

        except asyncio.TimeoutError:
            _LOGGER.error(
                "Timeout connessione a Ecler HUB %s:%s", self._host, self._port
            )
            return False
        except OSError as ex:
            _LOGGER.error(
                "Errore connessione a Ecler HUB %s:%s - %s", self._host, self._port, ex
            )
            return False

    async def disconnect(self) -> None:
        """Chiude la connessione con il dispositivo."""
        if self._reconnect_task:
            self._reconnect_task.cancel()
            self._reconnect_task = None

        if self._connected:
            try:
                await self._send_command(CMD_SYSTEM_DISCONNECT)
            except Exception:
                pass

        await self._close_connection()
        _LOGGER.info("Disconnesso da Ecler HUB %s:%s", self._host, self._port)

    async def _close_connection(self) -> None:
        """Chiude la connessione TCP e ferma i task."""
        self._connected = False
        self._state.connected = False

        if self._ping_task:
            self._ping_task.cancel()
            self._ping_task = None

        if self._receive_task:
            self._receive_task.cancel()
            self._receive_task = None

        if self._writer:
            try:
                self._writer.close()
                await self._writer.wait_closed()
            except Exception:
                pass
            self._writer = None
            self._reader = None

    async def _send_command(self, command: str) -> None:
        """Invia un comando al dispositivo.

        Args:
            command: Comando TP-NET da inviare
        """
        if not self._writer:
            raise ConnectionError("Non connesso al dispositivo")

        async with self._lock:
            message = f"{command}{MSG_TERMINATOR}"
            _LOGGER.debug("TX: %s", command)
            self._writer.write(message.encode("ascii"))
            await self._writer.drain()

    async def _read_response(self, timeout: float = DEFAULT_TIMEOUT) -> str | None:
        """Legge una risposta dal dispositivo.

        Args:
            timeout: Timeout in secondi

        Returns:
            Risposta ricevuta o None in caso di timeout/errore
        """
        if not self._reader:
            return None

        try:
            data = await asyncio.wait_for(
                self._reader.readline(), timeout=timeout
            )
            if data:
                response = data.decode("ascii").strip()
                _LOGGER.debug("RX: %s", response)
                return response
        except asyncio.TimeoutError:
            pass
        except Exception as ex:
            _LOGGER.error("Errore lettura risposta: %s", ex)

        return None

    async def _receive_loop(self) -> None:
        """Loop di ricezione messaggi dal dispositivo."""
        while self._connected and self._reader:
            try:
                data = await self._reader.readline()
                if not data:
                    _LOGGER.warning("Connessione persa con Ecler HUB")
                    await self._handle_disconnection()
                    break

                message = data.decode("ascii").strip()
                if message:
                    _LOGGER.debug("RX: %s", message)
                    await self._process_message(message)

            except asyncio.CancelledError:
                break
            except Exception as ex:
                _LOGGER.error("Errore nel loop di ricezione: %s", ex)
                await self._handle_disconnection()
                break

    async def _ping_loop(self) -> None:
        """Loop per invio PING periodico (keep-alive)."""
        while self._connected:
            try:
                await asyncio.sleep(15)  # Ping ogni 15 secondi
                if self._connected:
                    await self._send_command(CMD_SYSTEM_PING)
            except asyncio.CancelledError:
                break
            except Exception as ex:
                _LOGGER.error("Errore nel ping loop: %s", ex)

    async def _handle_disconnection(self) -> None:
        """Gestisce la disconnessione inattesa e avvia riconnessione."""
        await self._close_connection()
        self._notify_callbacks()

        if not self._reconnect_task:
            self._reconnect_task = asyncio.create_task(self._reconnect_loop())

    async def _reconnect_loop(self) -> None:
        """Loop di riconnessione automatica."""
        while not self._connected:
            _LOGGER.info(
                "Tentativo riconnessione a Ecler HUB %s:%s tra %s secondi...",
                self._host,
                self._port,
                RECONNECT_INTERVAL,
            )
            await asyncio.sleep(RECONNECT_INTERVAL)

            try:
                if await self.connect():
                    _LOGGER.info("Riconnessione riuscita")
                    break
            except asyncio.CancelledError:
                break
            except Exception as ex:
                _LOGGER.error("Errore durante riconnessione: %s", ex)

        self._reconnect_task = None

    async def _process_message(self, message: str) -> None:
        """Elabora un messaggio ricevuto dal dispositivo.

        Args:
            message: Messaggio TP-NET ricevuto
        """
        parts = message.split()
        if not parts:
            return

        msg_type = parts[0]

        if msg_type == "SYSTEM":
            await self._handle_system_message(parts)
        elif msg_type == RESPONSE_DATA:
            self._handle_data_message(parts)
        elif msg_type == RESPONSE_ERROR:
            self._handle_error_message(parts)

    async def _handle_system_message(self, parts: list[str]) -> None:
        """Gestisce messaggi di sistema.

        Args:
            parts: Parti del messaggio
        """
        if len(parts) < 2:
            return

        if parts[1] == "PONG":
            # Risposta al nostro PING - connessione attiva
            pass
        elif parts[1] == "PING":
            # Il dispositivo richiede PONG
            await self._send_command(CMD_SYSTEM_PONG)

    def _handle_data_message(self, parts: list[str]) -> None:
        """Gestisce messaggi DATA (risposte e notifiche).

        Args:
            parts: Parti del messaggio
        """
        if len(parts) < 3:
            return

        param = parts[1]
        
        # Informazioni dispositivo
        if param == "INFONAME":
            self._state.device_info.name = " ".join(parts[2:])
        elif param == "INFOMODEL":
            self._state.device_info.model = parts[2] if len(parts) > 2 else ""
        elif param == "INFOVERSION":
            self._state.device_info.version = parts[2] if len(parts) > 2 else ""
        elif param == "INFOMAC":
            self._state.device_info.mac_address = parts[2] if len(parts) > 2 else ""

        # Parametri Input
        elif param == "INAME" and len(parts) >= 4:
            idx = int(parts[2])
            if idx in self._state.inputs:
                self._state.inputs[idx].name = " ".join(parts[3:])
        elif param == "ILEVEL" and len(parts) >= 4:
            idx = int(parts[2])
            if idx in self._state.inputs:
                self._state.inputs[idx].level = int(parts[3])
        elif param == "IMUTE" and len(parts) >= 4:
            idx = int(parts[2])
            if idx in self._state.inputs:
                self._state.inputs[idx].mute = parts[3].upper() == "YES"
        elif param == "IBASSGAIN" and len(parts) >= 4:
            idx = int(parts[2])
            if idx in self._state.inputs:
                self._state.inputs[idx].bass_gain = int(parts[3])
        elif param == "IMIDGAIN" and len(parts) >= 4:
            idx = int(parts[2])
            if idx in self._state.inputs:
                self._state.inputs[idx].mid_gain = int(parts[3])
        elif param == "ITREBLEGAIN" and len(parts) >= 4:
            idx = int(parts[2])
            if idx in self._state.inputs:
                self._state.inputs[idx].treble_gain = int(parts[3])
        elif param == "IVU" and len(parts) >= 4:
            idx = int(parts[2])
            if idx in self._state.inputs:
                self._state.inputs[idx].vu_meter = int(parts[3])

        # Parametri Output
        elif param == "ONAME" and len(parts) >= 4:
            idx = int(parts[2])
            if idx in self._state.outputs:
                self._state.outputs[idx].name = " ".join(parts[3:])
        elif param == "OLEVEL" and len(parts) >= 4:
            idx = int(parts[2])
            if idx in self._state.outputs:
                self._state.outputs[idx].level = int(parts[3])
        elif param == "OMUTE" and len(parts) >= 4:
            idx = int(parts[2])
            if idx in self._state.outputs:
                self._state.outputs[idx].mute = parts[3].upper() == "YES"
        elif param == "OBASSGAIN" and len(parts) >= 4:
            idx = int(parts[2])
            if idx in self._state.outputs:
                self._state.outputs[idx].bass_gain = int(parts[3])
        elif param == "OMIDGAIN" and len(parts) >= 4:
            idx = int(parts[2])
            if idx in self._state.outputs:
                self._state.outputs[idx].mid_gain = int(parts[3])
        elif param == "OTREBLEGAIN" and len(parts) >= 4:
            idx = int(parts[2])
            if idx in self._state.outputs:
                self._state.outputs[idx].treble_gain = int(parts[3])
        elif param == "OVU" and len(parts) >= 4:
            idx = int(parts[2])
            if idx in self._state.outputs:
                self._state.outputs[idx].vu_meter = int(parts[3])
        elif param == "OSOURCESEL" and len(parts) >= 4:
            idx = int(parts[2])
            if idx in self._state.outputs:
                self._state.outputs[idx].source_selection = int(parts[3])
        elif param == "OGENVOL" and len(parts) >= 4:
            idx = int(parts[2])
            if idx in self._state.outputs:
                self._state.outputs[idx].general_volume = int(parts[3])
        elif param == "OMUTEGENVOL" and len(parts) >= 4:
            idx = int(parts[2])
            if idx in self._state.outputs:
                self._state.outputs[idx].general_volume_mute = parts[3].upper() == "YES"

        # Preset
        elif param == "PRESET" and len(parts) >= 3:
            self._state.preset = int(parts[2])

        self._notify_callbacks()

    def _handle_error_message(self, parts: list[str]) -> None:
        """Gestisce messaggi di errore.

        Args:
            parts: Parti del messaggio
        """
        error_code = parts[1] if len(parts) > 1 else "unknown"
        error_param = parts[2] if len(parts) > 2 else ""
        _LOGGER.error("Errore TP-NET: codice=%s parametro=%s", error_code, error_param)

    async def _request_initial_state(self) -> None:
        """Richiede lo stato iniziale completo del dispositivo."""
        # Informazioni dispositivo
        await self._send_command("GET INFONAME")
        await self._send_command("GET INFOMODEL")
        await self._send_command("GET INFOVERSION")
        await self._send_command("GET INFOMAC")

        # Stato di tutti gli input
        for i in range(1, self._num_inputs + 1):
            await self._send_command(f"GET INAME {i}")
            await self._send_command(f"GET ILEVEL {i}")
            await self._send_command(f"GET IMUTE {i}")
            await self._send_command(f"GET IBASSGAIN {i}")
            await self._send_command(f"GET IMIDGAIN {i}")
            await self._send_command(f"GET ITREBLEGAIN {i}")
            await asyncio.sleep(0.02)  # Piccola pausa per non sovraccaricare

        # Stato di tutti gli output
        for i in range(1, self._num_outputs + 1):
            await self._send_command(f"GET ONAME {i}")
            await self._send_command(f"GET OLEVEL {i}")
            await self._send_command(f"GET OMUTE {i}")
            await self._send_command(f"GET OBASSGAIN {i}")
            await self._send_command(f"GET OMIDGAIN {i}")
            await self._send_command(f"GET OTREBLEGAIN {i}")
            await self._send_command(f"GET OSOURCESEL {i}")
            await self._send_command(f"GET OGENVOL {i}")
            await self._send_command(f"GET OMUTEGENVOL {i}")
            await asyncio.sleep(0.02)

    # -------------------------------------------------------------------------
    # Metodi pubblici per controllo dispositivo
    # -------------------------------------------------------------------------

    async def set_input_level(self, input_idx: int, level: int) -> None:
        """Imposta il livello di un ingresso.

        Args:
            input_idx: Indice dell'ingresso (1-based)
            level: Livello (0-100)
        """
        level = max(0, min(100, level))
        await self._send_command(f"SET ILEVEL {input_idx} {level}")

    async def set_input_mute(self, input_idx: int, mute: bool) -> None:
        """Imposta il mute di un ingresso.

        Args:
            input_idx: Indice dell'ingresso (1-based)
            mute: True per attivare mute
        """
        await self._send_command(f"SET IMUTE {input_idx} {'YES' if mute else 'NO'}")

    async def set_input_bass(self, input_idx: int, gain: int) -> None:
        """Imposta il guadagno bassi di un ingresso.

        Args:
            input_idx: Indice dell'ingresso (1-based)
            gain: Guadagno (0-100, 50=neutro)
        """
        gain = max(0, min(100, gain))
        await self._send_command(f"SET IBASSGAIN {input_idx} {gain}")

    async def set_input_mid(self, input_idx: int, gain: int) -> None:
        """Imposta il guadagno medi di un ingresso.

        Args:
            input_idx: Indice dell'ingresso (1-based)
            gain: Guadagno (0-100, 50=neutro)
        """
        gain = max(0, min(100, gain))
        await self._send_command(f"SET IMIDGAIN {input_idx} {gain}")

    async def set_input_treble(self, input_idx: int, gain: int) -> None:
        """Imposta il guadagno alti di un ingresso.

        Args:
            input_idx: Indice dell'ingresso (1-based)
            gain: Guadagno (0-100, 50=neutro)
        """
        gain = max(0, min(100, gain))
        await self._send_command(f"SET ITREBLEGAIN {input_idx} {gain}")

    async def set_output_level(self, output_idx: int, level: int) -> None:
        """Imposta il livello di un'uscita.

        Args:
            output_idx: Indice dell'uscita (1-based)
            level: Livello (0-100)
        """
        level = max(0, min(100, level))
        await self._send_command(f"SET OLEVEL {output_idx} {level}")

    async def set_output_mute(self, output_idx: int, mute: bool) -> None:
        """Imposta il mute di un'uscita.

        Args:
            output_idx: Indice dell'uscita (1-based)
            mute: True per attivare mute
        """
        await self._send_command(f"SET OMUTE {output_idx} {'YES' if mute else 'NO'}")

    async def set_output_bass(self, output_idx: int, gain: int) -> None:
        """Imposta il guadagno bassi di un'uscita.

        Args:
            output_idx: Indice dell'uscita (1-based)
            gain: Guadagno (0-100, 50=neutro)
        """
        gain = max(0, min(100, gain))
        await self._send_command(f"SET OBASSGAIN {output_idx} {gain}")

    async def set_output_mid(self, output_idx: int, gain: int) -> None:
        """Imposta il guadagno medi di un'uscita.

        Args:
            output_idx: Indice dell'uscita (1-based)
            gain: Guadagno (0-100, 50=neutro)
        """
        gain = max(0, min(100, gain))
        await self._send_command(f"SET OMIDGAIN {output_idx} {gain}")

    async def set_output_treble(self, output_idx: int, gain: int) -> None:
        """Imposta il guadagno alti di un'uscita.

        Args:
            output_idx: Indice dell'uscita (1-based)
            gain: Guadagno (0-100, 50=neutro)
        """
        gain = max(0, min(100, gain))
        await self._send_command(f"SET OTREBLEGAIN {output_idx} {gain}")

    async def set_output_source(self, output_idx: int, source_idx: int) -> None:
        """Imposta la sorgente selezionata per un'uscita.

        Args:
            output_idx: Indice dell'uscita (1-based)
            source_idx: Indice della sorgente (1-based)
        """
        await self._send_command(f"SET OSOURCESEL {output_idx} {source_idx}")

    async def set_output_general_volume(self, output_idx: int, level: int) -> None:
        """Imposta il volume generale di un'uscita.

        Args:
            output_idx: Indice dell'uscita (1-based)
            level: Livello (0-100)
        """
        level = max(0, min(100, level))
        await self._send_command(f"SET OGENVOL {output_idx} {level}")

    async def set_output_general_mute(self, output_idx: int, mute: bool) -> None:
        """Imposta il mute generale di un'uscita.

        Args:
            output_idx: Indice dell'uscita (1-based)
            mute: True per attivare mute
        """
        await self._send_command(f"SET OMUTEGENVOL {output_idx} {'YES' if mute else 'NO'}")

    async def recall_preset(self, preset: int) -> None:
        """Richiama un preset.

        Args:
            preset: Numero del preset
        """
        await self._send_command(f"SET PRESET {preset}")

    async def increment_output_level(self, output_idx: int, amount: int = 5) -> None:
        """Incrementa il livello di un'uscita.

        Args:
            output_idx: Indice dell'uscita (1-based)
            amount: Quantità di incremento (1-100)
        """
        amount = max(1, min(100, amount))
        await self._send_command(f"INC OLEVEL {output_idx} {amount}")

    async def decrement_output_level(self, output_idx: int, amount: int = 5) -> None:
        """Decrementa il livello di un'uscita.

        Args:
            output_idx: Indice dell'uscita (1-based)
            amount: Quantità di decremento (1-100)
        """
        amount = max(1, min(100, amount))
        await self._send_command(f"DEC OLEVEL {output_idx} {amount}")
