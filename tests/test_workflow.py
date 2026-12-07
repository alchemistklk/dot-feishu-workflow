import json
import tempfile
import unittest
from argparse import Namespace
from datetime import date, datetime
from pathlib import Path
from unittest import mock

import workflow


OWNER = {"app_id": "cli_demo", "user_id": "ou_demo"}
IDENTITY = {
    "brand": "feishu",
    "appId": OWNER["app_id"],
    "onBehalfOf": {"openId": OWNER["user_id"]},
}


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.binding = Path(temporary.name) / "private" / "inbox.json"
        binding = mock.patch.object(workflow, "BINDING", self.binding)
        binding.start()
        self.addCleanup(binding.stop)

    def test_agenda_sets_full_local_day_and_projects_fields(self):
        response = {"ok": True, "data": [{"summary": "Review", "attendees": ["hidden"]}]}
        with mock.patch.object(workflow, "run_cli", return_value=response) as cli:
            result = workflow.agenda(Namespace(date=date(2026, 12, 8), timezone="Asia/Shanghai"))
        cli.assert_called_once_with(
            "calendar", "+agenda", "--as", "user", "--start",
            "2026-12-08T00:00:00+08:00", "--end", "2026-12-09T00:00:00+08:00",
        )
        self.assertEqual(result["events"], [{"summary": "Review"}])

    def test_bot_setup_binds_only_signed_in_user(self):
        response = {"ok": True, "data": {"chat_id": "oc_demo", "message_id": "om_ping"}}
        with mock.patch.object(workflow, "run_cli", side_effect=[IDENTITY, response]) as cli:
            self.assertTrue(workflow.bot_ping(Namespace(apply=True))["bound"])
        arguments = cli.call_args.args
        self.assertEqual(arguments[:6], ("im", "+messages-send", "--as", "bot", "--user-id", "ou_demo"))
        self.assertEqual(json.loads(self.binding.read_text()), {**OWNER, "chat_id": "oc_demo"})

    def test_inbox_returns_only_self_authored_text_from_bound_dm(self):
        self.binding.parent.mkdir()
        self.binding.write_text(json.dumps({**OWNER, "chat_id": "oc_demo"}))

        def item(message_id, sender, kind="text", deleted=False):
            return {
                "message_id": message_id, "msg_type": kind, "deleted": deleted,
                "sender": {"id": sender, "sender_type": "user"},
                "body": {"content": json.dumps({"text": "Follow up"})},
            }

        response = {"ok": True, "data": {
            "items": [
                item("om_valid", "ou_demo"), item("om_other", "ou_other"),
                item("om_media", "ou_demo", "image"), item("om_recalled", "ou_demo", deleted=True),
            ],
            "has_more": True,
        }}
        with mock.patch.object(workflow, "run_cli", side_effect=[IDENTITY, response]) as cli:
            result = workflow.inbox(None)
        self.assertEqual(json.loads(cli.call_args.args[-1])["container_id"], "oc_demo")
        self.assertEqual(result, {"messages": [{"message_id": "om_valid", "text": "Follow up"}],
                                  "has_more": True})

    def test_inbox_rejects_a_binding_for_another_user(self):
        self.binding.parent.mkdir()
        self.binding.write_text(json.dumps({**OWNER, "chat_id": "oc_other", "user_id": "ou_other"}))
        with mock.patch.object(workflow, "run_cli", return_value=IDENTITY) as cli:
            with self.assertRaises(workflow.WorkflowError):
                workflow.inbox(None)
        cli.assert_called_once_with("whoami", "--as", "user")

    def task_args(self, **values):
        return Namespace(**{
            "summary": "Check refund failure", "source_id": "om_example", "item": 1,
            "source_url": "https://applink.feishu.cn/client/example",
            "due": datetime.fromisoformat("2026-12-08T17:00:00+08:00"),
            "apply": False,
            **values,
        })

    def test_task_preview_makes_no_cli_request(self):
        with mock.patch.object(workflow, "run_cli") as cli:
            result = workflow.task(self.task_args())
        self.assertIn("om_example", result["preview"]["description"])
        cli.assert_not_called()

    def test_task_uses_stable_retry_key_and_returns_verified_response(self):
        created = {"ok": True, "data": {"guid": "synthetic-guid"}}
        record = {"summary": "Check refund failure", "url": "https://applink.feishu.cn/task/demo"}
        fetched = {"ok": True, "data": {"task": record}}
        with mock.patch.object(workflow, "run_cli", side_effect=[IDENTITY, created, fetched] * 2) as cli:
            self.assertEqual(workflow.task(self.task_args(apply=True))["url"], record["url"])
            workflow.task(self.task_args(apply=True))
        first_creation = cli.call_args_list[1].args
        second_creation = cli.call_args_list[4].args
        self.assertEqual(first_creation, second_creation)
        self.assertIn("ou_demo", first_creation)
        self.assertEqual(cli.call_args.args, ("task", "tasks", "get", "--as", "user",
                                             "--task-guid", "synthetic-guid"))

    def test_bot_preview_does_not_resolve_account_or_send(self):
        with mock.patch.object(workflow, "run_cli") as cli:
            self.assertIn("preview", workflow.bot_ping(Namespace(apply=False)))
        cli.assert_not_called()
        self.assertFalse(self.binding.exists())

    def test_console_manifest_matches_user_auth_scopes(self):
        manifest = json.loads((workflow.ROOT / "docs" / "permissions.json").read_text())
        self.assertEqual(set(manifest["scopes"]["user"]), set(workflow.USER_SCOPES.split()))


if __name__ == "__main__":
    unittest.main()
