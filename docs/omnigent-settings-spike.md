# Omnigent settings consolidation spike

Tested on peach01 with Omnigent 0.23.0 (2026-11-22) using `uv run --no-project --with omnigent`. This was an isolated local server test; it did not start an agent or change the existing Claude, Codex, or Antigravity sessions.

## Result

Omnigent can add a common policy layer to sessions launched *through Omnigent*. It does not replace the native CLIs' settings for sessions launched directly in Rex. Keep `.ai/agent-command-policy.json` and `bin/agent-permissions-sync` as the source for the current native permission rules. Use Omnigent when its shared session controls, policy evaluation, and collaboration features are wanted.

The local server accepted this policy and returned it as an enabled config policy from `GET /v1/policies`:

```yaml
policies:
  shell_blast_radius:
    type: function
    function:
      path: omnigent.policies.builtins.orchestration.blast_radius
      arguments:
        gate_pushes: true
        risky_action: ASK
```

The server's `/health` returned HTTP 200. This validates policy configuration and server startup, not policy behavior inside a running harness.

## Fit with the current setup

| Setting | Current source | Omnigent behavior |
| --- | --- | --- |
| Routine shell allow/deny | `.ai/agent-command-policy.json` generates native CLI rules | A shared policy can evaluate tool calls in Omnigent sessions; it cannot change direct Rex/CLI sessions. The built-in `blast_radius` is a broader safety gate, not an exact import of our command prefixes. |
| Antigravity model | `.gemini/antigravity-cli/settings.json` | Native `omni agy` accepts `--model` per session. Existing sessions retain their model. |
| Antigravity OAuth | Native `agy` login | `omni agy` can detect the existing Linux OAuth token if no Gemini API key/provider overrides it. |
| Antigravity MCP | `~/.gemini/config/mcp_config.json` | Native `omni agy` copies its MCP servers into an isolated per-session config at launch/resume. |
| Skills and instructions | Repo-backed links and `AGENTS.md` | Native CLI discovery remains relevant; Omnigent does not make the existing dotfiles links obsolete. |

The native Antigravity integration is community-supported. The direct Antigravity SDK integration is separate and needs its own API-key/Vertex setup; the existing enterprise OAuth path applies to `omni agy`.

## Next test if we adopt it

Launch fresh `omni codex`, `omni claude`, and `omni agy` sessions in a scratch repository, attach the same policy, and compare an allowed read, a routine edit, a risky push, and a denied destructive command. Verify that native CLI permission prompts and Omnigent prompts do not duplicate each other. Do not migrate the current Rex sessions until that behavior is observed.

References: [Omnigent harness configuration](https://omnigent.ai/docs/build/harnesses/configuration), [supported harnesses](https://omnigent.ai/docs/build/harnesses/supported), [contextual policies](https://omnigent.ai/docs/policies/overview), [built-in policies](https://omnigent.ai/docs/policies/builtin).
