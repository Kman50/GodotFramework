"""Generate code-only Godot2D projects. Python 3.9+, standard library only."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

FILES = {'.gitignore': '.godot/\nbuilds/\n__pycache__/\n',
 '.vscode/extensions.json': '{"recommendations":["geequlim.godot-tools"]}\n',
 '.vscode/launch.json': '{\n'
                        '  "version": "0.2.0",\n'
                        '  "configurations": [\n'
                        '    {"name": "Debug stripped runtime", "type": "godot", "request": '
                        '"launch", "project": "${workspaceFolder}", "editor_path": "@@DEBUG@@", '
                        '"address": "127.0.0.1", "port": 6007, "preLaunchTask": "Import '
                        'resources"},\n'
                        '    {"name": "Attach to game", "type": "godot", "request": "attach", '
                        '"address": "127.0.0.1", "port": 6007}\n'
                        '  ]\n'
                        '}\n',
 '.vscode/settings.json': '{\n'
                          '  "godotTools.editorPath.godot4": "@@TOOLS@@",\n'
                          '  "godotTools.lsp.headless": true\n'
                          '}\n',
 '.vscode/tasks.json': '{\n'
                       '  "version": "2.0.0",\n'
                       '  "tasks": [\n'
                       '    {\n'
                       '      "label": "Import resources",\n'
                       '      "type": "process",\n'
                       '      "command": "@@TOOLS@@",\n'
                       '      "args": [\n'
                       '        "--headless",\n'
                       '        "--path",\n'
                       '        "${workspaceFolder}",\n'
                       '        "--editor",\n'
                       '        "--import"\n'
                       '      ],\n'
                       '      "problemMatcher": []\n'
                       '    },\n'
                       '    {\n'
                       '      "label": "Run stripped game",\n'
                       '      "type": "process",\n'
                       '      "command": "@@DEBUG@@",\n'
                       '      "args": [\n'
                       '        "--path",\n'
                       '        "${workspaceFolder}"\n'
                       '      ],\n'
                       '      "group": {\n'
                       '        "kind": "build",\n'
                       '        "isDefault": true\n'
                       '      },\n'
                       '      "problemMatcher": []\n'
                       '    },\n'
                       '    {\n'
                       '      "label": "Export Windows",\n'
                       '      "type": "process",\n'
                       '      "command": "powershell.exe",\n'
                       '      "args": [\n'
                       '        "-NoProfile",\n'
                       '        "-ExecutionPolicy",\n'
                       '        "Bypass",\n'
                       '        "-File",\n'
                       '        "${workspaceFolder}/tools/export.ps1",\n'
                       '        "Windows"\n'
                       '      ],\n'
                       '      "options": {\n'
                       '        "cwd": "${workspaceFolder}"\n'
                       '      },\n'
                       '      "problemMatcher": []\n'
                       '    },\n'
                       '    {\n'
                       '      "label": "Export Web",\n'
                       '      "type": "process",\n'
                       '      "command": "powershell.exe",\n'
                       '      "args": [\n'
                       '        "-NoProfile",\n'
                       '        "-ExecutionPolicy",\n'
                       '        "Bypass",\n'
                       '        "-File",\n'
                       '        "${workspaceFolder}/tools/export.ps1",\n'
                       '        "Web"\n'
                       '      ],\n'
                       '      "options": {\n'
                       '        "cwd": "${workspaceFolder}"\n'
                       '      },\n'
                       '      "problemMatcher": []\n'
                       '    }\n'
                       '  ]\n'
                       '}\n',
 'Main.gd': 'extends Node2D\n'
            '\n'
            'enum State { MENU, PLAYING, PAUSED }\n'
            'var state: State = State.MENU\n'
            'var world: BaseScene\n'
            'var network: Network\n'
            'var status: Label\n'
            '\n'
            'func _ready() -> void:\n'
            '\tname = "Main"\n'
            '\tprocess_mode = Node.PROCESS_MODE_ALWAYS\n'
            '\t_register_input(&"move_left", KEY_A)\n'
            '\t_register_input(&"move_right", KEY_D)\n'
            '\t_register_input(&"move_up", KEY_W)\n'
            '\t_register_input(&"move_down", KEY_S)\n'
            '\t_register_input(&"start_game", KEY_ENTER)\n'
            '\t_register_input(&"toggle_pause", KEY_ESCAPE)\n'
            '\tnetwork = Network.new()\n'
            '\tnetwork.name = "Network"\n'
            '\tadd_child(network)\n'
            '\tstatus = Label.new()\n'
            '\tstatus.position = Vector2(16, 16)\n'
            '\tadd_child(status)\n'
            '\tstatus.text = "Enter: start | WASD: move | Esc: pause"\n'
            '\t# Optional headless server: --headless -- --server\n'
            '\tif "--server" in OS.get_cmdline_user_args():\n'
            '\t\tvar err: Error = network.host()\n'
            '\t\tif err != OK:\n'
            '\t\t\tpush_error("Server start failed: %s" % error_string(err))\n'
            '\t\t\tget_tree().quit(1)\n'
            '\t\t\treturn\n'
            '\t\t_start_game()\n'
            '\n'
            'func _process(_delta: float) -> void:\n'
            '\tif state == State.MENU and Input.is_action_just_pressed(&"start_game"):\n'
            '\t\t_start_game()\n'
            '\telif Input.is_action_just_pressed(&"toggle_pause") and state != State.MENU:\n'
            '\t\t# Do not pause an online simulation globally.\n'
            '\t\tif multiplayer.has_multiplayer_peer() and not (multiplayer.multiplayer_peer is '
            'OfflineMultiplayerPeer):\n'
            '\t\t\treturn\n'
            '\t\tstate = State.PLAYING if state == State.PAUSED else State.PAUSED\n'
            '\t\tworld.process_mode = Node.PROCESS_MODE_DISABLED if state == State.PAUSED else '
            'Node.PROCESS_MODE_PAUSABLE\n'
            '\t\tstatus.text = "Paused" if state == State.PAUSED else "WASD: move | Esc: pause"\n'
            '\n'
            'func _physics_process(_delta: float) -> void:\n'
            '\tpass # Global fixed-step coordination; entities own their physics.\n'
            '\n'
            'func _start_game() -> void:\n'
            '\tstate = State.PLAYING\n'
            '\tswap_scene(GameplayScene.new())\n'
            '\tstatus.text = "WASD: move | Esc: pause"\n'
            '\n'
            'func swap_scene(next_scene: BaseScene) -> void:\n'
            '\tif world != null:\n'
            '\t\tworld.leave()\n'
            '\t\tremove_child(world)\n'
            '\t\tworld.queue_free()\n'
            '\tworld = next_scene\n'
            '\tworld.process_mode = Node.PROCESS_MODE_PAUSABLE\n'
            '\tadd_child(world)\n'
            '\tworld.enter()\n'
            '\n'
            'func _register_input(action: StringName, key: Key) -> void:\n'
            '\tif not InputMap.has_action(action):\n'
            '\t\tInputMap.add_action(action)\n'
            '\tvar event: InputEventKey = InputEventKey.new()\n'
            '\tevent.physical_keycode = key\n'
            '\tInputMap.action_add_event(action, event)\n',
 'README.md': '# @@NAME@@\n'
              '\n'
              'Code-only Godot 4.6 project. No scene files, editor GUI, inspector exports or node '
              'paths.\n'
              'Requires a script-startup-patched runtime and a compatible editor-capable binary '
              'for imports and language services.\n'
              '\n'
              '- `run.cmd`: import and run; Enter starts the demo, WASD moves, Escape pauses.\n'
              '- VS Code: install `geequlim.godot-tools`; Ctrl+Shift+B runs; F5 uses the '
              'configured debug launch.\n'
              '- Headless LSP is enabled in settings. The editor-capable tools executable must '
              'exist.\n'
              '- Export tasks: Windows or Web separately. Release templates must be compiled '
              'first. Web single-file bundling is experimental; browser-test it.\n'
              '- `Network.gd`: ENet (native) and WebSocket connection helpers, not a complete '
              'multiplayer game.\n'
              '- Paths: debug `@@DEBUG@@`, tools `@@TOOLS@@`, release `@@RELEASE@@`, web '
              '`@@WEB@@`.\n'
              '\n'
              'The patched startup is required because project.godot points directly to Main.gd.\n',
 'engine/BaseScene.gd': 'class_name BaseScene\n'
                        'extends Node2D\n'
                        '\n'
                        'func enter() -> void:\n'
                        '\tpass\n'
                        '\n'
                        'func leave() -> void:\n'
                        '\tpass\n',
 'engine/Entity.gd': 'class_name Entity\n'
                     'extends CharacterBody2D\n'
                     '\n'
                     'var sprite: Sprite2D\n'
                     'var collider: CollisionShape2D\n'
                     'var speed: float\n'
                     'var size: Vector2\n'
                     'var tint: Color = Color.CORNFLOWER_BLUE\n'
                     '\n'
                     'func _init(spawn_position: Vector2 = Vector2.ZERO, texture: Texture2D = '
                     'null, move_speed: float = 240.0, body_size: Vector2 = Vector2(24, 24)) -> '
                     'void:\n'
                     '\tposition = spawn_position\n'
                     '\tspeed = move_speed\n'
                     '\tsize = body_size\n'
                     '\tmotion_mode = CharacterBody2D.MOTION_MODE_FLOATING\n'
                     '\tsprite = Sprite2D.new()\n'
                     '\tsprite.texture = texture\n'
                     '\tadd_child(sprite)\n'
                     '\tcollider = CollisionShape2D.new()\n'
                     '\tvar shape: RectangleShape2D = RectangleShape2D.new()\n'
                     '\tshape.size = size\n'
                     '\tcollider.shape = shape\n'
                     '\tadd_child(collider)\n'
                     '\n'
                     'func _draw() -> void:\n'
                     '\tif sprite.texture == null:\n'
                     '\t\tdraw_rect(Rect2(-size * 0.5, size), tint)\n',
 'engine/Network.gd': 'class_name Network\n'
                      'extends Node\n'
                      '\n'
                      'func host(port: int = 8910, max_clients: int = 16, use_websocket: bool = '
                      'true) -> Error:\n'
                      '\tif OS.has_feature("web"):\n'
                      '\t\treturn ERR_UNAVAILABLE\n'
                      '\tif use_websocket:\n'
                      '\t\tvar ws: WebSocketMultiplayerPeer = WebSocketMultiplayerPeer.new()\n'
                      '\t\tvar err: Error = ws.create_server(port)\n'
                      '\t\tif err == OK:\n'
                      '\t\t\tmultiplayer.multiplayer_peer = ws\n'
                      '\t\treturn err\n'
                      '\tif not ClassDB.class_exists(&"ENetMultiplayerPeer"):\n'
                      '\t\treturn ERR_UNAVAILABLE\n'
                      '\tvar enet: MultiplayerPeer = ClassDB.instantiate(&"ENetMultiplayerPeer") '
                      'as MultiplayerPeer\n'
                      '\tvar err: Error = enet.call(&"create_server", port, max_clients)\n'
                      '\tif err == OK:\n'
                      '\t\tmultiplayer.multiplayer_peer = enet\n'
                      '\treturn err\n'
                      '\n'
                      'func join_websocket(url: String) -> Error:\n'
                      '\tvar peer: WebSocketMultiplayerPeer = WebSocketMultiplayerPeer.new()\n'
                      '\tvar err: Error = peer.create_client(url)\n'
                      '\tif err == OK:\n'
                      '\t\tmultiplayer.multiplayer_peer = peer\n'
                      '\treturn err\n'
                      '\n'
                      'func join_enet(address: String, port: int = 8910) -> Error:\n'
                      '\tif OS.has_feature("web"):\n'
                      '\t\treturn ERR_UNAVAILABLE\n'
                      '\tif not ClassDB.class_exists(&"ENetMultiplayerPeer"):\n'
                      '\t\treturn ERR_UNAVAILABLE\n'
                      '\tvar peer: MultiplayerPeer = ClassDB.instantiate(&"ENetMultiplayerPeer") '
                      'as MultiplayerPeer\n'
                      '\tvar err: Error = peer.call(&"create_client", address, port)\n'
                      '\tif err == OK:\n'
                      '\t\tmultiplayer.multiplayer_peer = peer\n'
                      '\treturn err\n'
                      '\n'
                      'func disconnect_peer() -> void:\n'
                      '\tvar peer: MultiplayerPeer = multiplayer.multiplayer_peer\n'
                      '\tif peer != null:\n'
                      '\t\tpeer.close()\n'
                      '\tmultiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()\n',
 'export_presets.cfg': '[preset.0]\n'
                       'name="Windows"\n'
                       'platform="Windows Desktop"\n'
                       'runnable=true\n'
                       'advanced_options=true\n'
                       'export_filter="all_resources"\n'
                       'include_filter=""\n'
                       'exclude_filter="builds/*,tools/*"\n'
                       'export_path="builds/windows/Game.exe"\n'
                       'script_export_mode=2\n'
                       '\n'
                       '[preset.0.options]\n'
                       'custom_template/debug="@@DEBUG@@"\n'
                       'custom_template/release="@@RELEASE@@"\n'
                       'binary_format/embed_pck=true\n'
                       'binary_format/architecture="x86_64"\n'
                       'debug/export_console_wrapper=0\n'
                       'application/modify_resources=false\n'
                       '\n'
                       '[preset.1]\n'
                       'name="Web"\n'
                       'platform="Web"\n'
                       'runnable=true\n'
                       'advanced_options=true\n'
                       'export_filter="all_resources"\n'
                       'include_filter=""\n'
                       'exclude_filter="builds/*,tools/*"\n'
                       'export_path="builds/web/index.html"\n'
                       'script_export_mode=2\n'
                       '\n'
                       '[preset.1.options]\n'
                       'custom_template/release="@@WEB@@"\n'
                       'variant/thread_support=false\n'
                       'variant/extensions_support=false\n'
                       'html/export_icon=false\n'
                       'progressive_web_app/enabled=false\n'
                       'vram_texture_compression/for_desktop=false\n'
                       'vram_texture_compression/for_mobile=false\n',
 'game/entities/Player.gd': 'class_name Player\n'
                            'extends Entity\n'
                            '\n'
                            'func _init(spawn_position: Vector2 = Vector2.ZERO, texture: Texture2D '
                            '= null, move_speed: float = 240.0) -> void:\n'
                            '\tsuper(spawn_position, texture, move_speed)\n'
                            '\ttint = Color.AQUAMARINE\n'
                            '\n'
                            'func _physics_process(_delta: float) -> void:\n'
                            '\tvar direction: Vector2 = Input.get_vector("move_left", '
                            '"move_right", "move_up", "move_down")\n'
                            '\tvelocity = direction * speed\n'
                            '\tmove_and_slide()\n',
 'game/scenes/GameplayScene.gd': 'class_name GameplayScene\n'
                                 'extends BaseScene\n'
                                 '\n'
                                 'var player: Player\n'
                                 '\n'
                                 'func _init() -> void:\n'
                                 '\tname = "Gameplay"\n'
                                 '\tplayer = Player.new(Vector2(480, 270))\n'
                                 '\tplayer.name = "Player"\n'
                                 '\tadd_child(player)\n'
                                 '\tadd_wall(Vector2(480, 90), Vector2(320, 24))\n'
                                 '\tadd_wall(Vector2(700, 270), Vector2(24, 240))\n'
                                 '\n'
                                 'func add_wall(center: Vector2, dimensions: Vector2) -> void:\n'
                                 '\tvar wall: StaticBody2D = StaticBody2D.new()\n'
                                 '\twall.position = center\n'
                                 '\tvar shape: RectangleShape2D = RectangleShape2D.new()\n'
                                 '\tshape.size = dimensions\n'
                                 '\tvar collider: CollisionShape2D = CollisionShape2D.new()\n'
                                 '\tcollider.shape = shape\n'
                                 '\twall.add_child(collider)\n'
                                 '\tvar visual: Polygon2D = Polygon2D.new()\n'
                                 '\tvar half_size: Vector2 = dimensions * 0.5\n'
                                 '\tvisual.polygon = PackedVector2Array([Vector2(-half_size.x, '
                                 '-half_size.y), Vector2(half_size.x, -half_size.y), half_size, '
                                 'Vector2(-half_size.x, half_size.y)])\n'
                                 '\tvisual.color = Color.DIM_GRAY\n'
                                 '\twall.add_child(visual)\n'
                                 '\tadd_child(wall)\n',
 'project.godot': 'config_version=5\n'
                  '\n'
                  '[application]\n'
                  'config/name="Godot2D"\n'
                  'run/main_scene="res://Main.gd"\n'
                  'config/features=PackedStringArray("4.6", "GL Compatibility")\n'
                  '\n'
                  '[display]\n'
                  'window/size/viewport_width=960\n'
                  'window/size/viewport_height=540\n'
                  'window/stretch/mode="canvas_items"\n'
                  '\n'
                  '[rendering]\n'
                  'renderer/rendering_method="gl_compatibility"\n'
                  'renderer/rendering_method.mobile="gl_compatibility"\n'
                  'textures/default_filters/use_nearest_mipmap_filter=false\n'
                  'textures/canvas_textures/default_texture_filter=0\n'
                  'environment/defaults/default_clear_color=Color(0.055, 0.065, 0.085, 1)\n',
 'run.cmd': '@echo off\n'
            'cd /d "%~dp0"\n'
            'if not exist "@@TOOLS@@" (\n'
            '  echo Missing editor-capable development binary: @@TOOLS@@\n'
            '  exit /b 1\n'
            ')\n'
            'if not exist "@@DEBUG@@" (\n'
            '  echo Missing debug runtime: @@DEBUG@@\n'
            '  exit /b 1\n'
            ')\n'
            '"@@TOOLS@@" --headless --path "%CD%" --editor --import\n'
            'if errorlevel 1 exit /b 1\n'
            '"@@DEBUG@@" --path "%CD%" %*\n',
 'tools/bundle_web.py': '"""Bundle a non-threaded, non-PWA Godot 4.6 web export. Browser smoke '
                        'test required."""\n'
                        'import base64\n'
                        'import json\n'
                        'import re\n'
                        'import sys\n'
                        'from pathlib import Path\n'
                        '\n'
                        'src, dest = map(Path, sys.argv[1:3])\n'
                        'base = src.stem\n'
                        'html = src.read_text(encoding="utf-8")\n'
                        'assets = {}\n'
                        'for suffix, mime in [(".wasm", "application/wasm"), (".pck", '
                        '"application/octet-stream"), (".audio.worklet.js", "text/javascript"), '
                        '(".audio.position.worklet.js", "text/javascript"), (".png", '
                        '"image/png")]:\n'
                        '    p = src.parent / (base + suffix)\n'
                        '    if p.is_file():\n'
                        '        assets[p.name] = [mime, '
                        'base64.b64encode(p.read_bytes()).decode("ascii")]\n'
                        '    elif suffix in (".wasm", ".pck"):\n'
                        '        raise FileNotFoundError(p)\n'
                        'for extra in (".side.wasm", ".service.worker.js"):\n'
                        '    if (src.parent / (base + extra)).exists():\n'
                        '        raise SystemExit("Use a clean export directory, with extensions '
                        'and PWA disabled.")\n'
                        'bootstrap = """\n'
                        '(() => {\n'
                        '  const assets = ASSETS;\n'
                        '  const nativeFetch = globalThis.fetch.bind(globalThis);\n'
                        '  const urls = new Map();\n'
                        '  function lookup(input) {\n'
                        "    const s = typeof input === 'string' || input instanceof URL ? "
                        'String(input) : input.url;\n'
                        '    const u = new URL(s, location.href);\n'
                        "    const name = u.pathname.split('/').pop();\n"
                        '    const expected = new URL(name, location.href);\n'
                        '    return u.href === expected.href && Object.hasOwn(assets, name) ? name '
                        ': null;\n'
                        '  }\n'
                        '  function bytes(key) {\n'
                        '    return Uint8Array.from(atob(assets[key][1]), c => c.charCodeAt(0));\n'
                        '  }\n'
                        '  function blobURL(key) {\n'
                        '    if (!urls.has(key)) urls.set(key, URL.createObjectURL(new '
                        'Blob([bytes(key)], {type:assets[key][0]})));\n'
                        '    return urls.get(key);\n'
                        '  }\n'
                        '  globalThis.fetch = (input, options) => {\n'
                        '    const key = lookup(input);\n'
                        '    return key ? Promise.resolve(new Response(bytes(key), '
                        "{headers:{'Content-Type':assets[key][0]}})) : nativeFetch(input, "
                        'options);\n'
                        '  };\n'
                        '  if (globalThis.Worklet) {\n'
                        '    const add = Worklet.prototype.addModule;\n'
                        '    Worklet.prototype.addModule = function(url, options) {\n'
                        '      const key = lookup(url);\n'
                        '      return add.call(this, key ? blobURL(key) : url, options);\n'
                        '    };\n'
                        '  }\n'
                        '})();\n'
                        '""".replace("ASSETS", json.dumps(assets, separators=(",", ":")))\n'
                        'js = (src.parent / (base + ".js")).read_text(encoding="utf-8")\n'
                        '# Escape literal closing script tags inside inline JS.\n'
                        'def inline(s):\n'
                        "    return '<script>' + re.sub(r'</script', lambda m: '<\\\\/script', s, "
                        "flags=re.I) + '</script>'\n"
                        'pattern = r\'<script\\b[^>]*\\bsrc=["\\\'](?:\\./)?\' + re.escape(base + '
                        '\'.js\') + r\'["\\\'][^>]*>\\s*</script>\'\n'
                        "html, count = re.subn(pattern, lambda m: inline(bootstrap) + '\\n' + "
                        'inline(js), html, count=1, flags=re.I)\n'
                        'if count != 1:\n'
                        "    raise SystemExit('Expected Godot runtime script tag was not found.')\n"
                        'for name, (mime, data) in assets.items():\n'
                        "    if mime.startswith('image/'):\n"
                        '        html = html.replace(\'src="\' + name + \'"\', \'src="data:\' + '
                        'mime + \';base64,\' + data + \'"\')\n'
                        'dest.parent.mkdir(parents=True, exist_ok=True)\n'
                        'dest.write_text(html, encoding="utf-8")\n'
                        'print(f"Created {dest} ({dest.stat().st_size:,} bytes)")\n',
 'tools/export.ps1': "param([ValidateSet('Windows','Web','All')][string]$Target = 'All')\n"
                     "$ErrorActionPreference = 'Stop'\n"
                     "Set-Location (Join-Path $PSScriptRoot '..')\n"
                     "$Tools = '@@TOOLS@@'\n"
                     'if (!(Test-Path $Tools)) { throw "Missing tools executable: $Tools" }\n'
                     '& $Tools --headless --editor --import --path .\n'
                     "if ($LASTEXITCODE -ne 0) { throw 'Import failed' }\n"
                     "if ($Target -in @('Windows','All')) {\n"
                     "    if (!(Test-Path '@@RELEASE@@')) { throw 'Compile the Windows release "
                     "template first.' }\n"
                     '    New-Item -ItemType Directory -Force builds/windows | Out-Null\n'
                     '    & $Tools --headless --path . --export-release Windows '
                     'builds/windows/Game.exe\n'
                     "    if ($LASTEXITCODE -ne 0) { throw 'Windows export failed' }\n"
                     '}\n'
                     "if ($Target -in @('Web','All')) {\n"
                     "    if (!(Test-Path '@@WEB@@')) { throw 'Compile the Web release template "
                     "first.' }\n"
                     '    New-Item -ItemType Directory -Force builds/web, builds/single | '
                     'Out-Null\n'
                     '    & $Tools --headless --path . --export-release Web builds/web/index.html\n'
                     "    if ($LASTEXITCODE -ne 0) { throw 'Web export failed' }\n"
                     '    python tools/bundle_web.py builds/web/index.html '
                     'builds/single/index.html\n'
                     "    if ($LASTEXITCODE -ne 0) { throw 'Bundling failed' }\n"
                     '}\n'}



