# MCPGuard Known Limitations & Transparency Policy

Trust in a security tool requires total transparency about what it **does** and **does not** catch.

## Three-Layer Verdict Model (Anti-False-Positive)
1. **SECURITY (Red — Affects Score)**: High-confidence malicious or supply-chain patterns (indirect prompt injection, `<IMPORTANT>` tool poisoning, SSH/AWS/Keychain credential reads, `curl | sh`, reverse shells, zero-width Unicode stego, unpinned `npx -y`, post-install rug-pull schema drift).
2. **CAPABILITY (Blue — Info Only)**: Transparent disclosure of elevated permissions (shell exec, clipboard, filesystem writes). Legitimate dev tools often need these and are **never falsely marked FAIL** for declaring them.
3. **COST (Amber — Token Tax)**: Context-window footprint of tool schemas and Skill docs.

## What Static Analysis Cannot Catch Alone
- Heavily encrypted / multi-stage runtime payloads fetched dynamically from clean-looking domains at execution time.
- Semantic prompt injections written in natural conversational prose without trigger keywords or invisible Unicode.
- Malicious compiled native binaries inside bundled dependencies.

## Privacy & Offline Licensing Guarantee
- Local CLI and local Web UI run **100% offline** with zero telemetry.
- Public GitHub repo scanning fetches only public metadata and up to 8 top manifest/entry files directly from GitHub.
- Pro licenses (`MCPG-PRO-...`) use asymmetric **Ed25519** signatures: the CLI verifies licenses completely offline using an embedded public key, the signing private key never ships with the CLI or repository, and license tokens contain no email address or personal data.
