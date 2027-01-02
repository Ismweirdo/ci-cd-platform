# 从需求到合并 · 个人 AI 开发与审查手册

## 第一次使用

两个职责分开配置。业务代码由开发者和编程助手实现，审查程序独立读取 PR 差异。维护者决定是否合并。你可以先不接模型，验证 PR 事件和评论链路。

1. 在 [DeepSeek 平台](https://platform.deepseek.com/api_keys) 创建审查专用 API Key。独立于线上应用，不复用业务密钥。API 按量计费，先核对[官方价格](https://api-docs.deepseek.com/zh-cn/quick_start/pricing)和可接受额度。
2. 打开调用仓库的 Settings → Environments → ai-review → Environment secrets → Add environment secret。名称为 `DEEPSEEK_API_KEY`，值只在 GitHub 密钥输入框中填写。每个项目独立配置。不要写进 YAML、PR 或聊天。
3. 默认模型为 `deepseek-flash`。需要更深入审查时可在该仓库 Settings → Secrets and variables → Actions → Variables 设置 `DEEPSEEK_MODEL` 为 `deepseek-v4-pro`。仅接受这两个值，模型不能修改接口地址。
4. 新建一个本人同仓库分支，改一个无敏感内容的 Python 或前端文件，开一个目标为 main 的非草稿 PR。等待 Review request 和 Independent PR review 结束。首次安装工作流时，需先将工作流合并到默认分支，之后的 PR 才能完整触发。
5. 确认机器人评论中的提交号对应 PR 最新提交，且明确出现模型名称。再次推送应更新同一条评论。若显示 AI 未运行，检查密钥所在仓库、环境名与补丁范围。要重试可在 Actions 重新运行 Review request。删除环境密钥可暂停付费推理。撤销泄漏密钥须到提供商控制台操作。

> 真实模型调用会将筛选后的文件名和差异片段发给 DeepSeek，模型意见会公开显示在公开 PR。过滤不保证识别所有秘密。含客户数据、私密文档或凭据的变更不能交给本流程。请在推送前检查暂存区。

## 每次开发如何配合

```mermaid
flowchart TD
    A[填写需求与验收样例] --> B[AI 给方案及文件范围]
    B --> C{人确认设计}
    C -->|需调整| B
    C -->|通过| D[新建分支并实现最小改动]
    D --> E[提交 PR]
    E --> F[CI 测试与安全扫描]
    E --> G[独立 AI 审查]
    F --> H[人工对照原始需求和证据]
    G --> H
    H -->|复现缺陷并补回归用例| D
    H -->|同意| I[合并 main 并复验]
    I --> J[生产发布保持独立审批]
```

**写需求**。复制 [需求模板](../templates/requirement.md)。例如“缓存不可用时存活接口仍返回 200，就绪接口必须返回 503，恢复后不重启后端也能回到 200”。写清不允许改的生产数据。

**做设计**。使用 [独立会话提示词](../review/prompts.md)。先确认接口、所有权、事务边界和故障恢复，要求 AI 列出修改文件。高风险变更先确认设计，再实现。

**开分支**。在目标仓库执行以下命令。先检查本地未提交修改，避免混入其他工作。

```powershell
git status --short
git switch main
git pull --ff-only
git switch -c feature/readiness
# 实现并本地运行测试后，仅暂存相关代码
git add -p
git diff --cached
git commit -m "test: verify readiness after cache recovery"
git push -u origin HEAD
gh pr create --base main --web
```

**处理评审**。按 [PR 模板](../templates/pull_request_template.md) 提供用例、证据与回滚方案。AI 只收到代码差异，需求是否满足必须由人对照原始需求确认。先复现每一项问题。真实缺陷对应回归用例和修复提交，误报给出代码或测试证据。更新原分支，观察同一条评论里的新 SHA。

**批准**。P0 涉及严重事故或数据损失，P1 是明确功能错误，建议暂停合并。P2 需判断边界影响，P3 是小问题。AI 建议没有强制审批权，CI 任务失败也不等同于配置了保护分支。合并前检查最新 SHA、未审文件、审批人、CI 结果和回滚方案。生产部署开关独立，本手册不打开生产发布。

## 为什么审查任务分两段

```mermaid
sequenceDiagram
    participant P as 业务 PR
    participant S as Review request
    participant R as 默认分支审查工作流
    participant G as GitHub API
    participant M as DeepSeek
    P->>S: opened / synchronize / ready_for_review
    S->>R: workflow_run completed
    R->>G: 校验作者、仓库、分支、最新 SHA
    G-->>R: 最多 100 个文件的补丁
    R->>R: 筛选、预算限制、定位新增行
    alt 有密钥且有可审代码
        R->>M: 一次 JSON 请求
        M-->>R: 严重性、文件编号、行号、影响、修复
        R->>R: 校验类型与行号
    else 未启用或无可审文件
        R->>R: 标记未运行
    end
    R->>G: 再核对 SHA，创建或更新同一条机器人评论
```

- [触发器](../templates/review-request.yml) 不领取仓库权限，不加载代码。仅处理仓库所有者本人发起并更新的同仓库非草稿 PR，目标为 main。其他协作者、机器人和外部 fork 默认跳过。
- [调用入口](../templates/pr-review.yml) 在项目默认分支直接绑定 ai-review 环境，运行固定提交的 [公共审查脚本](../review/review.py)。平台可在 Actions → Review configuration check 手动检查密钥是否可用，自检不会调用模型。它只检出平台内指定提交的 review 目录，不执行 PR 的脚本，不下载 PR 提供的构建产物。使用调用方 ai-review 环境和自动发放的 GITHUB_TOKEN，读内容、写 PR 评论，无需个人 GitHub Token。
- [审查实现](../review/review.py) 仅读取前 100 个文件记录，优先权限、迁移、部署等路径。最多 15 份补丁，文件名和补丁合计不超过 24,000 个字符。跳过敏感路径、疑似密钥、无 patch、纯删除及超长文件。GitHub 也可能截断补丁。候选范围不等于完整审查。README 和锁文件通常不送模型。
- [DeepSeek JSON 接口](https://api-docs.deepseek.com/zh-cn/guides/json_mode) 每次合格运行最多请求一次，输出上限 2,000 tokens，最多 6 条。每次推送或手动重跑都可能产生费用，字符数不是计费 token 数。使用草稿 PR 减少调用。没有月度硬限额。
- 模型无工具权限。返回位置必须对应实际新增行。无效 JSON、超时、编造行号等会标记失败。P0/P1 只发暂缓建议。没有模型的绿色任务只表示范围检查和评论流程成功。不要把机器人评论当作签字。
- 更换模型提供商须调整 infer()、端点及模型白名单，重新验证错误处理。修改审查引擎后先提交脚本，再将工作流 checkout 的 ref 更新到该提交，再提交工作流。最后更新调用者固定的工作流 SHA。保留这些提交的历史，避免 squash 后固定版本不可达。

## 用例与排障

| 观察到的结果 | 怎么处理 |
| --- | --- |
| 只有 Review request | 查看默认分支是否已安装第二段工作流，确认运行来自本人同仓库 PR |
| AI 未运行 | 核对 ai-review 环境密钥、是否只有文档、超限或疑似敏感文件 |
| 401 或 402 | 在提供商核对专用密钥状态、余额，切勿打印密钥 |
| 429、超时或无效 JSON | 暂停高频推送，人工补审后按需重跑 |
| 无明确缺陷 | 仍需看未覆盖文件、事务与恢复路径、权限和需求 |
| 审查内容过期 | 对照评论 SHA 和 PR HEAD，检查最新 Review request |
| 安全检查标红 | 在扫描结果确认受影响版本，单独更新锁文件并重跑，避免盲目强制升级 |

## 新项目接入

在平台目录执行下列命令。普通语言 CI 与审查可以单独安装。脚本只写入缺少的模板，不替你提交、设置环境、启用付费 API 或推送代码。

```powershell
.\New-ProjectCI.ps1 -Template python -Project 'D:\work\example' -WhatIf
.\New-Review.ps1 -Project 'D:\work\example' -WhatIf
```

预览后去掉 -WhatIf。新增项目先评估是否允许外部模型处理代码，再创建独立 ai-review 环境、限制为 main，并启用专用密钥。若已有工作流同名，需人工核对差异。私有项目默认不接入。

## 本地验证

```powershell
python -m unittest tests.test_review -v
```

[离线测试](../tests/test_review.py) 模拟模型返回、网络错误、评论更新、敏感内容、失效提交和错误行号，不产生推理费用。真实代码质量还要靠实际 PR 的命中情况评估。记录最近十次 PR 中的有效问题、误报、漏报和花费，再决定是否使用更高级模型。
