#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Static & contract validator + packager for the YaJarvis Payton Smyth Fleet Lua plugin.
Verifies plugin.json rules from docs/PLUGIN-AGENT.md, forbidden Lua globals, balanced
syntax delimiters, alignment with fleet_broker.py routes, and builds jarvis-plugin.zip.
"""
import json
import os
import re
import sys
import zipfile

PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))
MANIFEST_PATH = os.path.join(PLUGIN_DIR, "plugin.json")
LUA_PATH = os.path.join(PLUGIN_DIR, "main.lua")
ZIP_PATH = os.path.join(PLUGIN_DIR, "jarvis-plugin.zip")
BROKER_PATH = os.path.join(os.path.dirname(PLUGIN_DIR), "fleet_broker.py")

OFFICIAL_IDS = {
    "chatgpt", "openai", "gemini", "grok", "elevenlabs", "homeassistant",
    "yandexhome", "smartlife", "xiaomi", "vpn", "youtube", "training",
    "vosk", "yandex-music", "telegram", "weather", "currency", "dice",
}
CORE_TOOLS = {
    "smart_home", "play_music", "music_control", "alice_command",
    "recall_conversation", "edit_memory", "switch_profile",
    "review_current_wake", "home_assistant", "xiaomi_home", "smart_life",
}
CATEGORIES = {
    "assistant", "home", "media", "info", "productivity",
    "dev", "fun", "system", "other",
}
ICONS = {
    "puzzle", "shield", "cloud", "wifi", "home", "bolt", "music", "radio",
    "mic", "speaker", "voice", "moon", "heart", "search", "tune", "link",
    "list", "refresh", "play", "done",
}
PERMISSIONS = {
    "tools", "commands", "events", "say", "network", "storage",
    "timers", "ask", "transcribe", "plugins", "spectrum", "udp", "dialog",
}
PROVIDES = {
    "tools", "commands", "events", "llm", "stt", "local_stt", "tts", "music", "realtime",
}
FORBIDDEN_LUA = [
    r"\bos\.", r"\bio\.", r"\brequire\s*\(", r"\bpackage\.", r"\bdebug\.",
    r"\bcoroutine\.", r"\bdofile\s*\(", r"\bloadfile\s*\(", r"\bload\s*\(",
    r"\bcollectgarbage\s*\(", r"\bstring\.lower\s*\(",
]


def strip_lua_comments_and_strings(code: str) -> str:
    out = []
    i = 0
    n = len(code)
    while i < n:
        ch = code[i]
        # Line comment
        if ch == "-" and i + 1 < n and code[i + 1] == "-":
            if code[i:i + 4] == "--[[":
                end = code.find("]]", i + 4)
                i = n if end == -1 else end + 2
                continue
            end = code.find("\n", i + 2)
            i = n if end == -1 else end + 1
            out.append("\n")
            continue
        # Long string [[ ... ]]
        if ch == "[" and i + 1 < n and code[i + 1] == "[":
            end = code.find("]]", i + 2)
            i = n if end == -1 else end + 2
            out.append('""')
            continue
        # Quoted string
        if ch in ('"', "'"):
            q = ch
            i += 1
            while i < n:
                if code[i] == "\\":
                    i += 2
                    continue
                if code[i] == q:
                    i += 1
                    break
                i += 1
            out.append('""')
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def check_lua_balance(stripped: str) -> None:
    pairs = {"(": ")", "{": "}", "[": "]"}
    closing = set(pairs.values())
    stack = []
    for ch in stripped:
        if ch in pairs:
            stack.append(pairs[ch])
        elif ch in closing:
            assert stack and stack[-1] == ch, f"Unbalanced delimiter {ch!r}"
            stack.pop()
    assert not stack, f"Unclosed delimiters remaining: {stack}"

    # Rough block balance: function / if / for / while / repeat vs end / until
    tokens = re.findall(r"\b[a-zA-Z_][a-zA-Z0-9_]*\b", stripped)
    # Count openers (ignore 'do' after 'for'/'while' by skipping standalone 'do'!)
    open_end = sum(1 for t in tokens if t in ("function", "if", "for", "while"))
    close_end = sum(1 for t in tokens if t == "end")
    assert open_end == close_end, f"Lua block mismatch: openers(function/if/for/while)={open_end} vs end={close_end}"


def validate() -> None:
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        m = json.load(f)

    assert m["api"] == 1, f"api must be 1, got {m.get('api')}"
    assert m["kind"] == "lua", f"kind must be lua, got {m.get('kind')}"
    assert re.match(r"^[a-z0-9][a-z0-9-]{1,31}$", m["id"]), f"Bad id: {m['id']}"
    assert m["id"] not in OFFICIAL_IDS, f"Reserved id: {m['id']}"
    assert m["category"] in CATEGORIES, f"Bad category: {m['category']}"
    assert m["icon"] in ICONS, f"Bad icon: {m['icon']}"
    assert set(m["permissions"]).issubset(PERMISSIONS), f"Unknown permissions: {set(m['permissions']) - PERMISSIONS}"
    assert set(m["provides"]).issubset(PROVIDES), f"Unknown provides: {set(m['provides']) - PROVIDES}"
    assert m["main"] == "main.lua" and os.path.isfile(LUA_PATH)

    raw_manifest_bytes = os.path.getsize(MANIFEST_PATH)
    assert raw_manifest_bytes <= 256 * 1024, f"plugin.json too large: {raw_manifest_bytes}"
    for s in m.get("settings", []):
        if s.get("type") in ("table", "repeater", "sequence"):
            for sub in s.get("fields", []):
                assert sub.get("type") != "password", "password not allowed inside collections"
    assert len(m.get("actions", [])) <= 16

    with open(LUA_PATH, "r", encoding="utf-8") as f:
        lua = f.read()
    assert len(lua.encode("utf-8")) <= 512 * 1024, "main.lua exceeds 512 KB"

    stripped = strip_lua_comments_and_strings(lua)
    check_lua_balance(stripped)

    for pat in FORBIDDEN_LUA:
        assert not re.search(pat, stripped), f"Forbidden Lua construct matched: {pat}"

    # Ensure pcall around fetch and json.decode
    assert "pcall(jarvis.fetch" in lua, "jarvis.fetch must be wrapped in pcall"
    assert "pcall(jarvis.json.decode" in lua, "jarvis.json.decode must be wrapped in pcall"

    # Verify tool names don't collide with CORE_TOOLS
    tool_names = re.findall(r'name\s*=\s*"(fleet_[a-z0-9_]+)"', lua)
    assert len(tool_names) == 5, f"Expected 5 tools, found {tool_names}"
    for tn in tool_names:
        assert tn not in CORE_TOOLS, f"Tool collides with CORE_TOOLS: {tn}"

    # Verify broker routes referenced in main.lua exist (and match fleet_broker.py if present)
    for route in ("/v1/admin/me", "/v1/admin/nodes", "/v1/admin/batches"):
        assert route in lua, f"Route missing in main.lua: {route}"
    if os.path.isfile(BROKER_PATH):
        with open(BROKER_PATH, "r", encoding="utf-8") as f:
            broker_src = f.read()
        for route in ("/v1/admin/me", "/v1/admin/nodes", "/v1/admin/batches"):
            assert route in broker_src, f"Route missing in broker: {route}"
        assert "/cancel" in lua and "/cancel$" in broker_src
        assert "/nodes/" in lua and "/nodes/([A-Za-z0-9._-]+)$" in broker_src
        print("[PASS] Fleet broker API route parity verified")

    print(f"[PASS] Manifest valid: id={m['id']} v{m['version']} kind={m['kind']} tools={tool_names}")
    print(f"[PASS] Lua sandbox & block balance OK ({os.path.getsize(LUA_PATH)} B)")


def pack() -> None:
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(MANIFEST_PATH, arcname="plugin.json")
        zf.write(LUA_PATH, arcname="main.lua")
    with zipfile.ZipFile(ZIP_PATH, "r") as zf:
        names = zf.namelist()
        assert names == ["plugin.json", "main.lua"], f"Unexpected zip contents: {names}"
        assert zf.testzip() is None
    print(f"[PASS] Packed {ZIP_PATH} ({os.path.getsize(ZIP_PATH)} B): {names}")


if __name__ == "__main__":
    validate()
    if "--pack" in sys.argv:
        pack()
