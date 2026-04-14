# Home Assistant MCP Server

An MCP (Model Context Protocol) server that lets Claude control your Home Assistant instance.

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure credentials

```bash
cp .env.example .env
```

Edit `.env` and set:
- `HA_URL` – URL of your Home Assistant instance (e.g. `http://homeassistant.local:8123`)
- `HA_TOKEN` – Long-lived access token from **HA → Profile → Long-Lived Access Tokens**

### 3. Register with Claude Code

Add this to your Claude Code MCP config (`~/.claude/mcp_config.json` or via `claude mcp add`):

```json
{
  "mcpServers": {
    "home-assistant": {
      "command": "python",
      "args": ["/path/to/HA-MCP/server.py"],
      "env": {
        "HA_URL": "http://homeassistant.local:8123",
        "HA_TOKEN": "your_token_here"
      }
    }
  }
}
```

Or run `claude mcp add` and point it at `server.py`.

## Available Tools

| Tool | Description |
|---|---|
| `ha_check_connection` | Verify HA connection |
| `ha_list_entities` | List entities (optionally filter by domain) |
| `ha_get_state` | Get state of an entity |
| `ha_turn_on` | Turn on a device (lights support brightness/colour) |
| `ha_turn_off` | Turn off a device |
| `ha_toggle` | Toggle a device |
| `ha_set_light` | Fine-grained light control (brightness %, RGB, colour temp) |
| `ha_set_climate` | Control thermostats (temperature, mode, fan) |
| `ha_media_player` | Control media players (play/pause/volume/source) |
| `ha_trigger_automation` | Manually trigger an automation |
| `ha_run_script` | Run a script |
| `ha_call_service` | Generic service call |
| `ha_get_areas` | List all areas/rooms |
| `ha_get_history` | Get entity state history |

## Example prompts

- "Turn off all the lights in the living room"
- "Set the thermostat to 22 degrees in heat mode"
- "What's the temperature sensor reading in the bedroom?"
- "Dim the kitchen light to 30%"
- "Pause the music in the lounge"
- "Trigger my good-night automation"
