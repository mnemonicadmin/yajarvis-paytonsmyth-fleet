#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Static, contract, logic & packaging validator for the YaJarvis Payton Smyth Fleet Lua plugin (v0.2.0).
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
    r"\bcollectgarbage\s*\(", r"\bstring\.lower\s*\(", r":lower\s*\(",
]


def strip_lua_comments_and_strings(code: str) -> str:
    out = []
    i = 0
    n = len(code)
    while i < n:
        ch = code[i]
        if ch == "-" and i + 1 < n and code[i + 1] == "-":
            if code[i:i + 4] == "--[[":
                end = code.find("]]", i + 4)
                i = n if end == -1 else end + 2
                continue
            end = code.find("\n", i + 2)
            i = n if end == -1 else end + 1
            out.append("\n")
            continue
        if ch == "[" and i + 1 < n and code[i + 1] == "[":
            end = code.find("]]", i + 2)
            i = n if end == -1 else end + 2
            out.append('""')
            continue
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

    tokens = re.findall(r"\b[a-zA-Z_][a-zA-Z0-9_]*\b", stripped)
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
    s_keys = set()
    for s in m.get("settings", []):
        s_keys.add(s["key"])
        if s.get("type") == "select":
            opts = s.get("options") or []
            assert len(opts) >= 2 and s["default"] in {o["value"] for o in opts}, f"Bad select setting: {s['key']}"
        if s.get("type") in ("table", "repeater", "sequence"):
            for sub in s.get("fields", []):
                assert sub.get("type") != "password", "password not allowed inside collections"
    for req_s in ("broker_url", "mcp_token", "default_tag", "default_exclude_tags", "output_mode", "greeting_mode", "require_dry_run", "announce_done", "poll_interval_s", "fast_commands"):
        assert req_s in s_keys, f"Missing setting {req_s!r}"
    acts = m.get("actions", [])
    assert 1 <= len(acts) <= 16
    assert {a["id"] for a in acts} == {"test-connection", "list-nodes", "list-tags", "last-batch"}

    with open(LUA_PATH, "r", encoding="utf-8") as f:
        lua = f.read()
    assert len(lua.encode("utf-8")) <= 512 * 1024, "main.lua exceeds 512 KB"
    assert f'PLUGIN_VERSION = "{m["version"]}"' in lua, "PLUGIN_VERSION mismatch vs plugin.json version"

    stripped = strip_lua_comments_and_strings(lua)
    check_lua_balance(stripped)

    for pat in FORBIDDEN_LUA:
        assert not re.search(pat, stripped), f"Forbidden Lua construct matched: {pat}"

    # Safety & audit regression checks
    assert "pcall(jarvis.fetch" in lua, "jarvis.fetch must be wrapped in pcall"
    assert "pcall(jarvis.json.decode" in lua, "jarvis.json.decode must be wrapped in pcall"
    assert "local ok_run, run_err = pcall(function()" in lua, "poll_pending_once must guard poll_in_flight with pcall"
    assert "encode_path_seg(" in lua, "batch_id and node_id must be URL-encoded in paths"
    assert "clean_for_voice(" in lua, "Command outputs must be sanitized for TTS"
    assert "has_selector" in lua and "tags_any" in lua and "exclude_tags" in lua and "max_targets" in lua
    assert "blocked" in lua and "sealed" in lua, "format_counts must handle blocked and sealed states"
    for gpat in re.findall(r':gsub\("([^"]+)"', lua):
        for cls in re.findall(r"\[([^\]]+)\]", gpat):
            assert all(ord(ch) < 128 for ch in cls), f"Multi-byte UTF-8 char inside Lua pattern class corrupts Cyrillic bytes: {cls!r}"

    # Unique greetings check
    gm = re.search(r"local GREETINGS = \{(.*?)\n\}", lua, re.S)
    assert gm, "GREETINGS table missing"
    greetings = re.findall(r'"([^"]+)"', gm.group(1))
    assert len(greetings) >= 12, f"Expected >= 12 unique greetings, got {len(greetings)}"
    assert len(set(greetings)) == len(greetings), "Duplicate greeting found!"

    # Tool names check
    tool_names = re.findall(r'name\s*=\s*"(fleet_[a-z0-9_]+)"', lua)
    assert tool_names == [
        "fleet_list_tags",
        "fleet_list_nodes",
        "fleet_submit_batch",
        "fleet_get_batch",
        "fleet_get_node_output",
        "fleet_cancel_batch",
    ], f"Unexpected tools: {tool_names}"
    for tn in tool_names:
        assert tn not in CORE_TOOLS, f"Tool collides with CORE_TOOLS: {tn}"

    # Verify broker routes & query params referenced in main.lua exist in fleet_broker.py
    with open(BROKER_PATH, "r", encoding="utf-8") as f:
        broker_src = f.read()
    for route in ("/v1/admin/me", "/v1/admin/nodes", "/v1/admin/tags", "/v1/admin/batches"):
        assert route in lua and route in broker_src, f"Route missing: {route}"
    assert "/cancel" in lua and "/cancel$" in broker_src
    assert "/nodes/" in lua and "/nodes/([A-Za-z0-9._-]+)$" in broker_src
    assert "active_and_failed" in broker_src and "active_progress" in broker_src

    print(f"[PASS] Manifest valid: id={m['id']} v{m['version']} kind={m['kind']} tools={tool_names}")
    print(f"[PASS] Lua sandbox, block balance & audit guards OK ({os.path.getsize(LUA_PATH)} B)")
    print(f"[PASS] Unique greetings verified: {len(greetings)} distinct lines")
    print("[PASS] Fleet broker API route & tag/output parity verified")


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
