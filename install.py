"""Create a localized copy of a supported Peripeteia installation."""

import argparse
import bz2
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath


PATCH = Path(__file__).with_name("game-patch.zip")
GAME = "Peripeteia.exe"
DATA = "Peripeteia_Data"


def sha256(path):
    with path.open("rb") as stream:
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
        return digest.hexdigest()


def signed_number(data, offset):
    if offset < 0 or offset + 8 > len(data):
        raise ValueError("差分数据不完整。")
    value = int.from_bytes(data[offset : offset + 8], "little")
    return -(value & ((1 << 63) - 1)) if value >> 63 else value


def apply_difference(old, patch):
    if not patch.startswith(b"BSDIFF40"):
        raise ValueError("不支持的差分格式。")
    control_size, delta_size, output_size = (signed_number(patch, i) for i in (8, 16, 24))
    edge = 32 + control_size
    tail = edge + delta_size
    if min(control_size, delta_size, output_size) < 0 or tail > len(patch):
        raise ValueError("差分长度损坏。")
    control = bz2.decompress(patch[32:edge])
    deltas = bz2.decompress(patch[edge:tail])
    extra = bz2.decompress(patch[tail:])
    result = bytearray()
    old_pos = delta_pos = extra_pos = step = 0
    while len(result) < output_size:
        use, add, skip = (signed_number(control, step + i) for i in (0, 8, 16))
        if min(use, add) < 0 or len(result) + use + add > output_size:
            raise ValueError("差分越界。")
        if delta_pos + use > len(deltas) or extra_pos + add > len(extra):
            raise ValueError("差分数据缺失。")
        block = bytearray(deltas[delta_pos : delta_pos + use])
        start = max(0, -old_pos)
        stop = min(use, len(old) - old_pos)
        for j in range(start, stop):
            block[j] = (block[j] + old[old_pos + j]) & 255
        result.extend(block)
        result.extend(extra[extra_pos : extra_pos + add])
        old_pos += use + skip
        delta_pos += use
        extra_pos += add
        step += 24
    return bytes(result)


def relpath(name):
    relative = PurePosixPath(name)
    if not relative.parts or relative.is_absolute() or ".." in relative.parts or ":" in name or "\\" in name:
        raise ValueError("补丁含无效的资源路径。")
    return Path(*relative.parts)


def patch_file(archive, source_data, destination, entry, handles):
    with destination.open("wb") as out:
        for action, source, offset, size, *payload in entry["ops"]:
            origin = handles.get(source)
            if origin is None:
                raise ValueError(f"未校验的来源资源：{source}")
            origin.seek(offset)
            segment = origin.read(size)
            if len(segment) != size:
                raise ValueError(f"补丁读取越界：{source}")
            if action == "copy":
                out.write(segment)
            elif action == "diff" and len(payload) == 1:
                out.write(apply_difference(segment, archive.read(payload[0])))
            else:
                raise ValueError(f"不支持的补丁操作：{action}")
    if sha256(destination) != entry["sha256"]:
        raise ValueError(f"输出校验失败：{destination.relative_to(source_data.parent) if destination.is_relative_to(source_data.parent) else destination.name}")


def install(source, target, verify_only=False):
    source = source.resolve()
    target = target.resolve()
    source_data = source / DATA
    if not (source / GAME).is_file() or not source_data.is_dir():
        raise ValueError("请选择含 Peripeteia.exe 的 Steam 游戏文件夹。")
    if target == source or target.is_relative_to(source) or source.is_relative_to(target):
        raise ValueError("请把汉化副本放在 Steam 原版文件夹之外。")
    if not verify_only and target.exists():
        raise ValueError(f"目标文件夹已存在，请选一个新路径：{target}")
    with zipfile.ZipFile(PATCH) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        if manifest.get("format") != 1:
            raise ValueError("安装脚本与补丁格式不匹配。")
        for name, expected in manifest["required"].items():
            path = source_data / relpath(name)
            if not path.is_file() or sha256(path) != expected:
                raise ValueError(f"原版校验不匹配：{name}。需要 Steam Build {manifest['steam_build']}。")
        if verify_only:
            print(f"原版已通过校验，共 {len(manifest['required'])} 项资源。")
            return
        space_required = sum(p.stat().st_size for p in source.rglob("*") if p.is_file())
        target.parent.mkdir(parents=True, exist_ok=True)
        if shutil.disk_usage(target.parent).free < space_required + 32 * 1024 * 1024:
            raise ValueError("目标磁盘剩余空间不足以复制游戏。")
        with tempfile.TemporaryDirectory(prefix=".peripeteia-cn-", dir=target.parent) as temporary:
            staging = Path(temporary) / "game"
            shutil.copytree(source, staging, ignore=shutil.ignore_patterns("*.lnk"))
            handles = {}
            try:
                for name in manifest["required"]:
                    handles[name] = (source_data / relpath(name)).open("rb")
                for name, entry in manifest["patches"].items():
                    destination = staging / DATA / relpath(name)
                    patch_file(archive, source_data, destination, entry, handles)
                    print(f"已校验 {name}", flush=True)
            finally:
                for handle in handles.values():
                    handle.close()
            staging.rename(target)
    print(f"安装完成。启动 {target / GAME}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--switch", choices=("menu", "enable", "disable", "status"),
                        help="切换当前游戏安装的汉化状态")
    parser.add_argument("game", nargs="?", type=Path, help="Steam 游戏目录")
    parser.add_argument("--output", type=Path, help="汉化副本目录")
    parser.add_argument("--verify", action="store_true", help="只校验原版")
    args = parser.parse_args()
    try:
        if args.switch:
            from switch_patch import run_switch
            run_switch(args.game or Path(__file__).resolve().parent, args.switch)
            return 0
        source = args.game or Path(input("Steam 游戏目录（含 Peripeteia.exe）：").strip().strip('"'))
        target = args.output or source.resolve().with_name("Peripeteia-CN")
        install(source, target, verify_only=args.verify)
    except (OSError, ValueError, KeyError, EOFError, zipfile.BadZipFile, subprocess.SubprocessError) as error:
        print(f"安装停止。{error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("操作已中断。可重新打开菜单查看状态。", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