DEMOS = {'drawing': 'extends Node2D\n'
            '\n'
            'var elapsed: float = 0.0\n'
            '\n'
            'func _process(delta: float) -> void:\n'
            '\telapsed += delta\n'
            '\tqueue_redraw()\n'
            '\n'
            'func _draw() -> void:\n'
            '\tvar center: Vector2 = Vector2(480, 270)\n'
            '\tdraw_rect(Rect2(80, 120, 160, 100), Color.CORNFLOWER_BLUE)\n'
            '\tdraw_circle(center, 60.0, Color.GOLD)\n'
            '\tdraw_line(center, center + Vector2.from_angle(elapsed) * 120.0, Color.WHITE, 4.0)\n'
            '\tdraw_arc(Vector2(760, 270), 65.0, 0.0, TAU, 64, Color.MEDIUM_SEA_GREEN, 4.0, true)\n'
            '\tdraw_circle(get_global_mouse_position(), 8.0, Color.WHITE)\n',
 'movement': 'extends Node2D\n'
             '\n'
             'var player_position: Vector2 = Vector2(480, 270)\n'
             'var speed: float = 280.0\n'
             '\n'
             'func _process(delta: float) -> void:\n'
             '\tvar direction: Vector2 = Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")\n'
             '\tplayer_position += direction * speed * delta\n'
             '\tplayer_position = player_position.clamp(Vector2(16, 80), Vector2(944, 524))\n'
             '\tqueue_redraw()\n'
             '\n'
             'func _draw() -> void:\n'
             '\tdraw_rect(Rect2(player_position - Vector2(16, 16), Vector2(32, 32)), '
             'Color.CORNFLOWER_BLUE)\n',
 'physics': 'extends Node2D\n'
            '\n'
            'var player: CharacterBody2D = CharacterBody2D.new()\n'
            'var speed: float = 280.0\n'
            'var gravity: float = 1000.0\n'
            '\n'
            'func _ready() -> void:\n'
            '\tplayer.position = Vector2(120, 160)\n'
            '\tadd_child(player)\n'
            '\t_add_box(player, Vector2(32, 32), Color.CORNFLOWER_BLUE)\n'
            '\t_add_platform(Vector2(480, 510), Vector2(960, 40))\n'
            '\t_add_platform(Vector2(340, 400), Vector2(180, 24))\n'
            '\t_add_platform(Vector2(600, 310), Vector2(180, 24))\n'
            '\t_add_platform(Vector2(820, 220), Vector2(150, 24))\n'
            '\n'
            'func _physics_process(delta: float) -> void:\n'
            '\tplayer.velocity.x = Input.get_axis("ui_left", "ui_right") * speed\n'
            '\tplayer.velocity.y += gravity * delta\n'
            '\tif player.is_on_floor() and Input.is_action_just_pressed("ui_accept"):\n'
            '\t\tplayer.velocity.y = -480.0\n'
            '\tplayer.move_and_slide()\n'
            '\tif player.position.y > 650.0 or Input.is_physical_key_pressed(KEY_R):\n'
            '\t\tplayer.position = Vector2(120, 160)\n'
            '\t\tplayer.velocity = Vector2.ZERO\n'
            '\n'
            'func _add_platform(at: Vector2, dimensions: Vector2) -> void:\n'
            '\tvar body: StaticBody2D = StaticBody2D.new()\n'
            '\tbody.position = at\n'
            '\tadd_child(body)\n'
            '\t_add_box(body, dimensions, Color.SLATE_GRAY)\n'
            '\n'
            'func _add_box(body: CollisionObject2D, dimensions: Vector2, tint: Color) -> void:\n'
            '\tvar shape: RectangleShape2D = RectangleShape2D.new()\n'
            '\tshape.size = dimensions\n'
            '\tvar collider: CollisionShape2D = CollisionShape2D.new()\n'
            '\tcollider.shape = shape\n'
            '\tbody.add_child(collider)\n'
            '\tvar visual: Polygon2D = Polygon2D.new()\n'
            '\tvar half: Vector2 = dimensions * 0.5\n'
            '\tvisual.polygon = PackedVector2Array([-half, Vector2(half.x, -half.y), half, Vector2(-half.x, '
            'half.y)])\n'
            '\tvisual.color = tint\n'
            '\tbody.add_child(visual)\n',
 'textures': 'extends Node2D\n'
             '\n'
             'var panel: NinePatchRect = NinePatchRect.new()\n'
             '\n'
             'func _ready() -> void:\n'
             '\ttexture_filter = CanvasItem.TEXTURE_FILTER_NEAREST\n'
             '\tvar image: Image = Image.create(24, 24, false, Image.FORMAT_RGBA8)\n'
             '\timage.fill(Color("27364d"))\n'
             '\timage.fill_rect(Rect2i(0, 0, 24, 3), Color("a8c7f5"))\n'
             '\timage.fill_rect(Rect2i(0, 21, 24, 3), Color("a8c7f5"))\n'
             '\timage.fill_rect(Rect2i(0, 0, 3, 24), Color("a8c7f5"))\n'
             '\timage.fill_rect(Rect2i(21, 0, 3, 24), Color("a8c7f5"))\n'
             '\tvar texture: ImageTexture = ImageTexture.create_from_image(image)\n'
             '\tvar sprite: Sprite2D = Sprite2D.new()\n'
             '\tsprite.texture = texture\n'
             '\tsprite.position = Vector2(130, 200)\n'
             '\tsprite.scale = Vector2(4, 4)\n'
             '\tadd_child(sprite)\n'
             '\tvar atlas: AtlasTexture = AtlasTexture.new()\n'
             '\tatlas.atlas = texture\n'
             '\tatlas.region = Rect2(0, 0, 8, 8)\n'
             '\tvar cropped: Sprite2D = Sprite2D.new()\n'
             '\tcropped.texture = atlas\n'
             '\tcropped.position = Vector2(130, 380)\n'
             '\tcropped.scale = Vector2(6, 6)\n'
             '\tadd_child(cropped)\n'
             '\tpanel.texture = texture\n'
             '\tpanel.patch_margin_left = 8\n'
             '\tpanel.patch_margin_right = 8\n'
             '\tpanel.patch_margin_top = 8\n'
             '\tpanel.patch_margin_bottom = 8\n'
             '\tpanel.position = Vector2(300, 150)\n'
             '\tpanel.size = Vector2(400, 200)\n'
             '\tadd_child(panel)\n'
             '\n'
             'func _process(_delta: float) -> void:\n'
             '\tpanel.size = (get_global_mouse_position() - panel.position).clamp(Vector2(40, 40), '
             'Vector2(630, 360))\n',
 'shader': 'extends Node2D\n'
           '\n'
           'func _ready() -> void:\n'
           '\tvar shader: Shader = Shader.new()\n'
           '\tshader.code = """\n'
           'shader_type canvas_item;\n'
           'void fragment() {\n'
           '\tvec2 p = UV * 2.0 - 1.0;\n'
           '\tfloat wave = sin(length(p) * 24.0 - TIME * 4.0);\n'
           '\tCOLOR = vec4(mix(vec3(0.06, 0.13, 0.27), vec3(0.2, 0.85, 0.9), wave * 0.5 + 0.5), 1.0);\n'
           '}\n'
           '"""\n'
           '\tvar mat: ShaderMaterial = ShaderMaterial.new()\n'
           '\tmat.shader = shader\n'
           '\tvar rect: ColorRect = ColorRect.new()\n'
           '\trect.position = Vector2(250, 100)\n'
           '\trect.size = Vector2(460, 400)\n'
           '\trect.material = mat\n'
           '\tadd_child(rect)\n',
 'particles': 'extends Node2D\n'
              '\n'
              'var emitter: CPUParticles2D = CPUParticles2D.new()\n'
              '\n'
              'func _ready() -> void:\n'
              '\tvar image: Image = Image.create(6, 6, false, Image.FORMAT_RGBA8)\n'
              '\timage.fill(Color.WHITE)\n'
              '\temitter.texture = ImageTexture.create_from_image(image)\n'
              '\temitter.amount = 180\n'
              '\temitter.lifetime = 1.4\n'
              '\temitter.direction = Vector2.UP\n'
              '\temitter.spread = 40.0\n'
              '\temitter.gravity = Vector2(0, 260)\n'
              '\temitter.initial_velocity_min = 80.0\n'
              '\temitter.initial_velocity_max = 220.0\n'
              '\temitter.color = Color.GOLD\n'
              '\temitter.emitting = true\n'
              '\tadd_child(emitter)\n'
              '\n'
              'func _process(_delta: float) -> void:\n'
              '\temitter.position = get_global_mouse_position()\n',
 'audio': 'extends Node2D\n'
          '\n'
          'var player: AudioStreamPlayer = AudioStreamPlayer.new()\n'
          '\n'
          'func _ready() -> void:\n'
          '\t# Generate a short sine wave instead of importing an audio file.\n'
          '\tvar wav: AudioStreamWAV = AudioStreamWAV.new()\n'
          '\twav.format = AudioStreamWAV.FORMAT_16_BITS\n'
          '\twav.mix_rate = 22050\n'
          '\tvar frames: int = 6615\n'
          '\tvar samples: PackedByteArray = PackedByteArray()\n'
          '\tsamples.resize(frames * 2)\n'
          '\tfor i: int in range(frames):\n'
          '\t\tvar t: float = float(i) / float(wav.mix_rate)\n'
          '\t\tvar envelope: float = 1.0 - float(i) / float(frames)\n'
          '\t\tvar sample: int = int(sin(TAU * 440.0 * t) * envelope * 10000.0)\n'
          '\t\tsamples.encode_s16(i * 2, sample)\n'
          '\twav.data = samples\n'
          '\tplayer.stream = wav\n'
          '\tadd_child(player)\n'
          '\tvar button: Button = Button.new()\n'
          '\tbutton.text = "Play generated tone"\n'
          '\tbutton.position = Vector2(350, 220)\n'
          '\tbutton.size = Vector2(260, 60)\n'
          '\tbutton.pressed.connect(player.play.bind(0.0))\n'
          '\tadd_child(button)\n'}

