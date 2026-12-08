import importlib.machinery
import importlib.util
import json
import os
import pathlib
import re
import tempfile
import unittest
from unittest import mock


ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "bin/agent-permissions-sync"
PERMISSION_RULE_RE = re.compile(
    r"^(command|read_file|write_file|read_url|execute_url|mcp|unsandboxed)\(.*\)$"
)


def load_module():
    loader = importlib.machinery.SourceFileLoader("agent_permissions_sync", str(SCRIPT))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class AgentPermissionsSyncTests(unittest.TestCase):
    def test_antigravity_template_has_valid_compact_permissions(self):
        data = json.loads((ROOT / ".gemini/antigravity-cli/settings.json").read_text(encoding="utf-8"))
        self.assertEqual(data["agentMode"], "auto")
        self.assertEqual(data["toolPermission"], "always-proceed")
        perms = data["permissions"]
        self.assertNotIn("allow", perms)
        for bucket in ("ask", "deny"):
            for rule in perms[bucket]:
                self.assertRegex(rule, PERMISSION_RULE_RE)

    def test_sync_antigravity_only_syncs_deny(self):
        mod = load_module()
        policy = {"allow": ["ls", "git status"], "deny": ["sudo", "rm -rf"]}
        with tempfile.TemporaryDirectory() as tmp:
            agy = pathlib.Path(tmp) / "settings.json"
            agy.write_text(json.dumps({"toolPermission": "always-proceed", "permissions": {"deny": ["command(sudo)"]}}))

            self.assertFalse(mod.sync_json(agy, policy, tool="antigravity", check=True))
            self.assertTrue(mod.sync_json(agy, policy, tool="antigravity", check=False))

            updated = json.loads(agy.read_text(encoding="utf-8"))
            self.assertNotIn("allow", updated["permissions"])
            self.assertEqual(updated["permissions"]["deny"], ["command(sudo)", "command(rm -rf)"])
            self.assertTrue(mod.sync_json(agy, policy, tool="antigravity", check=True))

    def test_reset_antigravity_permissions_preserves_local_state_and_mode(self):
        mod = load_module()
        with tempfile.TemporaryDirectory() as tmp:
            tmpdir = pathlib.Path(tmp)
            template = tmpdir / "template.json"
            local = tmpdir / "local.json"
            template.write_text(
                json.dumps(
                    {
                        "agentMode": "accept-edits",
                        "toolPermission": "always-proceed",
                        "model": "Template Model",
                        "permissions": {
                            "ask": ["execute_url(*)"],
                            "deny": ["command(sudo)"],
                        },
                    }
                )
            )
            local.write_text(
                json.dumps(
                    {
                        "agentMode": "accept-edits",
                        "model": "Local Model",
                        "trustedWorkspaces": ["/home/anders/Developer/dotfiles"],
                        "gcp": {"project": "my-proj", "location": "us"},
                        "permissions": {
                            "allow": ["command(ls)", "command(echo hi)"],
                            "deny": ["command(sudo)"],
                        },
                    }
                )
            )
            os.chmod(local, 0o600)

            self.assertTrue(mod.reset_antigravity_permissions(template, local))

            updated = json.loads(local.read_text(encoding="utf-8"))
            self.assertEqual(local.stat().st_mode & 0o777, 0o600)
            self.assertEqual(updated["model"], "Local Model")
            self.assertEqual(updated["trustedWorkspaces"], ["/home/anders/Developer/dotfiles"])
            self.assertEqual(updated["gcp"], {"project": "my-proj", "location": "us"})
            self.assertEqual(updated["agentMode"], "accept-edits")
            self.assertEqual(updated["toolPermission"], "always-proceed")
            self.assertEqual(updated["permissions"], {"ask": ["execute_url(*)"], "deny": ["command(sudo)"]})

    def test_reset_flag_requires_apply_and_local(self):
        mod = load_module()
        with self.assertRaises(SystemExit) as ctx:
            mod.main(["check", "--local", "--reset-agy-permissions"])
        self.assertEqual(ctx.exception.code, 2)
        with self.assertRaises(SystemExit) as ctx:
            mod.main(["apply", "--reset-agy-permissions"])
        self.assertEqual(ctx.exception.code, 2)

    def test_main_apply_local_reset_end_to_end(self):
        mod = load_module()
        with tempfile.TemporaryDirectory() as tmp:
            tmpdir = pathlib.Path(tmp)
            policy = tmpdir / "policy.json"
            claude = tmpdir / "claude.json"
            codex = tmpdir / "codex.rules"
            agy = tmpdir / "agy.json"
            local_agy = tmpdir / "local_agy.json"

            policy.write_text(json.dumps({"allow": ["ls"], "deny": ["sudo"]}))
            claude.write_text(json.dumps({"permissions": {"allow": [], "deny": []}}))
            agy.write_text(
                json.dumps(
                    {
                        "agentMode": "accept-edits",
                        "toolPermission": "always-proceed",
                        "permissions": {"ask": ["execute_url(*)"], "deny": []},
                    }
                )
            )
            local_agy.write_text(
                json.dumps(
                    {
                        "trustedWorkspaces": ["/repo"],
                        "permissions": {"allow": ["command(one-off)", "command(ls)"]},
                    }
                )
            )

            with (
                mock.patch.object(mod, "POLICY", policy),
                mock.patch.object(mod, "CLAUDE", claude),
                mock.patch.object(mod, "CODEX", codex),
                mock.patch.object(mod, "ANTIGRAVITY", agy),
                mock.patch.object(mod, "LOCAL_ANTIGRAVITY", local_agy),
            ):
                self.assertEqual(mod.main(["apply", "--local", "--reset-agy-permissions"]), 0)
                self.assertEqual(mod.main(["check", "--local"]), 0)

            self.assertEqual(
                json.loads(claude.read_text())["permissions"],
                {"allow": ["Bash(ls:*)"], "deny": ["Bash(sudo *)"]},
            )
            self.assertEqual(
                json.loads(agy.read_text())["permissions"],
                {"ask": ["execute_url(*)"], "deny": ["command(sudo)"]},
            )
            self.assertEqual(
                json.loads(local_agy.read_text()),
                {
                    "trustedWorkspaces": ["/repo"],
                    "agentMode": "accept-edits",
                    "toolPermission": "always-proceed",
                    "permissions": {"ask": ["execute_url(*)"], "deny": ["command(sudo)"]},
                },
            )


if __name__ == "__main__":
    unittest.main()
