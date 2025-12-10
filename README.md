# Ecler HUB Series Integration for Home Assistant

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
![Version](https://img.shields.io/badge/version-1.0.0-blue)
![License](https://img.shields.io/badge/license-MIT-green)

Integrazione Home Assistant per il controllo completo dei processori audio **Ecler HUB Series** (Digital Zoner) tramite protocollo **TP-NET**.

## Dispositivi Supportati

| Modello | Ingressi | Uscite | Note |
|---------|----------|--------|------|
| **HUB 1408** | 14 | 8 | Modello principale |
| **HUB 1616** | 16 | 16 | Versione estesa |
| **HUB 0808** | 8 | 8 | Versione compatta |

## Funzionalità

### Controllo Zone (Media Player)
- ✅ Volume (0-100%)
- ✅ Mute On/Off
- ✅ Selezione sorgente audio
- ✅ Turn On/Off (via mute)

### Equalizzazione (Number)
- ✅ Bassi per ogni ingresso e uscita
- ✅ Medi per ogni ingresso e uscita
- ✅ Alti per ogni ingresso e uscita
- ✅ Volume generale per zona

### Controlli Mute (Switch)
- ✅ Mute singoli ingressi
- ✅ Mute generale per zona

### Monitoraggio (Sensor)
- ✅ VU meter in tempo reale per tutti gli ingressi
- ✅ VU meter in tempo reale per tutte le uscite
- ✅ Stato connessione dispositivo

### Servizi Custom
- `ecler_hub.recall_preset` - Richiama un preset
- `ecler_hub.set_input_level` - Imposta livello ingresso
- `ecler_hub.set_input_eq` - Imposta EQ ingresso
- `ecler_hub.set_output_eq` - Imposta EQ uscita
- `ecler_hub.set_source_selection` - Seleziona sorgente

## Requisiti

- Home Assistant 2024.1.0 o superiore
- Ecler HUB con firmware aggiornato
- Connettività di rete tra Home Assistant e il dispositivo Ecler
- Porta TCP 5800 accessibile (default TP-NET)

## Installazione

### Metodo 1: HACS (Consigliato)

1. Apri HACS in Home Assistant
2. Vai su "Integrazioni"
3. Clicca sui tre puntini in alto a destra → "Repository personalizzati"
4. Aggiungi l'URL del repository: `https://github.com/domustech/ecler_hub_ha`
5. Seleziona categoria "Integrazione"
6. Cerca "Ecler HUB" e installa
7. Riavvia Home Assistant

### Metodo 2: Manuale

1. Scarica la cartella `custom_components/ecler_hub` da questo repository
2. Copia la cartella in `<config>/custom_components/` di Home Assistant
3. Riavvia Home Assistant

## Configurazione

### Via Interfaccia UI

1. Vai su **Impostazioni** → **Dispositivi e Servizi**
2. Clicca **+ Aggiungi Integrazione**
3. Cerca "Ecler HUB"
4. Inserisci:
   - **Indirizzo IP**: IP del dispositivo Ecler
   - **Porta**: 5800 (default)
   - **Nome**: Nome personalizzato (opzionale)
   - **Modello**: Seleziona HUB1408, HUB1616 o HUB0808
5. Clicca **Invia**

## Entità Create

Per un HUB 1408 (14 IN / 8 OUT) vengono create:

| Piattaforma | Quantità | Descrizione |
|-------------|----------|-------------|
| `media_player` | 8 | Una per ogni zona di uscita |
| `number` | 14+24+8 | Livelli input + EQ input/output + Vol. generale |
| `switch` | 14+8 | Mute input + Mute generale output |
| `sensor` | 14+8+1 | VU input + VU output + Connessione |

**Totale: ~90 entità**

## Esempi di Automazione

### Abbassare il volume quando arriva una chiamata

```yaml
automation:
  - alias: "Abbassa volume su chiamata"
    trigger:
      - platform: state
        entity_id: binary_sensor.telefono_chiamata
        to: "on"
    action:
      - service: media_player.volume_set
        target:
          entity_id: media_player.ecler_hub_zona_1
        data:
          volume_level: 0.3
```

### Preset per orario

```yaml
automation:
  - alias: "Preset serale"
    trigger:
      - platform: time
        at: "20:00:00"
    action:
      - service: ecler_hub.recall_preset
        data:
          preset: 2
```

### Selezione sorgente con pulsante

```yaml
automation:
  - alias: "Seleziona Spotify su Zona 1"
    trigger:
      - platform: state
        entity_id: input_button.spotify_zona_1
    action:
      - service: ecler_hub.set_source_selection
        data:
          output: 1
          source: 3  # Input 3 = Spotify
```

## Card Lovelace Esempio

```yaml
type: entities
title: Ecler HUB - Zona Soggiorno
entities:
  - entity: media_player.ecler_hub_zona_1
  - entity: number.ecler_hub_zona_1_bassi
  - entity: number.ecler_hub_zona_1_medi
  - entity: number.ecler_hub_zona_1_alti
  - entity: sensor.ecler_hub_zona_1_vu
```

## Risoluzione Problemi

### Il dispositivo non si connette
1. Verifica che l'IP sia corretto
2. Controlla che la porta 5800 sia raggiungibile: `nc -zv <IP> 5800`
3. Verifica che il dispositivo sia acceso e connesso alla rete
4. Controlla i log di Home Assistant

### I VU meter non si aggiornano
- Verifica che l'opzione "Abilita sottoscrizione VU meter" sia attiva nelle opzioni dell'integrazione

### Comandi non funzionano
- Il protocollo TP-NET richiede una connessione stabile
- Verifica i log per errori di comunicazione
- Riavvia l'integrazione se necessario

## Log e Debug

Per abilitare il logging dettagliato, aggiungi a `configuration.yaml`:

```yaml
logger:
  default: info
  logs:
    custom_components.ecler_hub: debug
```

## Protocollo TP-NET

Questa integrazione implementa il protocollo TP-NET di Ecler che utilizza:
- Connessione TCP sulla porta 5800
- Messaggi ASCII con terminatore LF (0x0A)
- Supporto PINGPONG per keep-alive
- Sottoscrizioni per aggiornamenti real-time

Documentazione ufficiale: [Ecler TP-NET Protocol](https://www.ecler.com/)

## Sviluppo

### Struttura del Progetto

```
custom_components/ecler_hub/
├── __init__.py          # Setup integrazione
├── manifest.json        # Metadati
├── const.py             # Costanti
├── protocol.py          # Implementazione TP-NET
├── coordinator.py       # Data coordinator
├── config_flow.py       # Configurazione UI
├── media_player.py      # Entità zone
├── number.py            # Entità livelli/EQ
├── switch.py            # Entità mute
├── sensor.py            # Entità VU/stato
├── services.yaml        # Definizione servizi
├── strings.json         # Stringhe UI
└── translations/        # Traduzioni
    ├── en.json
    └── it.json
```

## Crediti

**Sviluppato da:** Domus Tech S.r.l.s.  
**Autore:** Giacomo Accardi  
**Sito web:** [www.domustech.it](https://www.domustech.it)

## Licenza

MIT License - Vedi file LICENSE per dettagli.

## Changelog

### 1.0.0 (2025-01-XX)
- Rilascio iniziale
- Supporto completo HUB 1408, 1616, 0808
- Entità media_player per zone
- Controlli EQ e livelli
- Monitoraggio VU meter
- Servizi custom
- Traduzioni IT/EN