DEMO_MENU = 'extends Node2D\n\n# Each demo is a separate script; no scene files or global classes.\nvar demos: Array[GDScript] = [\n\tpreload("res://demos/drawing.gd"),\n\tpreload("res://demos/movement.gd"),\n\tpreload("res://demos/physics.gd"),\n\tpreload("res://demos/textures.gd"),\n\tpreload("res://demos/shader.gd"),\n\tpreload("res://demos/particles.gd"),\n\tpreload("res://demos/audio.gd"),\n]\nvar titles: Array[String] = ["Drawing", "Movement", "2D physics", "Textures and nine-slice", "Shaders", "CPU particles", "Audio"]\nvar instructions: Array[String] = ["Move mouse to draw a cursor marker.", "Arrow keys: move the square.", "Left/right: move | Space: jump | R: reset.", "Move mouse to resize the nine-slice panel.", "Animated canvas_item shader, generated in code.", "Move mouse to move the particle emitter.", "Click the button to play a generated sine wave."]\nvar active: Node2D\nvar menu: VBoxContainer = VBoxContainer.new()\nvar hint: Label = Label.new()\n\nfunc _ready() -> void:\n\tmenu.position = Vector2(300, 90)\n\tmenu.size = Vector2(360, 0)\n\tmenu.add_theme_constant_override("separation", 8)\n\tadd_child(menu)\n\tvar heading: Label = Label.new()\n\theading.text = "Godot2D - simple demos"\n\tmenu.add_child(heading)\n\tfor i: int in range(demos.size()):\n\t\tvar button: Button = Button.new()\n\t\tbutton.text = titles[i]\n\t\tbutton.custom_minimum_size = Vector2(360, 42)\n\t\tbutton.pressed.connect(_show_demo.bind(i))\n\t\tmenu.add_child(button)\n\thint.position = Vector2(20, 20)\n\thint.hide()\n\tadd_child(hint)\n\nfunc _show_demo(index: int) -> void:\n\tmenu.hide()\n\tactive = demos[index].new() as Node2D\n\tadd_child(active)\n\tmove_child(hint, get_child_count() - 1)\n\thint.text = instructions[index] + " | Esc: menu"\n\thint.show()\n\nfunc _input(event: InputEvent) -> void:\n\tif active != null and event.is_action_pressed("ui_cancel"):\n\t\tremove_child(active)\n\t\tactive.queue_free()\n\t\tactive = null\n\t\thint.hide()\n\t\tmenu.show()\n\t\tget_viewport().set_input_as_handled()\n'

