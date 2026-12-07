# 飞书权限清单

在飞书开放平台打开测试应用的 **开发配置 → 权限管理 → 批量导入/导出权限**，复制下面的完整 JSON。核对应用身份和用户身份，以及应用可用范围。

```json
{
  "scopes": {
    "tenant": [
      "im:message:send_as_bot",
      "im:message:readonly"
    ],
    "user": [
      "calendar:calendar:read",
      "calendar:calendar.event:read",
      "task:task:read",
      "task:task:write"
    ]
  }
}
```

| 用途 | 授权身份 |
| --- | --- |
| 机器人与本人测试账号私聊收发 | 应用身份 |
| 查看主日历与日程 | 用户身份 |
| 查看和创建测试待办 | 用户身份 |

[回到机器人配置指南](feishu-bot.md)
