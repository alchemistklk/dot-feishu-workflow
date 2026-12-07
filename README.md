# Dot 飞书工作流

用 ChatGPT Dot 和飞书官方 CLI，把一条私人收件箱里的文字变成可追踪的飞书任务。Dot 读主日历、建议安排。你确认后，任务写进飞书并返回链接。

![项目进展示例。飞书私聊和当天日历交给 Dot，确认后创建待办。](docs/images/workflow-neutral.png)

## 复制到本机

需要 Git、Node.js 22+、Python 3.9+、可以在飞书开放平台创建或使用测试应用的账号。由 ChatGPT Dot 驱动时，请在运行脚本的 Mac 上连接 Dot 并保持 ChatGPT 桌面端在线。

把下面一行粘到终端，启动配置。

```sh
git clone https://github.com/alchemistklk/dot-feishu-workflow.git && cd dot-feishu-workflow && ./setup.sh
```

安装脚本使用仓库内的 CLI 依赖，创建名为 `dot-feishu-workflow` 的独立 profile，按阶段引导浏览器建应用和用户授权。[飞书机器人后台配置](docs/feishu-bot.md)给出机器人能力、权限导入、可用范围和发布步骤。[交给 Agent 执行](docs/agent-setup.md)提供 CLI 分段命令和 CMU 浏览器操作清单。

## 跑一遍

```sh
python3 workflow.py agenda
python3 workflow.py bot-ping --apply
python3 workflow.py inbox
python3 workflow.py tasks
```

在运行 `inbox` 前，先在飞书里给自己的机器人发一条测试文字。它从最近 24 小时内的私聊里取最新一页，保留本人发的文字。把实际的消息 ID 和截止时间填到下面。示例命令只生成预览，确认后同一条命令加 `--apply` 才会创建任务并回读。

```sh
python3 workflow.py task --source-id om_REPLACE123 \
  --summary '整理并发送项目进展' --due '2027-01-08T17:00:00+08:00'
```

从原群消息复制过来的链接可以附在 `--source-url`。一条消息有多个明确事项时使用 `--item 1`、`--item 2`，并在重试时使用原编号。通过同一个消息 ID 和事项编号生成飞书支持的幂等键。

把 [Dot 工作说明](docs/dot-prompt.md)交给已连接本机的 Dot。一次跑通之后再设置定时简报。这个版本的日历权限是读取，写入目标是自己的飞书任务。

## 一起改

欢迎用测试数据提交 Issue 或 PR。尤其欢迎记录以下场景的可复现结果：

- 不同租户的机器人审批和权限导入页面。
- 任务创建、重复消息重试、任务完成后复查。
- 本地电脑重连后恢复、时区差异、首个定时任务的实际运行。

公开日志请移除 App ID、用户 ID、私聊内容和真实工作链接。参见[本地验证状态](docs/verification.md)。