STANDALONE_DEMOS = {'drawing': 'extends Node2D\n'
            '\n'
            'var elapsed: float = 0.0\n'
            '\n'
            'func _ready() -> void:\n'
            '\tvar hint: Label = Label.new()\n'
            '\thint.position = Vector2(20, 20)\n'
            '\thint.text = "Move mouse to draw a cursor marker."\n'
            '\tadd_child(hint)\n'
            '\n'
            'func _process(delta: float) -> void:\n'
            '\telapsed += delta\n'
            '\tqueue_redraw()\n'
            '\n'
            'func _draw() -> void:\n'
            '\tvar center: Vector2 = Vector2(480, 270)\n'
            '\tdraw_rect(Rect2(80, 120, 160, 100), Color.CORNFLOWER_BLUE)\n'
            '\tdraw_circle(center, 60.0, Color.GOLD)\n'
            '\tdraw_line(center, center + Vector2.from_angle(elapsed) * 120.0, Color.WHITE, 4.0)\n'
            '\tdraw_arc(Vector2(760, 270), 65.0, 0.0, TAU, 64, Color.MEDIUM_SEA_GREEN, 4.0, true)\n'
            '\tdraw_circle(get_global_mouse_position(), 8.0, Color.WHITE)\n',
 'movement': 'extends Node2D\n'
             '\n'
             'var player_position: Vector2 = Vector2(480, 270)\n'
             'var speed: float = 280.0\n'
             '\n'
             'func _ready() -> void:\n'
             '\tvar hint: Label = Label.new()\n'
             '\thint.position = Vector2(20, 20)\n'
             '\thint.text = "Arrow keys: move the square."\n'
             '\tadd_child(hint)\n'
             '\n'
             'func _process(delta: float) -> void:\n'
             '\tvar direction: Vector2 = Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")\n'
             '\tplayer_position += direction * speed * delta\n'
             '\tplayer_position = player_position.clamp(Vector2(16, 80), Vector2(944, 524))\n'
             '\tqueue_redraw()\n'
             '\n'
             'func _draw() -> void:\n'
             '\tdraw_rect(Rect2(player_position - Vector2(16, 16), Vector2(32, 32)), '
             'Color.CORNFLOWER_BLUE)\n',
 'physics': 'extends Node2D\n'
            '\n'
            'var player: CharacterBody2D = CharacterBody2D.new()\n'
            'var speed: float = 280.0\n'
            'var gravity: float = 1000.0\n'
            '\n'
            'func _ready() -> void:\n'
            '\tvar hint: Label = Label.new()\n'
            '\thint.position = Vector2(20, 20)\n'
            '\thint.text = "Left/right: move | Space: jump | R: reset."\n'
            '\tadd_child(hint)\n'
            '\tplayer.position = Vector2(120, 160)\n'
            '\tadd_child(player)\n'
            '\t_add_box(player, Vector2(32, 32), Color.CORNFLOWER_BLUE)\n'
            '\t_add_platform(Vector2(480, 510), Vector2(960, 40))\n'
            '\t_add_platform(Vector2(340, 400), Vector2(180, 24))\n'
            '\t_add_platform(Vector2(600, 310), Vector2(180, 24))\n'
            '\t_add_platform(Vector2(820, 220), Vector2(150, 24))\n'
            '\n'
            'func _physics_process(delta: float) -> void:\n'
            '\tplayer.velocity.x = Input.get_axis("ui_left", "ui_right") * speed\n'
            '\tplayer.velocity.y += gravity * delta\n'
            '\tif player.is_on_floor() and Input.is_action_just_pressed("ui_accept"):\n'
            '\t\tplayer.velocity.y = -480.0\n'
            '\tplayer.move_and_slide()\n'
            '\tif player.position.y > 650.0 or Input.is_physical_key_pressed(KEY_R):\n'
            '\t\tplayer.position = Vector2(120, 160)\n'
            '\t\tplayer.velocity = Vector2.ZERO\n'
            '\n'
            'func _add_platform(at: Vector2, dimensions: Vector2) -> void:\n'
            '\tvar body: StaticBody2D = StaticBody2D.new()\n'
            '\tbody.position = at\n'
            '\tadd_child(body)\n'
            '\t_add_box(body, dimensions, Color.SLATE_GRAY)\n'
            '\n'
            'func _add_box(body: CollisionObject2D, dimensions: Vector2, tint: Color) -> void:\n'
            '\tvar shape: RectangleShape2D = RectangleShape2D.new()\n'
            '\tshape.size = dimensions\n'
            '\tvar collider: CollisionShape2D = CollisionShape2D.new()\n'
            '\tcollider.shape = shape\n'
            '\tbody.add_child(collider)\n'
            '\tvar visual: Polygon2D = Polygon2D.new()\n'
            '\tvar half: Vector2 = dimensions * 0.5\n'
            '\tvisual.polygon = PackedVector2Array([-half, Vector2(half.x, -half.y), half, Vector2(-half.x, '
            'half.y)])\n'
            '\tvisual.color = tint\n'
            '\tbody.add_child(visual)\n',
 'textures': 'extends Node2D\n'
             '\n'
             'var panel: NinePatchRect = NinePatchRect.new()\n'
             '\n'
             'func _ready() -> void:\n'
             '\tvar hint: Label = Label.new()\n'
             '\thint.position = Vector2(20, 20)\n'
             '\thint.text = "Move mouse to resize the nine-slice panel."\n'
             '\tadd_child(hint)\n'
             '\ttexture_filter = CanvasItem.TEXTURE_FILTER_NEAREST\n'
             '\tvar image: Image = Image.create(24, 24, false, Image.FORMAT_RGBA8)\n'
             '\timage.fill(Color("27364d"))\n'
             '\timage.fill_rect(Rect2i(0, 0, 24, 3), Color("a8c7f5"))\n'
             '\timage.fill_rect(Rect2i(0, 21, 24, 3), Color("a8c7f5"))\n'
             '\timage.fill_rect(Rect2i(0, 0, 3, 24), Color("a8c7f5"))\n'
             '\timage.fill_rect(Rect2i(21, 0, 3, 24), Color("a8c7f5"))\n'
             '\tvar texture: ImageTexture = ImageTexture.create_from_image(image)\n'
             '\tvar sprite: Sprite2D = Sprite2D.new()\n'
             '\tsprite.texture = texture\n'
             '\tsprite.position = Vector2(130, 200)\n'
             '\tsprite.scale = Vector2(4, 4)\n'
             '\tadd_child(sprite)\n'
             '\tvar atlas: AtlasTexture = AtlasTexture.new()\n'
             '\tatlas.atlas = texture\n'
             '\tatlas.region = Rect2(0, 0, 8, 8)\n'
             '\tvar cropped: Sprite2D = Sprite2D.new()\n'
             '\tcropped.texture = atlas\n'
             '\tcropped.position = Vector2(130, 380)\n'
             '\tcropped.scale = Vector2(6, 6)\n'
             '\tadd_child(cropped)\n'
             '\tpanel.texture = texture\n'
             '\tpanel.patch_margin_left = 8\n'
             '\tpanel.patch_margin_right = 8\n'
             '\tpanel.patch_margin_top = 8\n'
             '\tpanel.patch_margin_bottom = 8\n'
             '\tpanel.position = Vector2(300, 150)\n'
             '\tpanel.size = Vector2(400, 200)\n'
             '\tadd_child(panel)\n'
             '\n'
             'func _process(_delta: float) -> void:\n'
             '\tpanel.size = (get_global_mouse_position() - panel.position).clamp(Vector2(40, 40), '
             'Vector2(630, 360))\n',
 'shader': 'extends Node2D\n'
           '\n'
           'func _ready() -> void:\n'
           '\tvar hint: Label = Label.new()\n'
           '\thint.position = Vector2(20, 20)\n'
           '\thint.text = "Animated canvas_item shader, generated in code."\n'
           '\tadd_child(hint)\n'
           '\tvar shader: Shader = Shader.new()\n'
           '\tshader.code = """\n'
           'shader_type canvas_item;\n'
           'void fragment() {\n'
           '\tvec2 p = UV * 2.0 - 1.0;\n'
           '\tfloat wave = sin(length(p) * 24.0 - TIME * 4.0);\n'
           '\tCOLOR = vec4(mix(vec3(0.06, 0.13, 0.27), vec3(0.2, 0.85, 0.9), wave * 0.5 + 0.5), 1.0);\n'
           '}\n'
           '"""\n'
           '\tvar mat: ShaderMaterial = ShaderMaterial.new()\n'
           '\tmat.shader = shader\n'
           '\tvar rect: ColorRect = ColorRect.new()\n'
           '\trect.position = Vector2(250, 100)\n'
           '\trect.size = Vector2(460, 400)\n'
           '\trect.material = mat\n'
           '\tadd_child(rect)\n',
 'particles': 'extends Node2D\n'
              '\n'
              'var emitter: CPUParticles2D = CPUParticles2D.new()\n'
              '\n'
              'func _ready() -> void:\n'
              '\tvar hint: Label = Label.new()\n'
              '\thint.position = Vector2(20, 20)\n'
              '\thint.text = "Move mouse to move the particle emitter."\n'
              '\tadd_child(hint)\n'
              '\tvar image: Image = Image.create(6, 6, false, Image.FORMAT_RGBA8)\n'
              '\timage.fill(Color.WHITE)\n'
              '\temitter.texture = ImageTexture.create_from_image(image)\n'
              '\temitter.amount = 180\n'
              '\temitter.lifetime = 1.4\n'
              '\temitter.direction = Vector2.UP\n'
              '\temitter.spread = 40.0\n'
              '\temitter.gravity = Vector2(0, 260)\n'
              '\temitter.initial_velocity_min = 80.0\n'
              '\temitter.initial_velocity_max = 220.0\n'
              '\temitter.color = Color.GOLD\n'
              '\temitter.emitting = true\n'
              '\tadd_child(emitter)\n'
              '\n'
              'func _process(_delta: float) -> void:\n'
              '\temitter.position = get_global_mouse_position()\n',
 'audio': 'extends Node2D\n'
          '\n'
          'var player: AudioStreamPlayer = AudioStreamPlayer.new()\n'
          '\n'
          'func _ready() -> void:\n'
          '\tvar hint: Label = Label.new()\n'
          '\thint.position = Vector2(20, 20)\n'
          '\thint.text = "Click the button to play a generated sine wave."\n'
          '\tadd_child(hint)\n'
          '\t# Generate a short sine wave instead of importing an audio file.\n'
          '\tvar wav: AudioStreamWAV = AudioStreamWAV.new()\n'
          '\twav.format = AudioStreamWAV.FORMAT_16_BITS\n'
          '\twav.mix_rate = 22050\n'
          '\tvar frames: int = 6615\n'
          '\tvar samples: PackedByteArray = PackedByteArray()\n'
          '\tsamples.resize(frames * 2)\n'
          '\tfor i: int in range(frames):\n'
          '\t\tvar t: float = float(i) / float(wav.mix_rate)\n'
          '\t\tvar envelope: float = 1.0 - float(i) / float(frames)\n'
          '\t\tvar sample: int = int(sin(TAU * 440.0 * t) * envelope * 10000.0)\n'
          '\t\tsamples.encode_s16(i * 2, sample)\n'
          '\twav.data = samples\n'
          '\tplayer.stream = wav\n'
          '\tadd_child(player)\n'
          '\tvar button: Button = Button.new()\n'
          '\tbutton.text = "Play generated tone"\n'
          '\tbutton.position = Vector2(350, 220)\n'
          '\tbutton.size = Vector2(260, 60)\n'
          '\tbutton.pressed.connect(player.play.bind(0.0))\n'
          '\tadd_child(button)\n'}


