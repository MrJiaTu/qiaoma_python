"""跨平台验证 Windows 构建脚本，不在测试里安装依赖或运行二进制文件。"""

import runpy
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
BUILD = runpy.run_path(str(TOOLS / "build_windows.py"))
ACCEPTANCE = runpy.run_path(str(TOOLS / "test_windows.py"))
CHECK = ACCEPTANCE["check_bundle"]


def _wheel(root, version, *, name="qiaoma", tag=None, info=True):
    path = root / f"qiaoma-{version}-py3-none-any.whl"
    with ZipFile(path, "x") as archive:
        archive.writestr(
            f"qiaoma-{version}.dist-info/METADATA",
            f"Name: {name}\nVersion: {tag or version}\n",
        )
        if info:
            archive.writestr("qiaoma/curriculum/info.toml", "exercise")
    return path


@pytest.mark.parametrize("version", ["1.1.0", "1.1.0.dev0"])
def test_accept_release_or_development_wheel(tmp_path, version):
    assert BUILD["wheel_version"](_wheel(tmp_path, version)) == version


@pytest.mark.parametrize(
    "change",
    [{"name": "other"}, {"tag": "1.0.0"}, {"info": False}],
)
def test_reject_mislabeled_packages(tmp_path, change):
    with pytest.raises(ValueError):
        BUILD["wheel_version"](_wheel(tmp_path, "1.1.0", **change))


def _files(tmp_path):
    version = "1.1.0.dev0"
    wheel = _wheel(tmp_path, version)
    app = tmp_path / "Qiaoma"
    for relative in (
        "Qiaoma.exe",
        "README.txt",
        "LICENSE",
        "runtime/LICENSE.txt",
        "runtime/python.exe",
        "runtime/vcruntime140.dll",
        "runtime/Lib/site-packages/qiaoma/curriculum/info.toml",
    ):
        path = app / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"exercise" if relative.endswith("info.toml") else b"local")
    (app / "versions.txt").write_text(
        f"{wheel.name} SHA256 {sha256(wheel.read_bytes()).hexdigest()}\nqiaoma=={version}\n",
        encoding="utf-8",
    )
    result = tmp_path / f"qiaoma-{version}-windows-x64.zip"
    BUILD["write_bundle"](app, result)
    return result, version, wheel


def test_bundle_tracks_input_wheel_and_keeps_existing_archive(tmp_path):
    result, version, wheel = _files(tmp_path)
    before = result.read_bytes()
    with pytest.raises(ValueError, match="同名"):
        BUILD["write_bundle"](tmp_path / "Qiaoma", result)
    assert result.read_bytes() == before
    with ZipFile(result) as archive:
        CHECK(archive, version, wheel)
        wheel.write_bytes(b"other build")
        with pytest.raises(ValueError, match="摘要不一致"):
            CHECK(archive, version, wheel)
        with pytest.raises(ValueError, match="版本"):
            CHECK(archive, "1.0.2")


@pytest.mark.parametrize("kind", ["extra", "changed"])
def test_package_must_match_actual_wheel_contents(tmp_path, kind):
    original, version, wheel = _files(tmp_path)
    result = tmp_path / "different.zip"
    with ZipFile(original) as source, ZipFile(result, "x") as archive:
        for name in source.namelist():
            data = source.read(name)
            if kind == "changed" and name.endswith("info.toml"):
                data += b"modified"
            archive.writestr(name, data)
        if kind == "extra":
            archive.writestr(
                "Qiaoma/runtime/Lib/site-packages/qiaoma/local.py", "local"
            )
    with ZipFile(result) as archive, pytest.raises(ValueError, match="内容不一致"):
        CHECK(archive, version, wheel)


@pytest.mark.parametrize(
    "extra",
    [
        "Qiaoma/../outside",
        "Qiaoma/qiaoma.exe",
        "Qiaoma/runtime/Lib/usercustomize.py",
        "Qiaoma/runtime/Lib/site-packages/local.PTH",
        "Qiaoma/runtime/Lib/site-packages/demo.dist-info/direct_url.json",
        "Qiaoma/state.json",
        "Qiaoma/state-damaged-20261227.json",
        "Qiaoma/.qiaoma.lock",
        "Qiaoma/.qiaoma-state.previous.json",
        "Qiaoma/drafts/answer.py",
        "Qiaoma/runtime/Lib/CON.txt",
        "Qiaoma/runtime/Lib/name./lesson.py",
        "Qiaoma/runtime/Lib/temp /extra.py",
    ],
)
def test_reject_unwanted_files_before_extraction(tmp_path, extra):
    result, version, wheel = _files(tmp_path)
    with ZipFile(result, "a") as archive:
        archive.writestr(extra, b"unexpected")
    with ZipFile(result) as archive, pytest.raises(ValueError):
        CHECK(archive, version, wheel)


