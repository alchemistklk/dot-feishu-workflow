# 配置你的飞书机器人

用独立的飞书企业自建应用试跑。示例名为「Dot 飞书助手」，CLI profile 名为 `dot-feishu-workflow`。测试应用的可用范围选你自己的飞书账号。

## CLI 启动

第一次运行这一行。飞书 CLI 会给出浏览器确认链接，用要测试的飞书账号完成创建。

```sh
npx --yes --package=@larksuite/cli@1.0.99 lark-cli config init --new --name dot-feishu-workflow --brand feishu --lang zh
```

如果租户关闭了快捷创建，到[飞书开发者后台](https://open.feishu.cn/app)选择 **创建企业自建应用**。应用名可以填「Dot 飞书助手」，说明填「个人日历和待办试跑」。回到终端运行下面的命令，选择绑定已有应用。App Secret 由用户自己在 CLI 的凭证界面输入。

```sh
npx --yes --package=@larksuite/cli@1.0.99 lark-cli config init --name dot-feishu-workflow
```

## 飞书后台配置

1. 打开刚建的应用，核对租户。进入 **添加应用能力 → 机器人**，确认机器人能力已添加。
2. 打开 **开发配置 → 权限管理 → 批量导入/导出权限**，粘贴[权限清单](permissions.md)里的 JSON。如果没有批量入口，按清单里的权限名搜索并逐项开通。
3. 打开 **应用发布 → 版本管理与发布 → 创建版本**。首版可填 `1.0.0`，说明可填「个人日历和待办试跑」。在可用范围只选自己的测试账号。
4. 核对范围和权限，保存并申请发布。租户要求审核时，等状态显示 **已发布** 后再继续。

[飞书 CLI 官方引导](https://github.com/larksuite/cli/blob/main/README.zh.md) · [自建应用发布与审核](https://open.feishu.cn/document/best-practices/intro-to-custom-app-review?lang=zh-CN)

## 授权和验收

先在同一个终端里定义一个命令别名，再授权日历和任务。OAuth 页面使用同一个测试账号。

```sh
feishu() {
  npx --yes --package=@larksuite/cli@1.0.99 lark-cli --profile dot-feishu-workflow "$@"
}

feishu auth login --scope 'calendar:calendar:read calendar:calendar.event:read task:task:read task:task:write'
feishu calendar +agenda --as user
feishu whoami --as user
```

把 `whoami` 返回的本人 `onBehalfOf.openId` 填进下面变量。先预演并核对收件人，确认后去掉末尾的 `--dry-run` 运行一次。看到私信后，复制发送结果里的 `chat_id`。

```sh
FEISHU_TEST_OWNER='ou_替换为本人'
feishu im +messages-send --as bot --user-id "$FEISHU_TEST_OWNER" \
  --text 'Dot 飞书助手的测试私信' --dry-run
```

在同一个机器人私聊里回复「明天 17:00 前发一版最新项目进展」。然后读回测试私聊。下面的 `oc_…` 只填刚才返回的测试会话。

```sh
FEISHU_TEST_CHAT='oc_替换为测试会话'
feishu api GET /open-apis/im/v1/messages --as bot \
  --params "{\"container_id_type\":\"chat\",\"container_id\":\"$FEISHU_TEST_CHAT\",\"page_size\":10}"
```

最后预演写待办。把来源 ID、截止日期和时区换成你的测试值。只有确认这条任务后才去掉 `--dry-run`。重试同一条任务时保留同一个幂等键。创建返回 `guid` 后，用最后一条命令回读任务。

```sh
feishu task +create --as user --assignee "$FEISHU_TEST_OWNER" \
  --summary '整理并发送项目进展' --due '2027-01-08T17:00:00+08:00' \
  --description '来源消息 om_替换为测试消息' \
  --idempotency-key '16b51b5a-fc87-44b9-aa16-94cc132ab1bb' --dry-run

feishu task tasks get --as user --task-guid '替换为创建结果中的 guid'
```

找不到机器人或遇到 `230013` 时，先检查发布状态、可用范围和飞书当前登录账号。权限缺失时，核对最新版本的应用身份权限及用户 OAuth 权限。

[飞书会话历史 API](https://open.feishu.cn/document/uAjLw4CM/ukTMukTMukTM/reference/im-v1/message/list) · [飞书任务创建与去重](https://github.com/larksuite/cli/blob/main/skills/lark-task/references/lark-task-create.md)