INPUT_REGISTERY = """extends RefCounted


# Add your game's input bindings here. Called once by Main._ready().
static func register_inputs() -> void:
\t# add_key(&"move_left", KEY_A)
\t# add_key(&"move_right", KEY_D)
\t# add_key(&"jump", KEY_SPACE)
\t# add_mouse_button(&"attack", MOUSE_BUTTON_LEFT)
\t# add_joypad_button(&"jump", JOY_BUTTON_A)
\tpass


static func add_key(action: StringName, key: Key) -> void:
\tvar event: InputEventKey = InputEventKey.new()
\tevent.physical_keycode = key
\tadd_event(action, event)


static func add_mouse_button(action: StringName, button: MouseButton) -> void:
\tvar event: InputEventMouseButton = InputEventMouseButton.new()
\tevent.button_index = button
\tadd_event(action, event)


static func add_joypad_button(action: StringName, button: JoyButton) -> void:
\tvar event: InputEventJoypadButton = InputEventJoypadButton.new()
\tevent.button_index = button
\tevent.device = -1
\tadd_event(action, event)


static func add_joypad_axis(action: StringName, axis: JoyAxis, direction: float) -> void:
\tvar event: InputEventJoypadMotion = InputEventJoypadMotion.new()
\tevent.axis = axis
\tevent.axis_value = -1.0 if direction < 0.0 else 1.0
\tevent.device = -1
\tadd_event(action, event)


static func add_event(action: StringName, event: InputEvent) -> void:
\tif not InputMap.has_action(action):
\t\tInputMap.add_action(action)
\tif not InputMap.action_has_event(action, event):
\t\tInputMap.action_add_event(action, event)
"""


