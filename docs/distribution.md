# Windows 免安装包与 GitHub 发布

[首页](../README.md) · [用户安装说明](guide.md#第一次使用) · [Python 包验收](pypi-release.md) · [最新版本](https://github.com/MrJiaTu/qiaoma_python/releases/latest)

## 构建 Windows x64 版

使用 Windows 10 / 11 x64 的完整 CPython 3.13、pip 和系统自带的 .NET Framework 4.x 编译器。以下示例以 PowerShell 和已激活的虚拟环境为准，使用新的输出目录。先联网准备依赖。生成 ZIP 和启动验收时使用本地文件，最终程序无需联网或另装 Python。

本节适用于敲码 v1.1.1。正式版和开发预览包均未签名。预览版的包名、说明和启动器产品版本带有 `.devN`，请分别存放。

```powershell
$out = "dist/preview"
$deps = "build/wheelhouse"
python -m pip install build twine
python -m build --outdir $out
$wheel = (Get-Item "$out/*.whl").FullName
$sdist = (Get-Item "$out/*.tar.gz").FullName
python -m twine check --strict $wheel $sdist
python -m pip download --only-binary=:all: --dest $deps $wheel "setuptools>=77.0.3" wheel
python tools/check_dist.py $out --wheelhouse $deps
python tools/build_windows.py --wheel $wheel --out $out --wheelhouse $deps
$archive = (Get-Item "$out/*-windows-x64.zip").FullName
python tools/test_windows.py $archive --screenshot "$out/windows-welcome.svg"
Get-FileHash -Algorithm SHA256 $archive, $wheel, $sdist, "$out/windows-welcome.svg"
```

任一步报错都应先处理再继续。`--wheelhouse` 会禁用包索引，所需依赖缺失时直接报告错误。使用已验收的 wheel 构建时可从 `tools/build_windows.py` 那一步开始。脚本拒绝覆盖同名 ZIP，再次构建请改用新目录。请只验收自己构建的可信文件。验收脚本会解压并执行程序。

- `Qiaoma.exe` 是带[项目图标](brand/qiaoma.svg)的控制台启动器。参数传给同目录下的 `runtime\python.exe`，判题也用这个解释器。请保留完整的 `Qiaoma` 文件夹。
- 构建脚本会从当前 CPython 安装复制运行文件和许可证，跳过开发机的第三方包，再单独安装 wheel 及其依赖。这个解释器专用于敲码，省去了 pip、Tk 等组件。会移除安装脚本、开发机的路径记录和启动配置。`versions.txt` 记录 CPython、依赖版本和输入 wheel 的 SHA-256。
- 验收时把同一 wheel 留在 ZIP 旁边。脚本核对其摘要，再逐个比对免安装版实际收录的敲码程序和课程文件。欢迎页请使用尚未创建的 SVG 文件名。重复验收时换一个截图路径，保留原件。
- 脚本会将压缩包解压到带空格的中文路径，在测试进程的搜索路径中排除系统 Python。先通过启动器检查默认工作区、自定义目录、环境自检、首题判题及重开后的答案与进度。再验证备份、只读预览、恢复到新目录、损坏进度回退以及保留原件。
- 最后用包内解释器运行新手引导、打开窄屏按键说明、直接续学，在 32×16 的做题界面创建备份、预览并确认恢复，导出欢迎页。检查包内能否加载 Windows 输入组件、使用简单边框、保留全角空格、撤销输入并用 Ctrl+O 查看按键。最后检查全部 293 份参考解答和场景结果。真实候选词另按[开发手册](development.md#中文输入与字体验收)实测。

## 验证下载

从 [v1.1.1 发布页](https://github.com/MrJiaTu/qiaoma_python/releases/tag/v1.1.1) 下载 Windows 免安装 ZIP 和 [SHA256SUMS.txt](https://github.com/MrJiaTu/qiaoma_python/releases/download/v1.1.1/SHA256SUMS.txt)。在下载目录打开 PowerShell，比较以下命令输出的 `Hash` 与校验文件中对应 ZIP 的值，忽略字母大小写。若不一致，请勿运行，重新下载并核对。当前程序未做代码签名。

```powershell
Get-FileHash .\qiaoma-1.1.1-windows-x64.zip -Algorithm SHA256
```

## Code signing policy

敲码正在申请 SignPath Foundation 的免费开源代码签名服务。当前尚未获得签名，以下分工适用于申请获批后的签名流程。

- [MrJiaTu](https://github.com/MrJiaTu) 负责提交代码、审查外部贡献及构建脚本，并逐次人工批准签名请求。签名前须核对源码版本、构建来源和待签名文件。仓库和签名服务均须使用多因素认证。
- 申请获批并启用签名后，已签名版本将注明 “Free code signing provided by [SignPath.io](https://signpath.io/), certificate by [SignPath Foundation](https://signpath.org/)”。

Qiaoma is applying for free code signing from SignPath Foundation. Current releases are unsigned. [MrJiaTu](https://github.com/MrJiaTu) is the author, reviewer and signing approver. Every signing request requires manual approval. Only the Qiaoma launcher built from this repository is in scope. See the [privacy policy](#隐私与本地执行) below.

**v1.1.1 的 `Qiaoma.exe` 未签名。** 目前请从上方的 GitHub 发布页下载并核对文件。若今后启用签名，签名范围仅包含本项目从 [C# 源码](../tools/windows/Qiaoma.cs) 构建的启动器，保留随附的 Python 和第三方运行库原件。签名后应验证签名与时间戳，重新打包和验收，再生成下载校验值。

验收脚本解压后，先用 Windows 自带的 [Get-AuthenticodeSignature](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.security/get-authenticodesignature?view=powershell-5.1) 只读检查启动器。开发包的 `NotSigned` 会明确显示为未签名。若无法读取签名状态或签名损坏，脚本会停止。检查不会发起签名申请。

未来取得签名后，从经审批的签名项目独立核对签名证书的 Windows 指纹。把 40 位十六进制指纹放在当前 PowerShell 会话的 `$expectedSigner` 变量中。以下命令要求 Windows 返回有效签名状态、签名者证书指纹一致且能读取时间戳证书。仍须人工核对发行者、时间戳和审批记录。

```powershell
python tools/test_windows.py $archive --screenshot "$out/signed-welcome.svg" --expected-signer $expectedSigner
```

### 隐私与本地执行

Windows 免安装版可以离线使用。敲码将练习、草稿和进度保存在本机，不会自动上传这些内容。源码版首次启动和用 pip 安装时需要联网获取依赖。判题在本机运行工作区中的 Python 代码，子进程可以读写文件和访问网络。请只运行可信代码。

### 卸载 Windows 免安装版

关闭敲码，备份整个学习目录。如果学习目录位于程序文件夹内，先将它移到别处，然后删除解压出的 `Qiaoma` 文件夹即可。默认学习目录 `%USERPROFILE%\.qiaoma` 可以保留，以便下次继续练习。移动过的目录请用 `-w` 指定新路径。

## 发布流程

以下步骤需要所有者确认。保留 `x.y.z.devN` 进行内部验收时请勿创建正式标签。

1. 更新 [项目元数据](../pyproject.toml)、[程序版本](../qiaoma/__init__.py)、[PyPI 简介](pypi.md) 和下载链接。先在本地运行测试和 [Python 包验收](pypi-release.md#在本地复核)。
2. 推送 `main` 后查看 [tests](../.github/workflows/tests.yml) 和 [packages](../.github/workflows/packages.yml)。前者运行跨平台测试，后者从 sdist 生成通用 wheel，验证两种安装方式，并在 Windows 用同一份 wheel 构建和验收免安装版。
3. 两个工作流都成功后，给这次提交打上 `v主版本.次版本.修订号` 标签并推送。[release draft](../.github/workflows/release.yml) 按标签所指的提交核对两个工作流，只下载该提交在 `main` 上通过验收的文件。若构建产物已过保留期，请先在原提交重新运行打包工作流。
4. 检查 GitHub Release 草稿的 ZIP、wheel、源码包、欢迎页和校验文件，填写变更与升级说明后发布。标签工作流只创建草稿，不会发布到 PyPI。
