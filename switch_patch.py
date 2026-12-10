"""Switch the game between original and localized resources in place."""

import json
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from contextlib import ExitStack, contextmanager
from pathlib import Path

from install import DATA, GAME, PATCH, patch_file, relpath, sha256


def within(root, name):
    path = root / relpath(name)
    if not path.resolve().is_relative_to(root):
        raise ValueError(f"资源路径超出游戏文件夹：{name}")
    return path


def digest(path):
    return sha256(path) if path.is_file() else None


def steam_build(root):
    if root.parent.name.casefold() != "common":
        return None
    manifest = root.parent.parent / "appmanifest_1437760.acf"
    if not manifest.is_file():
        return None
    data = manifest.read_text(encoding="utf-8-sig")
    install_dir = re.search(r'"installdir"\s+"([^"]+)"', data)
    build = re.search(r'"buildid"\s+"([0-9]+)"', data)
    if install_dir and build and install_dir[1].casefold() == root.name.casefold():
        return int(build[1])
    return None


def game_closed():
    if os.name != "nt":
        return
    ps = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    result = subprocess.run(
        [str(ps), "-NoProfile", "-NonInteractive", "-Command",
         "$ErrorActionPreference = 'Stop'; "
         "if (Get-Process -Name Peripeteia -ErrorAction SilentlyContinue) { exit 3 }; exit 0"],
        capture_output=True, timeout=20,
    )
    if result.returncode == 3:
        raise ValueError("请先退出 Peripeteia，再切换汉化。")
    if result.returncode:
        raise OSError("无法检查游戏进程，请退出游戏后重试。")


@contextmanager
def patch_lock(path):
    with path.open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            try:
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as error:
                raise ValueError("已有另一个补丁窗口正在修改文件。") from error
        yield


def replace_file(source, target, expected):
    fd, path = tempfile.mkstemp(prefix=".peripeteia-cn-", suffix=".tmp", dir=target.parent)
    os.close(fd)
    temp = Path(path)
    try:
        shutil.copy2(source, temp)
        if digest(target) != expected:
            raise ValueError(f"资源在切换期间改变，已停止：{target.name}")
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)