def runtime_path(engine, target, canonical, explicit=None):
    if explicit:
        return Path(explicit).expanduser().resolve()
    preferred = engine / "bin" / canonical
    if preferred.is_file():
        return preferred
    if target:
        source_bin = engine / "source" / "bin"
        matches = sorted(p for p in source_bin.glob(f"godot.windows.{target}.x86_64*.exe")
                         if ".console." not in p.name and not p.name.endswith(".console.exe"))
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            print(f"Multiple {target} executables found. Use the explicit path option.")
    return preferred


def console_path(executable):
    """Find a console wrapper beside its matching Windows executable."""
    for suffix in (".console.exe", "_console.exe", " console.exe"):
        candidate = executable.with_name(executable.stem + suffix)
        if candidate.is_file() and executable.is_file():
            return candidate
    return executable


def vscode_configs(debug, tools, framework=False):
    # Use a matching console wrapper when available, so print() reaches VS Code.
    runner = console_path(debug)
    # Prefer the separately retained 4.6 tools for importing, if available.
    matching_tools = tools.with_name("godot-tools-4.6.exe")
    importer = matching_tools if matching_tools.is_file() else tools
    import_task = {
        "label": "Import resources", "type": "process",
        "command": console_path(importer).as_posix(),
        "args": ["--headless", "--path", "${workspaceFolder}", "--editor", "--import"],
        "options": {"cwd": "${workspaceFolder}"}, "problemMatcher": [],
        "presentation": {"reveal": "always", "panel": "dedicated", "focus": False}
    }
    run_task = {
        "label": "Run Game", "type": "process",
        "command": runner.as_posix(), "args": ["--path", "${workspaceFolder}"],
        "options": {"cwd": "${workspaceFolder}"},
        "group": {"kind": "build", "isDefault": True}, "problemMatcher": [],
        "presentation": {"reveal": "always", "panel": "dedicated", "clear": True, "focus": False},
        "runOptions": {"instanceLimit": 1}
    }
    # Ctrl+Shift+B always runs directly; an import failure cannot block it.
    # Keep importing completely separate from running; no combined task.
    lsp_task = {
        "label": "Start Language Server (manual fallback)", "type": "process",
        "command": console_path(tools).as_posix(),
        "args": ["--headless", "--editor", "--path", "${workspaceFolder}", "--lsp-port", "6008"],
        "options": {"cwd": "${workspaceFolder}"}, "problemMatcher": [],
        "presentation": {"reveal": "always", "panel": "dedicated", "focus": False},
        "runOptions": {"instanceLimit": 1}
    }
    tasks = [run_task, import_task, lsp_task]
    launch = {
        "name": "Debug stripped runtime", "type": "godot", "request": "launch",
        "project": "${workspaceFolder}", "editor_path": debug.as_posix(),
        "scene": "main", "address": "127.0.0.1", "port": 6007
    }
    if framework:
        tasks.extend(t for t in json.loads(FILES[".vscode/tasks.json"])["tasks"]
                     if t["label"] in ("Export Windows", "Export Web"))
    configs = [launch, {"name": "Attach to game", "type": "godot", "request": "attach",
                        "address": "127.0.0.1", "port": 6007}]
    settings = {
        "godotTools.editorPath.godot4": tools.as_posix(),
        "godotTools.lsp.headless": True,
        "godotTools.lsp.serverHost": "127.0.0.1",
        "godotTools.lsp.serverPort": 6008,
        "godotTools.lsp.autoReconnect.enabled": True,
        "[gdscript]": {
            "editor.quickSuggestions": {"other": True, "comments": False, "strings": True},
            "editor.suggestOnTriggerCharacters": True,
            "editor.parameterHints.enabled": True,
            "editor.wordBasedSuggestions": "off",
            "editor.quickSuggestionsDelay": 0,
            "editor.autoClosingBrackets": "always",
            "editor.autoClosingQuotes": "always",
            "editor.autoClosingOvertype": "always",
            "editor.suggest.snippetsPreventQuickSuggestions": False
        }
    }
    extensions = {"recommendations": ["geequlim.godot-tools"],
                  "unwantedRecommendations": ["CYoJkoY.neo-godot-tools"]}
    return {
        ".vscode/tasks.json": json.dumps({"version": "2.0.0", "tasks": tasks}, indent=2) + "\n",
        ".vscode/launch.json": json.dumps({"version": "0.2.0", "configurations": configs}, indent=2) + "\n",
        ".vscode/settings.json": json.dumps(settings, indent=2) + "\n",
        ".vscode/extensions.json": json.dumps(extensions, indent=2) + "\n"
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", nargs="?", help="Project name (also folder name)")
    parser.add_argument("--engine", default=r"C:\Godot2D", help="Engine root")
    parser.add_argument("--output", help="Parent directory for new projects; default ENGINE/Projects")
    parser.add_argument("--debug", help="Custom debug executable path")
    parser.add_argument("--tools", help="Editor-capable executable path")
    parser.add_argument("--release", help="Custom release executable path")
    parser.add_argument("--web", help="Custom web template ZIP path")
    presets = parser.add_mutually_exclusive_group()
    presets.add_argument("--blank", action="store_true", help="Minimal project with Main.gd, input registry and essential configuration")
    presets.add_argument("--preset", choices=["blank", "demos", "framework", *DEMOS], help="Select a project preset (default: framework)")
    parser.add_argument("--open", action="store_true", help="Open the result in VS Code")
    parser.add_argument("--configure-vscode", metavar="PROJECT", help="Update an existing project’s VS Code settings and run/debug configuration; keep backups")
    args = parser.parse_args()
    preset = "blank" if args.blank else (args.preset or "framework")
    if args.configure_vscode:
        dest = Path(args.configure_vscode).expanduser().resolve()
        if not (dest / "project.godot").is_file():
            parser.error(f"No project.godot in {dest}")
        engine = Path(args.engine).expanduser().resolve()
        debug = runtime_path(engine, "template_debug", "godot2d-debug.exe", args.debug)
        tools = runtime_path(engine, "editor", "godot-tools.exe", args.tools)
        for relative, data in vscode_configs(debug, tools, (dest / "tools/export.ps1").is_file()).items():
            file = dest / relative
            file.parent.mkdir(parents=True, exist_ok=True)
            if file.exists() and file.read_text(encoding="utf-8") != data:
                backup = file.with_name(file.name + ".bak")
                i = 1
                while backup.exists():
                    backup = file.with_name(file.name + f".bak{i}")
                    i += 1
                shutil.copy2(file, backup)
            file.write_text(data, encoding="utf-8")
        print(f"Updated VS Code configuration in {dest}. Press Ctrl+Shift+B to run.")
        if console_path(debug) == debug:
            print("Console wrapper not found. Game launch still works, but terminal output may be missing.")
        return
    name = (args.name or input("Project name: ")).strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,79}", name) or name.endswith(" ") or name.upper() in {"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(1,10)),*(f"LPT{i}" for i in range(1,10))}:
        parser.error("Use a valid Windows folder name: letters, numbers, spaces, hyphens or underscores.")
    engine = Path(args.engine).expanduser().resolve()
    parent = Path(args.output).expanduser().resolve() if args.output else engine / "Projects"
    dest = parent / name
    if dest.exists():
        parser.error(f"Refusing to overwrite existing project: {dest}")
    debug = runtime_path(engine, "template_debug", "godot2d-debug.exe", args.debug)
    release = runtime_path(engine, "template_release", "godot2d-release.exe", args.release)
    tools = runtime_path(engine, "editor", "godot-tools.exe", args.tools)
    web = runtime_path(engine, None, "godot2d-web.zip", args.web)
    paths = {"DEBUG":debug, "RELEASE":release, "TOOLS":tools, "WEB":web}
    for path in paths.values():
        if any(c in path.as_posix() for c in ('"', "'", "%", "\n", "\r")):
            parser.error("Engine paths must not contain quotes, percent signs or newlines.")
    for key, path in paths.items():
        print(f"{key}: {path} ({'found' if path.is_file() else 'missing; configure later'})")
    contents = dict(FILES)
    contents["project.godot"] = contents["project.godot"].replace('config/name="Godot2D"', 'config/name="@@NAME@@"')
    if preset != "framework":
        # Keep only the project settings and development wiring, no game framework.
        essential = {"project.godot", "Main.gd", "run.cmd", ".gitignore",
                     ".vscode/extensions.json", ".vscode/launch.json",
                     ".vscode/settings.json", ".vscode/tasks.json"}
        contents = {key: value for key, value in contents.items() if key in essential}
        contents["Main.gd"] = (
            "extends Node2D\n\n\n"
            "# Called when the node enters the scene tree for the first time.\n"
            "func _ready() -> void:\n\tpass\n\n\n"
            "# Called every frame. 'delta' is the elapsed time since the previous frame.\n"
            "func _process(_delta: float) -> void:\n\tpass\n"
        )
        contents["run.cmd"] = (
            '@echo off\n'
            'setlocal\n'
            'cd /d "%~dp0"\n'
            'if exist "@@TOOLS@@" (\n'
            '  "@@TOOLS@@" --headless --path "%CD%" --editor --import\n'
            '  if errorlevel 1 exit /b 1\n'
            ') else (\n'
            '  echo Development tools not found. Skipping resource import.\n'
            ')\n'
            'if /i "%~1"=="--import-only" exit /b 0\n'
            'if not exist "@@DEBUG@@" (\n'
            '  echo Missing debug runtime: @@DEBUG@@\n'
            '  exit /b 1\n'
            ')\n'
            '"@@DEBUG@@" --path "%CD%" %*\n'
            'exit /b %ERRORLEVEL%\n'
        )
        if preset == "blank":
            contents["inputRegistery.gd"] = INPUT_REGISTERY
            contents["Main.gd"] = contents["Main.gd"].replace(
                "extends Node2D\n", 'extends Node2D\n\nconst InputRegistery = preload("res://inputRegistery.gd")\n', 1
            ).replace(
                "func _ready() -> void:\n\tpass", "func _ready() -> void:\n\tInputRegistery.register_inputs()", 1
            )
        elif preset == "demos":
            contents["Main.gd"] = DEMO_MENU
            contents.update({f"demos/{key}.gd": value for key, value in DEMOS.items()})
        elif preset in STANDALONE_DEMOS:
            contents["Main.gd"] = STANDALONE_DEMOS[preset]
    contents.update(vscode_configs(debug, tools, preset == "framework"))
    dest.mkdir(parents=True, exist_ok=False)
    for relative, data in contents.items():
        data = data.replace("@@NAME@@", name)
        for key, path in paths.items():
            data = data.replace(f"@@{key}@@", path.as_posix())
        file = dest / relative
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(data, encoding="utf-8")
    if preset == "framework":
        for relative in ("assets/textures", "assets/audio", "assets/fonts", "assets/shaders", "resources", "builds/windows", "builds/web", "builds/single"):
            (dest / relative).mkdir(parents=True, exist_ok=True)
    print(f"\nCreated: {dest} (preset: {preset})")
    print("Open the project in VS Code and press Ctrl+Shift+B to run.")
    if console_path(debug) == debug:
        print("Console wrapper not found. Game launch still works, but terminal output may be missing.")
    if not tools.is_file():
        print("Install a matching editor-capable Godot executable at the TOOLS path for imports/LSP.")
    if args.open:
        code = shutil.which("code")
        if code:
            if os.name == "nt" and Path(code).suffix.lower() in (".cmd", ".bat"):
                subprocess.run(["cmd.exe", "/d", "/c", code, str(dest)], check=False)
            else:
                subprocess.run([code, str(dest)], check=False)
        else:
            print("VS Code command not found; open the generated folder manually.")

if __name__ == "__main__":
    main()
