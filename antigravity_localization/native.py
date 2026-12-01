"""Plan desktop JS changes from untouched official sources."""

from dataclasses import dataclass

from antigravity_localization import build_preload, renderer_source


@dataclass(frozen=True)
class Edit:
    path: str
    anchor: str
    replacement: str

    def match(self, source):
        if source is None:
            return "missing_file", 0
        count = source.count(self.anchor)
        return ("ok" if count == 1 else "unexpected_count" if count else "drifted"), count


PRELOAD = "dist/preload.js"
MENU = "dist/menu.js"
UPDATER = "dist/updater.js"
LANGUAGE_SERVER = "dist/languageServer.js"
MAIN = "dist/main.js"
REDIRECTS = "dist/redirects.js"
MENU_EDITS = (
    Edit(MENU,
         "const submenuItem = appMenu.items.find((item) => item.label === submenuLabel);",
         "const submenuItem = appMenu.items.find((item) => item.label === submenuLabel || item.__agOrigLabel === submenuLabel);"),
    Edit(MENU,
         "const viewMenuItem = appMenu.items?.find((item) => item.label === 'View');",
         "const viewMenuItem = appMenu.items?.find((item) => item.role?.toLowerCase() === 'viewmenu' || item.label === 'View' || item.__agOrigLabel === 'View');"),
    Edit(MENU,
         "const action = updater_1.updateActions[menuItem.label];",
         "const action = updater_1.updateActions[menuItem.__agUpdateStep ?? menuItem.__agOrigLabel ?? menuItem.label];"),
    Edit(UPDATER,
         "        if (item) {\n"
         "            item.label = step;\n"
         "            item.enabled = exports.updateActions[step] !== undefined;\n"
         "        }",
         "        if (item) {\n"
         "            item.__agUpdateStep = step;\n"
         "            item.label = exports._agTranslateUpdateStep?.(step) ?? step;\n"
         "            item.enabled = exports.updateActions[step] !== undefined;\n"
         "        }"),
)
DISPLAY_EDITS = (
    Edit("dist/tray.js",
         "(count > 0 ? `${count}` : 'No') +\n"
         "                    ' agent' +\n"
         "                    (count === 1 ? '' : 's') +\n"
         "                    ' running'",
         "(count > 0 ? `${count} 个智能体运行中` : '暂无运行中的智能体')"),
    Edit(MAIN, "label: 'No agents running'", "label: '暂无运行中的智能体'"),
    Edit(MAIN, "label: `Open ${electron_1.app.getName()}`", "label: `打开 ${electron_1.app.getName()}`"),
    Edit(MAIN, "label: 'Quit'", "label: '退出'"),
    Edit(MAIN, "buttons: ['Cancel', 'Quit']", "buttons: ['取消', '退出']"),
    Edit(MAIN, "title: 'Confirm Quit'", "title: '确认退出'"),
    Edit(MAIN, "message: 'Are you sure you want to quit?'", "message: '确定要退出 Antigravity 吗？'"),
    Edit(MAIN, "detail: 'There may be agents or background tasks running.'", "detail: '当前可能仍有智能体或后台任务正在运行。'"),
    Edit("dist/provisionSplash.js", "Setting up WSL: ", "正在配置 WSL: "),
)
SWARM_EDIT = Edit(
    REDIRECTS,
    "function pluginResponse(response, target, frame) {\n"
    "    const location = response.headers.get('location');\n"
    "    if (!REDIRECT_STATUSES.has(response.status) || location === null) {\n"
    "        return response;",
    "function pluginResponse(response, target, frame) {\n"
    "    const location = response.headers.get('location');\n"
    "    if (!REDIRECT_STATUSES.has(response.status) || location === null) {\n"
    "        return agZhSwarmResponse(response, frame);",
)
NATIVE_EDITS = MENU_EDITS + DISPLAY_EDITS + (SWARM_EDIT,)
PATCH_TARGETS = tuple(dict.fromkeys([PRELOAD, LANGUAGE_SERVER, *(edit.path for edit in NATIVE_EDITS)]))


def _append(source, script):
    return source.rstrip() + "\n\n" + script.rstrip() + "\n"


def patched_sources(official):
    """Return the desired bytes for each managed file, including official fallbacks."""
    sources = {name: content.decode("utf-8").replace("\r\n", "\n") for name, content in official.items()}
    if not sources.get(PRELOAD, "").strip():
        raise ValueError(f"新版核心包缺少有效的渲染器入口 {PRELOAD}")

    updated = {PRELOAD: _append(sources[PRELOAD], build_preload())}
    # The original menu labels participate in zoom and updater action lookups.
    # Install the hook only when every dependent lookup can be patched together.
    statuses = {edit: edit.match(sources.get(edit.path))[0] for edit in NATIVE_EDITS}
    menu_ready = all(statuses[edit] == "ok" for edit in MENU_EDITS)
    if not menu_ready:
        print("[提示] 原生菜单锚点有变化，保留官方菜单与更新状态处理。")

    enabled = NATIVE_EDITS if menu_ready else DISPLAY_EDITS + (SWARM_EDIT,)
    for edit in enabled:
        status = statuses[edit]
        if status == "ok":
            source = updated.get(edit.path, sources[edit.path])
            updated[edit.path] = source.replace(edit.anchor, edit.replacement, 1)
        elif status == "unexpected_count":
            print(f"[提示] {edit.path} 中锚点出现多次，保留原文案：{edit.anchor.splitlines()[0]}")

    if menu_ready:
        updated[MENU] = _append(updated[MENU], renderer_source("menu.js"))
    if statuses[SWARM_EDIT] == "ok":
        updated[REDIRECTS] = _append(updated[REDIRECTS], renderer_source("swarm_board.js"))
    elif statuses[SWARM_EDIT] == "drifted":
        print("[提示] 插件协议入口有变化，蜂群面板使用官方文案。")
    language_server = sources.get(LANGUAGE_SERVER, "")
    if language_server.count("async function startLanguageServer(") == 1:
        updated[LANGUAGE_SERVER] = _append(language_server, renderer_source("system_proxy.js"))
    elif LANGUAGE_SERVER in official:
        print("[提示] 语言服务启动入口有变化，使用官方代理行为。")

    return {name: updated[name].encode("utf-8") if name in updated else raw for name, raw in official.items()}
