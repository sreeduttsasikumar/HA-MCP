"""Home Assistant MCP Server.

Exposes Home Assistant controls as MCP tools so Claude can interact
with your smart home directly.

Usage:
    python server.py

Environment variables (or .env file):
    HA_URL   – Base URL of your HA instance, e.g. http://homeassistant.local:8123
    HA_TOKEN – Long-lived access token from your HA profile page
"""

import asyncio
import json
import os
from typing import Any

from dotenv import load_dotenv
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

from ha_client import HomeAssistantClient

load_dotenv()

HA_URL = os.environ.get("HA_URL", "")
HA_TOKEN = os.environ.get("HA_TOKEN", "")

app = Server("home-assistant")


def _ha() -> HomeAssistantClient:
    if not HA_URL or not HA_TOKEN:
        raise RuntimeError(
            "HA_URL and HA_TOKEN must be set (see .env.example)"
        )
    return HomeAssistantClient(HA_URL, HA_TOKEN)


def _text(data: Any) -> list[TextContent]:
    if isinstance(data, str):
        return [TextContent(type="text", text=data)]
    return [TextContent(type="text", text=json.dumps(data, indent=2))]


# ------------------------------------------------------------------ #
# Tool registry
# ------------------------------------------------------------------ #

TOOLS: list[Tool] = [
    Tool(
        name="ha_check_connection",
        description="Verify the connection to Home Assistant is working.",
        inputSchema={"type": "object", "properties": {}, "required": []},
    ),
    Tool(
        name="ha_list_entities",
        description=(
            "List Home Assistant entities. "
            "Optionally filter by domain (e.g. 'light', 'switch', 'climate', "
            "'sensor', 'binary_sensor', 'media_player', 'automation', 'script')."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Filter by domain, e.g. 'light'. Leave empty for all.",
                }
            },
            "required": [],
        },
    ),
    Tool(
        name="ha_get_state",
        description="Get the current state and attributes of a specific entity.",
        inputSchema={
            "type": "object",
            "properties": {
                "entity_id": {
                    "type": "string",
                    "description": "Entity ID, e.g. 'light.living_room'.",
                }
            },
            "required": ["entity_id"],
        },
    ),
    Tool(
        name="ha_turn_on",
        description=(
            "Turn on a Home Assistant entity (light, switch, fan, etc.). "
            "For lights you can also pass brightness (0-255) and/or color_name."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "entity_id": {"type": "string", "description": "Entity ID."},
                "brightness": {
                    "type": "integer",
                    "description": "Light brightness 0-255.",
                    "minimum": 0,
                    "maximum": 255,
                },
                "color_name": {
                    "type": "string",
                    "description": "CSS colour name, e.g. 'red', 'warm white'.",
                },
                "color_temp_kelvin": {
                    "type": "integer",
                    "description": "Colour temperature in Kelvin.",
                },
            },
            "required": ["entity_id"],
        },
    ),
    Tool(
        name="ha_turn_off",
        description="Turn off a Home Assistant entity.",
        inputSchema={
            "type": "object",
            "properties": {
                "entity_id": {"type": "string", "description": "Entity ID."}
            },
            "required": ["entity_id"],
        },
    ),
    Tool(
        name="ha_toggle",
        description="Toggle a Home Assistant entity (on→off or off→on).",
        inputSchema={
            "type": "object",
            "properties": {
                "entity_id": {"type": "string", "description": "Entity ID."}
            },
            "required": ["entity_id"],
        },
    ),
    Tool(
        name="ha_set_light",
        description="Fine-grained light control: brightness, colour, colour temperature.",
        inputSchema={
            "type": "object",
            "properties": {
                "entity_id": {"type": "string", "description": "Light entity ID."},
                "brightness_pct": {
                    "type": "number",
                    "description": "Brightness percentage 0-100.",
                    "minimum": 0,
                    "maximum": 100,
                },
                "color_name": {"type": "string", "description": "CSS colour name."},
                "rgb_color": {
                    "type": "array",
                    "description": "[R, G, B] each 0-255.",
                    "items": {"type": "integer"},
                    "minItems": 3,
                    "maxItems": 3,
                },
                "color_temp_kelvin": {
                    "type": "integer",
                    "description": "Colour temperature in Kelvin.",
                },
                "transition": {
                    "type": "number",
                    "description": "Transition time in seconds.",
                },
            },
            "required": ["entity_id"],
        },
    ),
    Tool(
        name="ha_set_climate",
        description="Control a climate/thermostat entity.",
        inputSchema={
            "type": "object",
            "properties": {
                "entity_id": {"type": "string", "description": "Climate entity ID."},
                "temperature": {
                    "type": "number",
                    "description": "Target temperature.",
                },
                "hvac_mode": {
                    "type": "string",
                    "description": "HVAC mode: 'heat', 'cool', 'heat_cool', 'auto', 'dry', 'fan_only', 'off'.",
                    "enum": ["heat", "cool", "heat_cool", "auto", "dry", "fan_only", "off"],
                },
                "fan_mode": {
                    "type": "string",
                    "description": "Fan mode, e.g. 'auto', 'low', 'medium', 'high'.",
                },
            },
            "required": ["entity_id"],
        },
    ),
    Tool(
        name="ha_media_player",
        description=(
            "Control a media player: play, pause, stop, next/previous track, "
            "set volume, or select a source."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "entity_id": {"type": "string", "description": "Media player entity ID."},
                "action": {
                    "type": "string",
                    "description": "Action to perform.",
                    "enum": [
                        "play", "pause", "stop",
                        "next_track", "previous_track",
                        "volume_up", "volume_down", "mute",
                        "set_volume", "select_source",
                    ],
                },
                "volume_level": {
                    "type": "number",
                    "description": "Volume level 0.0-1.0 (used with set_volume).",
                    "minimum": 0,
                    "maximum": 1,
                },
                "source": {
                    "type": "string",
                    "description": "Source name (used with select_source).",
                },
            },
            "required": ["entity_id", "action"],
        },
    ),
    Tool(
        name="ha_trigger_automation",
        description="Manually trigger a Home Assistant automation.",
        inputSchema={
            "type": "object",
            "properties": {
                "entity_id": {
                    "type": "string",
                    "description": "Automation entity ID, e.g. 'automation.morning_routine'.",
                }
            },
            "required": ["entity_id"],
        },
    ),
    Tool(
        name="ha_run_script",
        description="Run a Home Assistant script.",
        inputSchema={
            "type": "object",
            "properties": {
                "entity_id": {
                    "type": "string",
                    "description": "Script entity ID, e.g. 'script.good_night'.",
                }
            },
            "required": ["entity_id"],
        },
    ),
    Tool(
        name="ha_call_service",
        description=(
            "Generic service call – use when no specific tool covers your need. "
            "E.g. domain='notify', service='mobile_app_my_phone', "
            "data={'message': 'Hello!'}."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "domain": {"type": "string", "description": "Service domain."},
                "service": {"type": "string", "description": "Service name."},
                "data": {
                    "type": "object",
                    "description": "Service data payload.",
                },
            },
            "required": ["domain", "service"],
        },
    ),
    Tool(
        name="ha_get_areas",
        description="List all areas (rooms) configured in Home Assistant.",
        inputSchema={"type": "object", "properties": {}, "required": []},
    ),
    Tool(
        name="ha_get_history",
        description="Retrieve the state history of an entity for the last N hours.",
        inputSchema={
            "type": "object",
            "properties": {
                "entity_id": {"type": "string", "description": "Entity ID."},
                "hours": {
                    "type": "integer",
                    "description": "How many hours of history to fetch (default 24).",
                    "minimum": 1,
                    "maximum": 168,
                },
            },
            "required": ["entity_id"],
        },
    ),
]

