# PyPI 可信发布

[GitHub Releases](https://github.com/MrJiaTu/qiaoma_python/releases) 提供已验收的安装包，使用方法见 [wheel 安装说明](pypi.md)。推送代码和创建标签都不会向 PyPI 或 TestPyPI 上传。只有维护者手动启动[发布工作流](../.github/workflows/publish-pypi.yml)并指定正式发布时才会上传。

发布页的 `qiaoma-1.1.1.tar.gz` 是供 pip 安装的 Python 源码分发包，随附独立的安装说明。也可直接安装 wheel。需要查看完整文档和离线图集时，请下载 [GitHub 源码 ZIP](https://github.com/MrJiaTu/qiaoma_python/archive/refs/tags/v1.1.1.zip)。Windows x64 学员可直接使用 [免安装版](guide.md#第一次使用)。

## 1.1.1 发布记录

[只校验](https://github.com/MrJiaTu/qiaoma_python/actions/runs/52292031020)与[正式上传](https://github.com/MrJiaTu/qiaoma_python/actions/runs/52292163082)均通过。[PyPI 1.1.1 发行文件](https://pypi.org/project/qiaoma/1.1.1/#files)与 [GitHub v1.1.1 附件](https://github.com/MrJiaTu/qiaoma_python/releases/tag/v1.1.1) 逐字节一致。安装与恢复结果见[交接记录](../HANDOFF.md#pypi-和下载复验)。

## 1.1.0 首发记录

[只校验](https://github.com/MrJiaTu/qiaoma_python/actions/runs/52103950735)通过后，[正式上传](https://github.com/MrJiaTu/qiaoma_python/actions/runs/52104025478)复核了相同附件并上传。[PyPI 上的两份文件](https://pypi.org/project/qiaoma/1.1.0/#files) 与 [GitHub 发布附件](https://github.com/MrJiaTu/qiaoma_python/releases/tag/v1.1.0) 逐字节一致，安装命令见[使用手册](guide.md#用-pip-或-uv-安装)。后续版本须重新固定已发布附件的摘要并取得发布确认。

## 在本地复核

本地构建用以下命令检查。手动上传流程只读取经过复核的 GitHub 正式版附件。每次新版本发布后，需核对打包提交与文件摘要，再更新工作流。它不会读取本地 `dist/` 文件。

在干净的源码目录和开发虚拟环境中操作。建议使用 Python 3.13。示例使用新的 `dist/python-preview/`，请保留旧构建。构建及安装依赖需要网络连接，离线验收可预先准备依赖目录。

```bash
python -m pip install build twine
python -m build --outdir dist/python-preview
python -m twine check --strict dist/python-preview/*
python tools/check_dist.py dist/python-preview
```

- `build` 先生成源码分发包，再用该包生成 wheel。Twine 检查两份文件的元数据和说明格式。若目录中还有 Windows 免安装包或校验文件，请只向 Twine 传入 `.whl` 与 `.tar.gz`。
- 验收脚本分别创建临时虚拟环境，安装两个包，检查依赖、版本、许可证及 293 套题目、判题脚本和解答。每次安装都会创建默认和自选两个工作区，在自选目录运行 `doctor`、完成第一题并更新课程。验收还会核对 wheel 与源码包中的课程和源码在统一换行后是否逐字节一致、测试夹具是否齐全、答案与通关记录是否保留、下一题的检查命令是否准确、备份预览能否读到通过记录、能否恢复到中文目录，以及默认工作区有无意外写入。脚本会运行包内代码，只用它检查可信构建。
- 可用 `python tools/check_dist.py dist/python-preview --wheelhouse build/wheelhouse` 离线验收。该目录应含目标系统的运行依赖和源码包构建依赖，示例见 [Windows 打包](distribution.md#构建-windows-x64-版)。
- 升级版本时同步更新 `pyproject.toml`、`qiaoma/__init__.py`、[PyPI 项目介绍](pypi.md)、首页和各份安装说明中的版本及下载链接。检查介绍中的图片、链接在仓库外也能打开。

## 首次配置

1. 维护者先在 PyPI 验证邮箱。如果登录后项目列表或 Publishing 跳转到双因素认证页面，按 [PyPI 的双因素认证说明](https://docs.pypi.org/your-account/two-factor-authentication/) 生成并妥善保存恢复码，在站内验证一枚，再绑定验证器或安全密钥。恢复码、二维码和密钥不要放入仓库、日志或聊天。完成后重新查看项目列表。公开索引中找不到项目也可能有名称保留或冲突。若项目已存在，须先核实所有权。
2. 在 GitHub 的 Settings → Environments 创建 `pypi` 环境，仅允许 `main` 分支部署。根据维护团队实际情况设置审核人。
3. 通过 PyPI 的 [Publishing 页面](https://pypi.org/manage/account/publishing/) 为新项目登记 GitHub 可信发布者。已有项目使用项目设置中的 Publishing 页面。[首次登记不会预留包名](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)。无需在仓库配置长期 PyPI 令牌。

| 字段 | 值 |
| --- | --- |
| PyPI Project Name | `qiaoma` |
| Owner | `MrJiaTu` |
| Repository name | `qiaoma_python` |
| Workflow name | `publish-pypi.yml` |
| Environment name | `pypi` |

## 从 v1.1.1 发布附件上传

本流程仅适用于 [v1.1.1](https://github.com/MrJiaTu/qiaoma_python/releases/tag/v1.1.1)。对应提交为 [39d024c](https://github.com/MrJiaTu/qiaoma_python/commit/39d024cdb97184a32c42f3885bc3c5ec9e231f88)。流程复用通过[跨平台测试](https://github.com/MrJiaTu/qiaoma_python/actions/runs/52291020850)和[打包验收](https://github.com/MrJiaTu/qiaoma_python/actions/runs/52291020717)的两份文件。发布机不执行包内代码。

1. 打开 [Actions 中的发布工作流](https://github.com/MrJiaTu/qiaoma_python/actions/workflows/publish-pypi.yml)，选择 Run workflow 和 `main`。保留默认值 `verify` 会下载 wheel 和源码分发包，核对固定的 SHA-256，跳过上传。成功的校验任务只说明附件符合预期。核对是否发布时应查看具体任务和 PyPI 上的发行文件。
2. 确认项目归属、版本号、可信发布者和校验结果后，再次手动运行，输入 `qiaoma==1.1.1` 进行**正式公开发布**。发布任务通过环境审核后，在独立运行器上重新下载并核对相同文件，再通过 PyPA 官方操作获取短期凭据并上传。只有该任务需要 `id-token: write`。
3. 在 PyPI 查看这两份文件及各自的 SHA-256，和工作流里的值比对。在新的虚拟环境中运行以下命令，验证通过后再更新用户安装说明。

```bash
python -m pip install --index-url https://pypi.org/simple --no-cache-dir qiaoma==1.1.1
qiaoma --version
qiaoma doctor
```

同名分发文件上传后不能替换。如果只有一份上传成功，先核实已上传文件的摘要和归属，再单独处理缺失的文件。后续版本需要重新审核来源、版本号、摘要及发布条件。详情见 [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/)。
