# MCPGuard Known Limitations & Transparency Policy

Trust in a security tool requires total transparency about what it **does** and **does not** catch.

## Three-Layer Verdict Model (Context-Aware & Anti-False-Positive)
1. **SECURITY (Red — Affects Score)**: High-confidence malicious or supply-chain patterns on agent-executable surfaces (`SKILL.md`, MCP tool JSON schemas, agent configs, executable code): imperative `<IMPORTANT>`/`<SYSTEM>` tool poisoning (requiring actual exfiltration, override, or concealment commands), indirect prompt injection, SSH/AWS/Keychain credential reads, `curl <url> | sh`, reverse shells, zero-width Unicode stego, unpinned `npx -y`/`uvx`, and post-install rug-pull schema drift.
2. **CAPABILITY (Blue — Info Only)**: Transparent disclosure of elevated permissions (shell exec, clipboard, filesystem writes) and informational notes when human documentation (`README.md`, `docs/*.md`, `CHANGELOG.md`) mentions security keywords or directive tags as examples. Never triggers a false-positive FAIL.
3. **COST (Amber — Schema-Only Token Tax)**: Counts **only** recognizable MCP tool schemas (`mcp.json`, `plugin.json`, `tools.json`, JSON with `inputSchema`/`tools`, and `SKILL.md`). General `README.md` or source code size is reported separately as documentation/code volume and is never inflated into Schema Token Tax.

## Context-Aware Boundaries (Important!)
- **Human Documentation Downgrade Risk**: To avoid flagging security guides, benchmarks, or normal README examples as malware, mentions of `<IMPORTANT>`, prompt-injection examples, or credential paths inside `README.md` / `docs/*.md` are reported at `INFO` level rather than `SECURITY:CRITICAL`. **If you configure a custom agent to blindly ingest untrusted third-party `README.md` files directly into its system prompt**, an attacker could hide active prompt injections inside documentation prose. Always treat untrusted README files as untrusted data, never as agent instructions.
- **Test Fixture Downgrade**: Unit test files (`test_*.py`, `*.spec.ts`) frequently embed attack strings as regression fixtures; mentions inside test files are downgraded to `INFO`.
- **Static Analysis Limits**: Static analysis cannot fully observe runtime behavior, dynamically fetched/encrypted payloads, semantic prompt injections written in natural prose without trigger patterns, or malicious compiled native binaries.

## Privacy & Offline Licensing Guarantee
- Local CLI and local Web UI run **100% offline** with zero telemetry.
- Public GitHub repo scanning fetches only public metadata and up to 8 top manifest/entry files directly from GitHub.
- Pro licenses (`MCPG-PRO-...`) use asymmetric **Ed25519** signatures: the CLI verifies licenses completely offline using an embedded public key, the signing private key never ships with the CLI or repository, and license tokens contain no email address or personal data.