# ------------------------------------------------------------------ #
# Handlers
# ------------------------------------------------------------------ #


@app.list_tools()
async def list_tools() -> list[Tool]:
    return TOOLS


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    ha = _ha()

    # ── Connection check ─────────────────────────────────────────────
    if name == "ha_check_connection":
        result = await ha.check_api()
        return _text(result)

    # ── List entities ────────────────────────────────────────────────
    if name == "ha_list_entities":
        domain = arguments.get("domain", "")
        states = await ha.get_states()
        if domain:
            states = [s for s in states if s["entity_id"].startswith(f"{domain}.")]
        simplified = [
            {
                "entity_id": s["entity_id"],
                "state": s["state"],
                "friendly_name": s.get("attributes", {}).get("friendly_name", ""),
            }
            for s in states
        ]
        return _text(simplified)

    # ── Get state ────────────────────────────────────────────────────
    if name == "ha_get_state":
        entity_id = arguments["entity_id"]
        result = await ha.get_state(entity_id)
        return _text(result)

    # ── Turn on ──────────────────────────────────────────────────────
    if name == "ha_turn_on":
        entity_id = arguments["entity_id"]
        data: dict = {"entity_id": entity_id}
        if "brightness" in arguments:
            data["brightness"] = arguments["brightness"]
        if "color_name" in arguments:
            data["color_name"] = arguments["color_name"]
        if "color_temp_kelvin" in arguments:
            data["color_temp_kelvin"] = arguments["color_temp_kelvin"]
        domain = entity_id.split(".")[0]
        result = await ha.call_service(domain, "turn_on", data)
        return _text(f"Turned on {entity_id}.")

    # ── Turn off ─────────────────────────────────────────────────────
    if name == "ha_turn_off":
        entity_id = arguments["entity_id"]
        domain = entity_id.split(".")[0]
        await ha.call_service(domain, "turn_off", {"entity_id": entity_id})
        return _text(f"Turned off {entity_id}.")

    # ── Toggle ───────────────────────────────────────────────────────
    if name == "ha_toggle":
        entity_id = arguments["entity_id"]
        domain = entity_id.split(".")[0]
        await ha.call_service(domain, "toggle", {"entity_id": entity_id})
        return _text(f"Toggled {entity_id}.")

    # ── Set light ────────────────────────────────────────────────────
    if name == "ha_set_light":
        entity_id = arguments["entity_id"]
        data: dict = {"entity_id": entity_id}
        if "brightness_pct" in arguments:
            data["brightness_pct"] = arguments["brightness_pct"]
        if "color_name" in arguments:
            data["color_name"] = arguments["color_name"]
        if "rgb_color" in arguments:
            data["rgb_color"] = arguments["rgb_color"]
        if "color_temp_kelvin" in arguments:
            data["color_temp_kelvin"] = arguments["color_temp_kelvin"]
        if "transition" in arguments:
            data["transition"] = arguments["transition"]
        await ha.call_service("light", "turn_on", data)
        return _text(f"Light {entity_id} updated.")

    # ── Set climate ──────────────────────────────────────────────────
    if name == "ha_set_climate":
        entity_id = arguments["entity_id"]
        results = []
        if "hvac_mode" in arguments:
            await ha.call_service(
                "climate", "set_hvac_mode",
                {"entity_id": entity_id, "hvac_mode": arguments["hvac_mode"]},
            )
            results.append(f"HVAC mode set to {arguments['hvac_mode']}")
        if "temperature" in arguments:
            await ha.call_service(
                "climate", "set_temperature",
                {"entity_id": entity_id, "temperature": arguments["temperature"]},
            )
            results.append(f"Temperature set to {arguments['temperature']}")
        if "fan_mode" in arguments:
            await ha.call_service(
                "climate", "set_fan_mode",
                {"entity_id": entity_id, "fan_mode": arguments["fan_mode"]},
            )
            results.append(f"Fan mode set to {arguments['fan_mode']}")
        return _text("; ".join(results) if results else "No changes made.")

    # ── Media player ─────────────────────────────────────────────────
    if name == "ha_media_player":
        entity_id = arguments["entity_id"]
        action = arguments["action"]
        data: dict = {"entity_id": entity_id}

        action_map = {
            "play": "media_play",
            "pause": "media_pause",
            "stop": "media_stop",
            "next_track": "media_next_track",
            "previous_track": "media_previous_track",
            "volume_up": "volume_up",
            "volume_down": "volume_down",
            "mute": "volume_mute",
        }

        if action == "set_volume":
            data["volume_level"] = arguments["volume_level"]
            await ha.call_service("media_player", "volume_set", data)
        elif action == "select_source":
            data["source"] = arguments["source"]
            await ha.call_service("media_player", "select_source", data)
        elif action == "mute":
            data["is_volume_muted"] = True
            await ha.call_service("media_player", "volume_mute", data)
        else:
            svc = action_map.get(action, action)
            await ha.call_service("media_player", svc, data)

        return _text(f"Media player {entity_id}: {action} executed.")

    # ── Trigger automation ───────────────────────────────────────────
    if name == "ha_trigger_automation":
        entity_id = arguments["entity_id"]
        await ha.call_service(
            "automation", "trigger", {"entity_id": entity_id}
        )
        return _text(f"Automation {entity_id} triggered.")

    # ── Run script ───────────────────────────────────────────────────
    if name == "ha_run_script":
        entity_id = arguments["entity_id"]
        script_id = entity_id.replace("script.", "")
        await ha.call_service("script", "turn_on", {"entity_id": entity_id})
        return _text(f"Script {entity_id} started.")

    # ── Generic service call ─────────────────────────────────────────
    if name == "ha_call_service":
        domain = arguments["domain"]
        service = arguments["service"]
        data = arguments.get("data", {})
        result = await ha.call_service(domain, service, data)
        return _text(result)

    # ── Areas ────────────────────────────────────────────────────────
    if name == "ha_get_areas":
        areas = await ha.get_areas()
        return _text(areas)

    # ── History ──────────────────────────────────────────────────────
    if name == "ha_get_history":
        entity_id = arguments["entity_id"]
        hours = arguments.get("hours", 24)
        history = await ha.get_history(entity_id, hours)
        return _text(history)

    return _text(f"Unknown tool: {name}")


# ------------------------------------------------------------------ #
# Entry point
# ------------------------------------------------------------------ #

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
