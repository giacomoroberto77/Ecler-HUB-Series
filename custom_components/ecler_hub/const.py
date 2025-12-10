"""Costanti per l'integrazione Ecler HUB Series."""
from typing import Final

# Identificatori del dominio
DOMAIN: Final = "ecler_hub"
MANUFACTURER: Final = "Ecler"

# Configurazione di rete predefinita
DEFAULT_PORT: Final = 5800
DEFAULT_TIMEOUT: Final = 10
RECONNECT_INTERVAL: Final = 30
SUBSCRIPTION_RATE: Final = 100  # ms

# Modelli supportati della serie HUB
SUPPORTED_MODELS: Final = [
    "HUB1408",
    "HUB1616", 
    "HUB0808",
]

# Configurazione HUB 1408
HUB1408_INPUTS: Final = 14
HUB1408_OUTPUTS: Final = 8

# Intervalli di valori TP-NET
LEVEL_MIN: Final = 0
LEVEL_MAX: Final = 100
EQ_GAIN_MIN: Final = 0
EQ_GAIN_MAX: Final = 100
EQ_GAIN_CENTER: Final = 50  # 0 dB (neutro)

# Chiavi di configurazione
CONF_HOST: Final = "host"
CONF_PORT: Final = "port"
CONF_NAME: Final = "name"
CONF_MODEL: Final = "model"
CONF_NUM_INPUTS: Final = "num_inputs"
CONF_NUM_OUTPUTS: Final = "num_outputs"
CONF_INPUT_NAMES: Final = "input_names"
CONF_OUTPUT_NAMES: Final = "output_names"

# Attributi delle entità
ATTR_INPUT_LEVEL: Final = "input_level"
ATTR_OUTPUT_LEVEL: Final = "output_level"
ATTR_BASS_GAIN: Final = "bass_gain"
ATTR_MID_GAIN: Final = "mid_gain"
ATTR_TREBLE_GAIN: Final = "treble_gain"
ATTR_SOURCE_SELECTION: Final = "source_selection"
ATTR_VU_METER: Final = "vu_meter"
ATTR_GENERAL_VOLUME: Final = "general_volume"

# Comandi TP-NET - Sistema
CMD_SYSTEM_CONNECT: Final = "SYSTEM CONNECT"
CMD_SYSTEM_CONNECT_PINGPONG: Final = "SYSTEM CONNECT PINGPONG"
CMD_SYSTEM_DISCONNECT: Final = "SYSTEM DISCONNECT"
CMD_SYSTEM_PING: Final = "SYSTEM PING"
CMD_SYSTEM_PONG: Final = "SYSTEM PONG"
CMD_SYSTEM_SUBSCRIPTION_RATE: Final = "SYSTEM SUBSCRIPTIONRATE"
CMD_SYSTEM_PING_INTERVAL: Final = "SYSTEM PINGINTERVAL"

# Comandi TP-NET - GET
CMD_GET_ALL: Final = "GET ALL"
CMD_GET_INFONAME: Final = "GET INFONAME"
CMD_GET_INFOMODEL: Final = "GET INFOMODEL"
CMD_GET_INFOVERSION: Final = "GET INFOVERSION"
CMD_GET_INFOMAC: Final = "GET INFOMAC"
CMD_GET_IPCONFIG: Final = "GET IPCONFIG"
CMD_GET_INFOIPLIST: Final = "GET INFOIPLIST"

# Comandi TP-NET - Input
CMD_GET_INAME: Final = "GET INAME"
CMD_GET_ILEVEL: Final = "GET ILEVEL"
CMD_GET_IMUTE: Final = "GET IMUTE"
CMD_GET_IBASSGAIN: Final = "GET IBASSGAIN"
CMD_GET_IMIDGAIN: Final = "GET IMIDGAIN"
CMD_GET_ITREBLEGAIN: Final = "GET ITREBLEGAIN"
CMD_GET_IVU: Final = "GET IVU"

