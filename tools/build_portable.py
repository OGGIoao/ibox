"""Build a Windows x64 portable iBox from a reviewed wheel and pinned CPython.

Standard library only. Never installs a runtime, edits PATH, or publishes a build.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import urllib.request
import zipfile

PYTHON_VERSION = "3.14.10"
PYTHON_URL = "https://www.python.org/ftp/python/3.14.10/python-3.14.10-embed-amd64.zip"
PYTHON_SHA256 = "90905e64a840557d8c1bc4f5b74db3d7ee85e3ffb217611cac1c7813acea4159"
ROOT = Path(__file__).resolve().parents[1]


def extract(archive, destination):
    destination = destination.resolve()
    for item in archive.infolist():
        parts = PurePosixPath(item.filename).parts
        if ".." in parts or "\\" in item.filename or not (destination / item.filename).resolve().is_relative_to(destination):
            raise ValueError("Archive contains an invalid path")
    archive.extractall(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheel", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--runtime-zip", type=Path, required=True)
    args = parser.parse_args()
    wheel, output, runtime_zip = args.wheel.resolve(), args.output_dir.resolve(), args.runtime_zip.resolve()
    if output.exists():
        parser.error("choose a new output directory; existing builds are never overwritten")
    if not wheel.is_file() or not wheel.name.startswith("ibox-") or wheel.suffix != ".whl":
        parser.error("provide a built iBox wheel")
    runtime_zip.parent.mkdir(parents=True, exist_ok=True)
    if not runtime_zip.exists():
        request = urllib.request.Request(PYTHON_URL, headers={"User-Agent": "iBox-portable-builder"})
        with urllib.request.urlopen(request, timeout=45) as response:
            payload = response.read(32 * 1024 * 1024 + 1)
        if len(payload) > 32 * 1024 * 1024:
            raise ValueError("runtime download exceeded expected size")
        if hashlib.sha256(payload).hexdigest() != PYTHON_SHA256:
            raise ValueError("runtime download does not match the official release digest")
        runtime_zip.write_bytes(payload)
    if hashlib.sha256(runtime_zip.read_bytes()).hexdigest() != PYTHON_SHA256:
        raise ValueError("runtime archive does not match the official release digest")
    version = wheel.name.split("-")[1]
    bundle = output / ("iBox-" + version + "-Windows-x64")
    runtime, app = bundle / "runtime", bundle / "app"
    runtime.mkdir(parents=True)
    app.mkdir()
    with zipfile.ZipFile(runtime_zip) as archive:
        extract(archive, runtime)
    with zipfile.ZipFile(wheel) as archive:
        if any("/explain/" in name for name in archive.namelist()):
            raise ValueError("the old local explain draft must not be bundled")
        extract(archive, app)
    pth = next(runtime.glob("python*._pth"))
    pth.write_text("python314.zip\n.\n../app\n", encoding="utf-8")
    launcher = '@echo off\r\nchcp 65001 >nul\r\ncd /d "%~dp0"\r\nif not defined IBOX_HOME set "IBOX_HOME=%~dp0data"\r\n"%~dp0runtime\\python.exe" -m ibox %*\r\nif errorlevel 1 (\r\n  echo iBox could not start. Keep the runtime and app folders beside this file.\r\n  pause\r\n)\r\n'
    (bundle / "iBox.cmd").write_bytes(launcher.encode("ascii"))
    (bundle / "开始使用.txt").write_text(
        "iBox · 灯下工具箱\n\n双击 iBox.cmd 打开，无需安装 Python。\n"
        "输入：这台电脑的参数是什么\n先看完整命令，随后会自动只读查询，并显示本机结果。\n"
        "c 复制命令，d 看说明，q 返回，/exit 退出。回车可按编号选工具。\n"
        "请保留 runtime 和 app 文件夹。运行前先解压整个 ZIP，不要只打开压缩包里的启动文件。\n"
        "面向 Windows x64；Git、Ollama、Tailscale 查询需要你本机已有对应软件，工具不会自动安装。\n"
        "本包包含 Python，许可见 runtime/LICENSE.txt；iBox 许可见 LICENSE。\n", encoding="utf-8")
    for name in ("LICENSE", "NOTICE.md"):
        shutil.copy2(ROOT / name, bundle / name)
    manifest = {"ibox_version": version, "runtime_version": PYTHON_VERSION, "runtime_url": PYTHON_URL,
                "runtime_sha256": PYTHON_SHA256, "wheel_sha256": hashlib.sha256(wheel.read_bytes()).hexdigest(),
                "files": {str(path.relative_to(bundle)).replace("\\", "/"): hashlib.sha256(path.read_bytes()).hexdigest()
                          for path in sorted(bundle.rglob("*")) if path.is_file()}}
    (bundle / "build-manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    zip_path = output / (bundle.name + ".zip")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(bundle.rglob("*")):
            if path.is_file():
                archive.write(path, str(path.relative_to(output)))
    print(json.dumps({"bundle": str(bundle), "zip": str(zip_path), "zip_bytes": zip_path.stat().st_size,
                      "zip_sha256": hashlib.sha256(zip_path.read_bytes()).hexdigest(), "runtime": PYTHON_VERSION}))


if __name__ == "__main__":
    main()
