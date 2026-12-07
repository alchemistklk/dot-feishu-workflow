# Dot 飞书工作流

把飞书私聊里的跟进事项交给 ChatGPT Dot。它对照日历给出安排，你确认后再用飞书官方 CLI 建待办并回读链接。

## 复制到本机

准备 Node.js 22+、npm 和一个可以创建飞书测试应用的账号。首次配置时，把这一行粘到终端。飞书 CLI 会给出在浏览器创建应用的验证链接。

```sh
npx --yes --package=@larksuite/cli@1.0.99 lark-cli config init --new --name dot-feishu-workflow --brand feishu --lang zh
```

在浏览器完成后，继续按[飞书机器人配置指南](docs/feishu-bot.md)导入权限、设置可用范围、发布测试应用并完成用户授权。已经有同名测试 profile 时，直接从发布和授权步骤续跑。

**交给 Agent 配置**。把仓库链接和[可复制的 Agent 指令](docs/agent-setup.md)一起发给它。Agent 可以用 CLI 建应用并用 Computer Use 配置飞书后台。

## 验收这条流程

1. 读一天的主日历，和飞书客户端对照。
2. 让机器人给自己的测试账号发一条私信，然后在同一会话发「明天 17:00 前发一版最新项目进展」，读回这一条。
3. 给 Dot [这份工作说明](docs/dot-prompt.md)。先让它预览任务标题、来源和截止时间，确认后才写入飞书待办。回读任务链接，在飞书客户端核对。

这条试跑路径使用已连接的 Mac 和 ChatGPT 桌面端。全天值班、自动回复同事、结果回传属于后续方案。参见[验证记录](docs/verification.md)。

欢迎用匿名测试消息提 Issue 或 PR，分享你的租户配置差异或验收结果。