class Switch:
    def __init__(self, root):
        self.root = root.resolve()
        self.data = within(self.root, DATA).resolve()
        if not within(self.root, GAME).is_file() or not self.data.is_dir():
            raise ValueError("请把补丁文件解压到 Peripeteia.exe 所在的文件夹。")
        self.cache = within(self.root, ".peripeteia-cn").resolve()
        self.journal = within(self.cache, "state.json")
        self.originals = within(self.cache, "originals")

    def load_state(self):
        if not self.journal.exists():
            return None
        state = json.loads(self.journal.read_text(encoding="utf-8"))
        if state["format"] != 1 or not state["files"]:
            raise ValueError("无法识别原版备份记录。")
        return state

    def write_state(self, state):
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", prefix="state-", suffix=".tmp", dir=self.cache, delete=False
        ) as stream:
            temp = Path(stream.name)
            json.dump(state, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.replace(temp, self.journal)
        finally:
            temp.unlink(missing_ok=True)

    def check_build(self, expected):
        live_build = steam_build(self.root)
        if live_build is not None and live_build != expected:
            raise ValueError(
                f"Steam Build 为 {live_build}，此补丁或备份对应 {expected}。"
                "请在 Steam 验证游戏文件完整性，再使用当前版本的汉化补丁。"
            )

    def backup_file(self, sha):
        if not re.fullmatch("[0-9a-f]{64}", sha):
            raise ValueError("原版备份校验记录无效。")
        return within(self.originals, sha)

    def read_live(self, files):
        return {name: digest(within(self.data, name)) for name in files}

    def ensure_known(self, files, live):
        foreign = [name for name, hashes in files.items()
                   if live[name] not in (hashes["original"], hashes["localized"])]
        if foreign:
            raise ValueError(
                "这些游戏资源已被更新或另一个模组修改，保留现状和原版备份。"
                "\n" + "\n".join(foreign[:6]) + "\n可在 Steam 验证游戏文件完整性。"
            )

    def status(self):
        state = self.load_state()
        if not state:
            return "未启用"
        build = steam_build(self.root)
        if build is not None and build != state["build"]:
            return f"Steam 已更新到 {build}，旧备份对应 {state['build']}"
        phase = state["phase"]
        if phase != "enabled":
            return "上次切换未完成，可选 2 恢复原版"
        live = self.read_live(state["files"])
        if all(live[name] == hashes["localized"] for name, hashes in state["files"].items()):
            return f"已启用（内容版本 {state['content']}）"
        if all(live[name] == hashes["original"] for name, hashes in state["files"].items()):
            return "原版文件已恢复，选 2 清理切换记录"
        return "部分游戏资源已变化，选 2 检查并恢复"

    def enable(self):
        game_closed()
        with zipfile.ZipFile(PATCH) as package:
            manifest = json.loads(package.read("manifest.json"))
            if manifest.get("format") != 1:
                raise ValueError("补丁数据和切换程序的格式不匹配。")
            self.check_build(manifest["steam_build"])
            files = {
                name: {"original": manifest["required"][name], "localized": item["sha256"]}
                for name, item in manifest["patches"].items()
            }
            state = self.load_state()
            if state:
                live = self.read_live(state["files"])
                if (state["build"] == manifest["steam_build"] and state["files"] == files
                        and all(live[name] == item["localized"] for name, item in files.items())):
                    if state["phase"] != "enabled":
                        state["phase"] = "enabled"
                        self.write_state(state)
                    print("汉化已启用。可直接从 Steam 启动。")
                    return
                if state["build"] == manifest["steam_build"]:
                    raise ValueError("已有一次汉化安装记录。请选 2 恢复原版，再选 1 启用。")
                if any(live[name] == item["localized"] for name, item in state["files"].items()):
                    raise ValueError("检测到 Steam 已更新，但仍有旧汉化文件。请先在 Steam 验证完整性。")

            live = self.read_live(manifest["required"])
            mismatch = [name for name, sha in manifest["required"].items() if live[name] != sha]
            if mismatch:
                raise ValueError(
                    f"原版资源与 Steam Build {manifest['steam_build']} 的补丁基线不符。"
                    "\n" + "\n".join(mismatch[:6]) + "\n请修复原版或换用当前版本的汉化补丁。"
                )
            required_space = 2 * sum(within(self.data, name).stat().st_size for name in files)
            required_space += max(within(self.data, name).stat().st_size for name in files)
            if shutil.disk_usage(self.cache).free < required_space + 128 * 1024 * 1024:
                raise ValueError("游戏所在磁盘剩余空间不足以备份和暂存修改的资源。")

            self.originals.mkdir(exist_ok=True)
            with tempfile.TemporaryDirectory(prefix="stage-", dir=self.cache) as folder:
                stage = Path(folder).resolve()
                with ExitStack() as stack:
                    handles = {
                        name: stack.enter_context(within(self.data, name).open("rb"))
                        for name in manifest["required"]
                    }
                    for name, item in manifest["patches"].items():
                        target = within(stage, name)
                        target.parent.mkdir(parents=True, exist_ok=True)
                        patch_file(package, self.data, target, item, handles)
                        print(f"已生成并校验 {name}", flush=True)
                for name, item in files.items():
                    backup = self.backup_file(item["original"])
                    if digest(backup) != item["original"]:
                        replace_file(within(self.data, name), backup, digest(backup))
                    if digest(backup) != item["original"]:
                        raise ValueError(f"备份校验失败：{name}")
                self.check_build(manifest["steam_build"])
                game_closed()
                new_state = {
                    "format": 1, "phase": "enabling", "build": manifest["steam_build"],
                    "content": manifest["patch_version"], "files": files,
                }
                self.write_state(new_state)
                try:
                    for name, item in files.items():
                        self.check_build(new_state["build"])
                        replace_file(within(stage, name), within(self.data, name), item["original"])
                    new_state["phase"] = "enabled"
                    self.write_state(new_state)
                except (OSError, ValueError, KeyboardInterrupt):
                    try:
                        self.disable()
                    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
                        print(f"未能自动恢复全部资源，原版备份仍在。原因：{error}")
                    raise
            print("汉化已启用。可直接从 Steam 启动。")

    def disable(self):
        game_closed()
        state = self.load_state()
        if not state:
            print("没有本补丁的启用记录。")
            return
        self.check_build(state["build"])
        files = state["files"]
        live = self.read_live(files)
        self.ensure_known(files, live)
        pending = [name for name, sha in live.items() if sha != files[name]["original"]]
        for name in pending:
            original = files[name]["original"]
            if digest(self.backup_file(original)) != original:
                raise ValueError(f"原版备份缺失或不完整：{name}。可在 Steam 验证完整性。")
        state["phase"] = "disabling"
        self.write_state(state)
        for name in pending:
            self.check_build(state["build"])
            item = files[name]
            replace_file(self.backup_file(item["original"]), within(self.data, name), live[name])
            print(f"已还原 {name}", flush=True)
        self.journal.unlink()
        print("汉化已取消。可直接从 Steam 启动原版。")

    def run(self, action):
        if action == "status":
            print(self.status())
            return
        self.cache.mkdir(exist_ok=True)
        with patch_lock(within(self.cache, "switch.lock")):
            if action == "enable":
                self.enable()
            elif action == "disable":
                self.disable()


def run_switch(root, action):
    game = Switch(root)
    if action != "menu":
        game.run(action)
        return
    print("Peripeteia 简体中文补丁")
    print(f"当前状态：{game.status()}")
    print("1. 启用汉化\n2. 取消汉化\n0. 退出")
    choice = input("请选择：").strip()
    if choice in {"0", ""}:
        return
    if choice not in {"1", "2"}:
        raise ValueError("请输入 1、2 或 0。")
    game.run({"1": "enable", "2": "disable"}[choice])
