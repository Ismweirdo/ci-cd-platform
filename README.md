# 个人 CI/CD 流水线中心

[AI 开发与审查手册](docs/AI开发与审查手册.md) · [独立会话提示词](review/prompts.md) · [审查接入脚本](New-Review.ps1)

项目仓库决定何时运行、测什么、发往哪里。这里维护运行环境、失败处理、产物上传和 Docker 发布步骤。公共仓库不保存业务代码、服务器凭据或项目的环境文件。

## 接入一个新项目

把 [examples](examples) 中对应的 YAML 复制到项目的 `.github/workflows/ci.yml`，调整目录和命令，推送功能分支并开 PR。在 Actions 展开 verify 查看日志。只在验证通过后合并。新建仓库不会自动接入。

```yaml
name: CI
on: [push, pull_request]
permissions:
  contents: read
jobs:
  verify:
    uses: Ismweirdo/ci-cd-platform/.github/workflows/python-ci.yml@v1
    with:
      command: python Projects/workflow.py --mode check
```

| 入口 | 默认执行 | 调整方式 |
| --- | --- | --- |
| [Python](.github/workflows/python-ci.yml) | Python 3.12，若存在 requirements.txt 则安装，运行 unittest discover | pytest 项目要安装 pytest 并改 command。默认发现零个测试会报错 |
| [Java](.github/workflows/java-ci.yml) | Temurin 21，优先 Maven Wrapper、Gradle Wrapper，最后 Maven verify | 指定 version 和 command |
| [前端](.github/workflows/frontend-ci.yml) | Node 22，npm ci，执行已有 test 和 build | 提交 package-lock.json，按需替换 install 和 command |
| [Docker](.github/workflows/docker-deploy.yml) | 构建镜像，默认不发布 | 先配置下述生产契约 |

语言工作流接受字符串 version、directory、install、command、artifact、artifact-name。命令在 directory 下用 Bash 执行。artifact 路径相对仓库根目录，保留 7 天，同次运行的名称不能重复。只上传明确的构建文件。命令只能写在受审查的配置中，不要插入 PR 标题等外部文本。测试任务仅有 contents: read，不传生产密钥。

## Docker 发布契约

从 [示例](examples/docker.yml) 开始，先在 PR 验证。服务目录为 backend 和 frontend，可用同名输入调整。单镜像传 backend 为项目目录，frontend 为空字符串。可用 smoke 指定项目内 Bash 脚本，接收服务名、镜像标签两个参数。默认不会推送。启用 publish 前先完成以下设置。

1. 在调用方建立 production 环境，只允许 main 分支，指定审批人。确认套餐支持审批。配置环境密钥 HOST_LINE（已独立验证的 known_hosts 单行，首列是主机名或 IP）和 DEPLOY_KEY（专用私钥）。不使用 secrets: inherit。
2. 在目标机为专用公钥设置 restrict 和固定命令。接收器必须严格校验 SSH_ORIGINAL_COMMAND 的 deploy、提交 SHA、两个镜像摘要，单镜像第二个摘要为短横线。标准输入仅提供短时只读包令牌，禁止记录。接收器由项目维护，需限制镜像命名空间，执行迁移前检查、互斥、健康检查和失败回滚。
3. 配置 user（默认 ubuntu）和 url（HTTPS，不带尾斜杠）。服务需提供 /revision.txt 返回完整提交号，以及 /health/ready 返回 status 为 ready 的 JSON。镜像自动加入 revision 标签和 REVISION 构建参数。项目需将参数写入版本文件。
4. 在受审查的调用文件中将 packages 权限从 read 改为 write 并开启 publish。只有 main 的 push 或手动运行会发布到 ghcr.io/小写仓库路径/backend 和 frontend，镜像按提交 SHA 打标签，实际部署固定摘要。审批前已推镜像。批准后检查 main 未过期，调用接收器并再次从公网验收。公网复查失败会报错，自动回滚由接收器负责。数据库变更独立审批。

## 版本管理

v1 和 v1.0.0 指向首版，已发布标签不移动。新功能用新标签，项目通过 PR 修改引用。生产部署建议锁定完整提交 SHA。不要把生产发布绑定到 main。平台自身在 PR 和推送时运行三种语言样例、Docker 构建和 actionlint。私有仓库可在允许使用公共 Actions 时调用；组织策略可能需要放行本仓库。

[GitHub 官方复用说明](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows)

## Windows 新项目接入

在平台仓库根目录用 PowerShell 运行下面的命令，替换项目路径。项目必须已经执行过 git init。加上 -WhatIf 可以预览。

```powershell
& '.\New-ProjectCI.ps1' -Template python -Project 'D:\path\to\repo'
```

模板名可选 python（标准库测试）、graduation（Projects/workflow.py）、java、frontend、docker（只构建）。脚本只创建 .github/workflows/ci.yml，不覆盖同名文件，不提交、不推送、不创建密钥。若现有流水线使用其他文件名，先检查触发事件是否重复。检查生成的命令、分支和依赖后，再在项目中提交 PR。

## 已验证的调用示例

- [知识库项目的组合工作流](https://github.com/Ismweirdo/Personal_knowledge_agent/blob/main/.github/workflows/production.yml) 并行验证 Python、PostgreSQL/Redis 和前端，全部通过后再构建两份镜像。生产部署保持关闭。
- [首次跨仓库 PR 验收记录](https://github.com/Ismweirdo/Personal_knowledge_agent/actions/runs/52985506366)。

## v1.1.0 的组合验收

Docker 入口新增可选输入 `stack-test` 和 `ready-checks`。旧标签 v1 和 v1.0.0 保持不动。要启用两项能力，在调用项目的 Docker 作业中采用以下配置。

```yaml
uses: Ismweirdo/ci-cd-platform/.github/workflows/docker-deploy.yml@v1.1.0
with:
  url: https://example.org
  stack-test: deploy/rehearse.sh
  ready-checks: database redis
  publish: false
```

平台在构建镜像的同一台临时运行器中执行调用方 Bash 脚本，传入 BACKEND_IMAGE、FRONTEND_IMAGE（单镜像时为空）和 GitHub 内置的 GITHUB_SHA。脚本限制为六分钟，失败即阻止后续推送。项目负责临时依赖、HTTP 断言及资源回收。无需访问生产密钥。发布开启后，平台在 SSH 命令成功后独立检查公网版本、ready 状态和指定依赖。项目接收器需在提交切换之前执行同等检查，外部复查失败仅标红任务。