def test_runtime_is_independent(tmp_path):
    build = runpy.run_path(
        str(Path(__file__).resolve().parents[1] / "tools/build_windows.py")
    )
    source, target = tmp_path / "build", tmp_path / "敲码 体验"
    included = [
        "python.exe",
        "python3.dll",
        "python313.dll",
        "vcruntime140.dll",
        "LICENSE.txt",
        "DLLs/_ssl.pyd",
        "Lib/encodings/utf_8.py",
        "Lib/unittest/mock.py",
    ]
    excluded = [
        "Scripts/pip.exe",
        "Lib/site-packages/local.py",
        "Lib/test/sample.py",
        "Lib/sitecustomize.py",
        "Lib/usercustomize.py",
        "Lib/developer.pth",
        "Lib/ensurepip/wheel.whl",
        "Lib/__pycache__/old.pyc",
        "DLLs/_testcapi.pyd",
    ]
    for relative in included + excluded:
        path = source / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"sample")
    build["copy_runtime"](source, target, "python313.dll")
    for relative in included:
        assert (target / relative).read_bytes() == b"sample"
    for relative in excluded:
        assert not (target / relative).exists()
    assert (target / "python313._pth").read_text().splitlines() == [
        ".",
        "DLLs",
        "Lib",
        "Lib\\site-packages",
        "import site",
    ]


def test_linked_runtime_content_is_rejected_before_copy(tmp_path, directory_link):
    source, runtime = tmp_path / "source", tmp_path / "runtime"
    (source / "Lib").mkdir(parents=True)
    (source / "DLLs").mkdir()
    for name in (
        "python.exe",
        "python3.dll",
        "python313.dll",
        "vcruntime140.dll",
        "LICENSE.txt",
    ):
        (source / name).write_bytes(b"sample")
    other = tmp_path / "other"
    other.mkdir()
    (other / "personal.txt").write_bytes(b"unrelated")
    directory_link(source / "Lib/external", other)
    with pytest.raises(ValueError, match="链接"):
        BUILD["copy_runtime"](source, runtime, "python313.dll")
    assert not (runtime / "Lib/external/personal.txt").exists()


def test_unsigned_preview_must_be_labeled_and_cannot_pass_signed_verification():
    report = ACCEPTANCE["signature_report"]
    record = {"status": "NotSigned", "thumbprint": None, "timestamp": False}
    assert "未签名" in report(record)
    with pytest.raises(ValueError, match="未签名"):
        report(record, "A" * 40)


def test_signature_query_uses_system_modules_and_a_literal_path(tmp_path, monkeypatch):
    import os
    import subprocess

    target = tmp_path / "预览 [1] & 2.exe"
    target.write_bytes(b"placeholder")
    monkeypatch.setenv("SystemRoot", str(tmp_path))
    monkeypatch.setenv("PSModulePath", "host-modules")

    def query(command, **options):
        modules = Path(command[0]).parent / "Modules"
        assert options["env"]["PSModulePath"] == str(modules)
        assert options["env"]["QIAOMA_VERIFY_LAUNCHER"] == str(target.resolve())
        assert target.name not in command[-1]
        assert "Get-AuthenticodeSignature -LiteralPath" in command[-1]
        return subprocess.CompletedProcess(command, 0, stdout=b'{"status":"NotSigned"}')

    monkeypatch.setattr(subprocess, "run", query)
    assert ACCEPTANCE["read_signature"](target)["status"] == "NotSigned"
    assert os.environ["PSModulePath"] == "host-modules"


@pytest.mark.parametrize(
    "change",
    [
        {"status": "HashMismatch"},
        {"status": "UnknownError"},
        {"status": "NotTrusted"},
        {"thumbprint": "B" * 40},
        {"timestamp": False},
    ],
)
def test_signed_verification_checks_status_certificate_and_timestamp(change):
    report = ACCEPTANCE["signature_report"]
    record = {"status": "Valid", "thumbprint": "A" * 40, "timestamp": True}
    assert "一致" in report(record, "a" * 40)
    with pytest.raises(ValueError):
        report(record | change, "A" * 40)


@pytest.mark.parametrize("suffix", [".zip", ".svg"])
def test_existing_artifacts_are_not_overwritten_by_the_screenshot(tmp_path, suffix):
    target = tmp_path / ("saved" + suffix)
    target.write_bytes(b"preserve")
    with pytest.raises(ValueError, match="SVG"):
        ACCEPTANCE["verify"](tmp_path / "missing.zip", target)
    assert target.read_bytes() == b"preserve"