CMD_SET_ILEVEL: Final = "SET ILEVEL"
CMD_SET_IMUTE: Final = "SET IMUTE"
CMD_SET_IBASSGAIN: Final = "SET IBASSGAIN"
CMD_SET_IMIDGAIN: Final = "SET IMIDGAIN"
CMD_SET_ITREBLEGAIN: Final = "SET ITREBLEGAIN"

CMD_INC_ILEVEL: Final = "INC ILEVEL"
CMD_DEC_ILEVEL: Final = "DEC ILEVEL"

# Comandi TP-NET - Output
CMD_GET_ONAME: Final = "GET ONAME"
CMD_GET_OLEVEL: Final = "GET OLEVEL"
CMD_GET_OMUTE: Final = "GET OMUTE"
CMD_GET_OBASSGAIN: Final = "GET OBASSGAIN"
CMD_GET_OMIDGAIN: Final = "GET OMIDGAIN"
CMD_GET_OTREBLEGAIN: Final = "GET OTREBLEGAIN"
CMD_GET_OVU: Final = "GET OVU"
CMD_GET_OSOURCESEL: Final = "GET OSOURCESEL"
CMD_GET_OGENVOL: Final = "GET OGENVOL"
CMD_GET_OMUTEGENVOL: Final = "GET OMUTEGENVOL"

CMD_SET_OLEVEL: Final = "SET OLEVEL"
CMD_SET_OMUTE: Final = "SET OMUTE"
CMD_SET_OBASSGAIN: Final = "SET OBASSGAIN"
CMD_SET_OMIDGAIN: Final = "SET OMIDGAIN"
CMD_SET_OTREBLEGAIN: Final = "SET OTREBLEGAIN"
CMD_SET_OSOURCESEL: Final = "SET OSOURCESEL"
CMD_SET_OGENVOL: Final = "SET OGENVOL"
CMD_SET_OMUTEGENVOL: Final = "SET OMUTEGENVOL"

CMD_INC_OLEVEL: Final = "INC OLEVEL"
CMD_DEC_OLEVEL: Final = "DEC OLEVEL"

# Comandi TP-NET - Sottoscrizioni
CMD_SUBSCRIBE_ALL: Final = "SUBSCRIBE ALL"
CMD_SUBSCRIBE_IVU: Final = "SUBSCRIBE IVU"
CMD_SUBSCRIBE_OVU: Final = "SUBSCRIBE OVU"
CMD_UNSUBSCRIBE_ALL: Final = "UNSUBSCRIBE ALL"
CMD_UNSUBSCRIBE_IVU: Final = "UNSUBSCRIBE IVU"
CMD_UNSUBSCRIBE_OVU: Final = "UNSUBSCRIBE OVU"

# Tipi di risposta TP-NET
RESPONSE_DATA: Final = "DATA"
RESPONSE_ERROR: Final = "ERROR"

# Codici errore TP-NET
ERROR_CODES: Final = {
    "1": "Comando non riconosciuto",
    "2": "Parametro non valido",
    "3": "Parametro fuori range",
    "4": "Comando non disponibile",
    "5": "Errore interno dispositivo",
}

# Servizi custom
SERVICE_SET_INPUT_LEVEL: Final = "set_input_level"
SERVICE_SET_INPUT_EQ: Final = "set_input_eq"
SERVICE_SET_OUTPUT_EQ: Final = "set_output_eq"
SERVICE_SET_SOURCE_SELECTION: Final = "set_source_selection"
SERVICE_SET_GENERAL_VOLUME: Final = "set_general_volume"
SERVICE_RECALL_PRESET: Final = "recall_preset"

# Piattaforme supportate
PLATFORMS: Final = ["media_player", "number", "switch", "sensor"]

# Intervallo di aggiornamento
SCAN_INTERVAL: Final = 30  # secondi

# Terminatore messaggi TP-NET
MSG_TERMINATOR: Final = "\n"  # LF (0x0A)
