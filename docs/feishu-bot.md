# 配置你的飞书机器人

用一个独立的飞书企业自建应用试跑。示例应用名为「Dot 飞书助手」，本地 profile 固定为 `dot-feishu-workflow`。公司飞书请选获准的测试租户或可用范围。参与者只选你自己。

## 从本地 CLI 开始

在项目目录运行 `./setup.sh`。它安装锁定的飞书 CLI，并通过官方 `config init --new` 引导创建应用。浏览器显示确认页后，用目标飞书身份完成。记下应用名称，在 [飞书开发者后台](https://open.feishu.cn/app) 打开刚建的应用。

如果租户关闭了快捷创建，请在开发者后台点 **创建企业自建应用**，名称填「Dot 飞书助手」，描述填「个人日历和待办试跑」。完成下文的后台配置后，使用 `./setup.sh --manual`。在 **凭证与基础信息** 复制应用 App ID，App Secret 只在你自己的终端隐藏输入。CLI 使用标准输入接收 Secret，并负责凭据存储。

## 在飞书后台配置

![配置图。CLI 或 CMU 建应用，然后添加机器人、导入权限、设置可用范围、提交版本并验收。](images/bot-setup-neutral.png)

1. 核对目标租户和应用。点 **添加应用能力 → 机器人**。已有机器人能力时直接查看详情。
2. 到 **开发配置 → 权限管理 → 批量导入/导出权限**，复制本仓库 [permissions.json](permissions.json) 的完整内容，点 **下一步**，核对新增权限并保存。界面缺少批量入口时，逐个搜索下表的 scope，并核对身份一栏。
3. 到 **应用发布 → 版本管理与发布 → 创建版本**。首版可填 `1.0.0`，更新说明写「个人日程和待办试跑」。在 **可用范围** 选「部分成员」或租户对应选项，只加自己的测试账号。保存后预览权限和可用范围，提交 **申请线上发布**。
4. 等状态显示 **已发布**。租户要求管理员审核时，等该版本通过审核再继续。之后回到 `setup.sh`，按回车，用同一个飞书账号授权。配置或权限有改动时，回到发布页面创建更高版本。
5. 在飞书客户端找到该应用的机器人，打开私聊。回到终端运行下面的验收命令。

| 用途 | 飞书授权身份 | Scope |
| --- | --- | --- |
| 给本人发送测试消息 | 应用身份 | `im:message:send_as_bot` |
| 读这个机器人和本人的私聊历史 | 应用身份 | `im:message:readonly` |
| 读取主日历及日程 | 用户身份 | `calendar:calendar:read`、`calendar:calendar.event:read` |
| 查自己的待办并写入一条任务 | 用户身份 | `task:task:read`、`task:task:write` |

包内的收件箱轮询一个绑定的私聊。**事件与回调** 页面可直接跳过。后台应用的机器人权限和用户 OAuth 批准各自有独立状态。

[飞书 CLI 官方引导](https://github.com/larksuite/cli/blob/main/README.zh.md) · [开启机器人能力](https://open.feishu.cn/document/historical-version/quickly-develop-interactive-cards/step-one-create-and-configure-the-application?lang=zh-CN) · [自建应用发布与审核](https://open.feishu.cn/document/best-practices/intro-to-custom-app-review?lang=zh-CN) · [飞书会话历史 API](https://open.feishu.cn/document/uAjLw4CM/ukTMukTMukTM/reference/im-v1/message/list)

## 验收

```sh
python3 workflow.py setup --stage verify
python3 workflow.py agenda
python3 workflow.py bot-ping
python3 workflow.py bot-ping --apply
```

确认飞书私聊里收到测试消息，然后在同一个私聊里发「演示：明天 17:00 前发一版最新项目进展」。运行 `python3 workflow.py inbox`。在 JSON 里核对你发的文字和 `om_…` 消息 ID。若 `has_more` 为 `true`，该次读取已达到 50 条上限。

- **搜不到机器人或 230013**。检查应用是否已发布、可用范围是否包含当前登录人、飞书客户端账号是否同租户。先由本人打开一次机器人私聊。
- **缺权限**。核对缺的是应用权限还是用户权限，检查最新版本状态。用户授权追加权限可运行 `python3 workflow.py setup --stage authorize`。
- **已连接但读不到测试消息**。先检查 `bot-ping` 绑定的是哪一个测试私聊，再发送新的纯文字消息，然后重新运行 `inbox`。
- **恢复操作**。本项目使用单独命名的 CLI profile。各阶段可以续跑，脚本会复用同名应用。需要取消本机收件绑定时，删除项目下的 `.local/inbox.json`，下次用 `bot-ping --apply` 重绑自己的私聊。
