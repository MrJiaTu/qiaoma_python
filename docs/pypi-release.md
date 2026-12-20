# PyPI 可信发布

[GitHub Releases](https://github.com/MrJiaTu/qiaoma_python/releases) 提供已验收的安装包，使用方法见 [wheel 安装说明](pypi.md)。推送代码和创建标签都不会向 PyPI 或 TestPyPI 上传。只有维护者手动启动[发布工作流](../.github/workflows/publish-pypi.yml)并指定正式发布时才会上传。

发布页的 `qiaoma-1.0.2.tar.gz` 是供 pip 安装的 Python 源码分发包，随附独立的安装说明。也可直接安装 wheel。需要查看完整文档和离线图集时，请下载 [GitHub 源码 ZIP](https://github.com/MrJiaTu/qiaoma_python/archive/refs/tags/v1.0.2.zip)。Windows x64 学员可直接使用 [免安装版](guide.md#第一次使用)。

## 在本地复核

在干净的源码目录和开发虚拟环境中操作。建议使用 Python 3.13，确保 `dist/` 为空。构建及安装依赖需要网络连接。

```bash
python -m pip install build twine
python -m build --outdir dist
python -m twine check --strict dist/*
python tools/check_dist.py dist
```

- `build` 先生成源码分发包，再用该包生成 wheel。Twine 检查两份文件的元数据和说明格式。若目录中还有 Windows 免安装包或校验文件，请只向 Twine 传入 `.whl` 与 `.tar.gz`。
- 验收脚本分别创建临时虚拟环境，安装两个包，检查依赖、版本、许可证及 293 套题目、判题脚本和解答。每次安装都会创建默认和自选两个工作区，在自选目录运行 `doctor`、完成第一题并更新课程。验收还会核对答案和通关记录、下一题的检查命令，以及默认工作区有无意外写入。脚本会运行包内代码，只用它检查可信构建。
- 升级版本时同步更新 `pyproject.toml`、`qiaoma/__init__.py`、[PyPI 项目介绍](pypi.md)、首页和各份安装说明中的版本及下载链接。检查介绍中的图片、链接在仓库外也能打开。

## 首次配置

1. 维护者在 PyPI 验证邮箱并启用双因素认证。公开索引中找不到项目也可能有名称保留或冲突。若项目已存在，须先核实所有权。
2. 在 GitHub 的 Settings → Environments 创建 `pypi` 环境，仅允许 `main` 分支部署。根据维护团队实际情况设置审核人。
3. 通过 PyPI 的 [Publishing 页面](https://pypi.org/manage/account/publishing/) 为新项目登记 GitHub 可信发布者。已有项目使用项目设置中的 Publishing 页面。首次登记不会预留包名。无需在仓库配置长期 PyPI 令牌。

| 字段 | 值 |
| --- | --- |
| PyPI Project Name | `qiaoma` |
| Owner | `MrJiaTu` |
| Repository name | `qiaoma_python` |
| Workflow name | `publish-pypi.yml` |
| Environment name | `pypi` |

## 从 v1.0.2 发布附件上传

本流程仅适用于 [v1.0.2](https://github.com/MrJiaTu/qiaoma_python/releases/tag/v1.0.2)。它复用通过[跨平台测试](https://github.com/MrJiaTu/qiaoma_python/actions/runs/50580258589)和[打包验收](https://github.com/MrJiaTu/qiaoma_python/actions/runs/50580258541)的两份文件。发布机不执行包内代码。

1. 打开 [Actions 中的发布工作流](https://github.com/MrJiaTu/qiaoma_python/actions/workflows/publish-pypi.yml)，选择 Run workflow 和 `main`。保留默认值 `verify` 会下载 wheel 和源码分发包，核对固定的 SHA-256，跳过上传。
2. 确认项目归属、版本号、可信发布者和校验结果后，再次手动运行，输入 `qiaoma==1.0.2` 进行**正式公开发布**。发布任务通过环境审核后，在独立运行器上重新下载并核对相同文件，再通过 PyPA 官方操作获取短期凭据并上传。只有该任务需要 `id-token: write`。
3. 在 PyPI 查看这两份文件及各自的 SHA-256，和工作流里的值比对。在新的虚拟环境中运行以下命令，验证通过后再更新用户安装说明。

```bash
python -m pip install --index-url https://pypi.org/simple --no-cache-dir qiaoma==1.0.2
qiaoma --version
qiaoma doctor
```

同名分发文件上传后不能替换。如果只有一份上传成功，先核实已上传文件的摘要和归属，再单独处理缺失的文件。后续版本需要重新审核来源、版本号、摘要及发布条件。详情见 [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/)。
