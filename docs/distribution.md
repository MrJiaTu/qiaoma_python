# Windows 免安装包与 GitHub 发布

[首页](../README.md) · [用户安装说明](guide.md#第一次使用) · [Python 包验收](pypi-release.md) · [最新版本](https://github.com/MrJiaTu/qiaoma_python/releases/latest)

## 构建 Windows x64 版

使用 Windows 10 / 11 x64 的完整 CPython 3.13、pip 和系统自带的 .NET Framework 4.x 编译器。在干净的源码目录中用 PowerShell 执行以下步骤。构建时需要联网获取依赖，最终压缩包可离线运行。

```powershell
python -m pip install build
python -m build --outdir dist
$wheel = (Get-Item dist/*.whl).FullName
python tools/build_windows.py --wheel $wheel --out dist
$archive = (Get-Item dist/*-windows-x64.zip).FullName
python tools/test_windows.py $archive --screenshot dist/windows-welcome.svg
```

请只验收自己构建的可信文件。验收脚本会解压并执行程序。

- `Qiaoma.exe` 是带[项目图标](brand/qiaoma.svg)的控制台启动器。参数传给同目录下的 `runtime\python.exe`，判题也用这个解释器。请保留完整的 `Qiaoma` 文件夹。
- 构建脚本会从当前 CPython 安装复制运行文件和许可证，跳过开发机的第三方包，再单独安装 wheel 及其依赖。这个解释器专用于敲码，省去了 pip、Tk 等组件。
- 验收会将压缩包解压到带空格的中文路径，在测试进程的搜索路径中排除系统 Python。自动化测试先通过启动器检查默认工作区、自定义目录、环境自检、首题判题及重开后的答案与进度，再用包内解释器运行新手引导、导出欢迎页并检查全部 293 份参考解答。

## 验证下载

从 [v1.0.2 发布页](https://github.com/MrJiaTu/qiaoma_python/releases/tag/v1.0.2) 下载 Windows 免安装 ZIP 和 [SHA256SUMS.txt](https://github.com/MrJiaTu/qiaoma_python/releases/download/v1.0.2/SHA256SUMS.txt)。在下载目录打开 PowerShell，比较以下命令输出的 `Hash` 与校验文件中对应 ZIP 的值，忽略字母大小写。若不一致，请勿运行，重新下载并核对。当前程序未做代码签名。

```powershell
Get-FileHash .\qiaoma-1.0.2-windows-x64.zip -Algorithm SHA256
```

## 发布流程

1. 更新 [项目元数据](../pyproject.toml)、[程序版本](../qiaoma/__init__.py)、[PyPI 简介](pypi.md) 和下载链接。先在本地运行测试和 [Python 包验收](pypi-release.md#在本地复核)。
2. 推送 `main` 后查看 [tests](../.github/workflows/tests.yml) 和 [packages](../.github/workflows/packages.yml)。前者运行跨平台测试，后者从 sdist 生成通用 wheel，验证两种安装方式，并在 Windows 用同一份 wheel 构建和验收免安装版。
3. 两个工作流都成功后，给这次提交打上 `v主版本.次版本.修订号` 标签并推送。[release draft](../.github/workflows/release.yml) 按标签所指的提交核对两个工作流，只下载该提交在 `main` 上通过验收的文件。若构建产物已过保留期，请先在原提交重新运行打包工作流。
4. 检查 GitHub Release 草稿的 ZIP、wheel、源码包、欢迎页和校验文件，填写变更与升级说明后发布。标签工作流只创建草稿，不会发布到 PyPI。
