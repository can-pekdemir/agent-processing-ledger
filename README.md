# Agent Processing Ledger

**A logbook that keeps itself, for AI assistants that work with personal data.**

[![tests](https://github.com/can-pekdemir/agent-processing-ledger/actions/workflows/tests.yml/badge.svg)](https://github.com/can-pekdemir/agent-processing-ledger/actions/workflows/tests.yml)
![status: experimental](https://img.shields.io/badge/status-experimental-orange)
![licence: Apache-2.0](https://img.shields.io/badge/code-Apache--2.0-blue)

📖 **Plain-language explainer:** [English](docs/EXPLAINED.en.md) · [Nederlands](docs/EXPLAINED.nl.md) · [Türkçe](docs/EXPLAINED.tr.md) · PDF: [EN](docs/EXPLAINED.en.pdf) · [NL](docs/EXPLAINED.nl.pdf) · [TR](docs/EXPLAINED.tr.pdf)

🧮 **The maths, explained simply:** [`paper/maths-explained.pdf`](paper/maths-explained.pdf). Every formula in the paper in plain words, with worked examples. No background in equations needed.

## In plain words

AI assistants can now work in your email, files and chat. While they work, they read information about people: names, email addresses, phone numbers, bank account numbers. Privacy law (the GDPR) says an organisation must keep track of what personal information it handles and why, and be able to prove it. With an AI assistant nobody knows in advance what it will read.

This tool writes a short line in a logbook **every time the assistant uses one of its connections**, for example: *"mail searched for 'client audit': 3 email addresses and 1 bank account number found"*. It records **what kind** of information and **how much**, never the information itself. Every line is sealed with a digital fingerprint, so changes afterwards are visible. From the logbook it drafts the paperwork privacy law asks for.

It is an **early, experimental version**: free, open source, and not a guarantee of compliance. Its companion tool, the [Sensitivity Policy Enforcer](https://github.com/can-pekdemir/sensitivity-policy-enforcer), can also *block* risky actions.

## Get started in two steps

In Claude Code, type:

```text
/plugin marketplace add can-pekdemir/agent-processing-ledger
/plugin install agent-processing-ledger@agent-processing-ledger
```

Then restart Claude Code. You need `python3` (3.10 or newer) on Linux or macOS. Details are below.

---

## For developers and privacy officers


A Claude Code plugin that keeps a **logbook of what your AI agent's tool calls processed**, without storing the personal data itself.

For every MCP tool call it records which *categories* of personal data were involved (e-mail addresses, phone numbers, IBANs, national ID numbers, …) and how many, which connector and processor were involved, and for which declared purpose. Records are chained with SHA-256, so deletion or alteration is detectable. From the ledger it drafts a GDPR Article 30 record of processing activities and DPIA screening input.

> **Status: experimental prototype (v0.1.0).** It passes its own tests but has not been evaluated on real workloads. Detection misses things and has false positives. It is not legal advice and not a guarantee of compliance.


### What a record looks like

Written by the plugin for a synthetic mail search result. No name, address or number is stored:

```json
{"v":1,"seq":1,"ts":"2026-12-15T21:08:11Z","event":"post_tool",
 "session":"a91f0c2e-…","purpose":"client-audit",
 "server":"Microsoft_365","tool":"outlook_email_search","direction":"in",
 "processor":"Microsoft (example: check your contract)","region":"EU","recipients":["Anthropic"],
 "categories":{"contact":3,"financial":1},"kinds":{"email":2,"iban":1,"phone":1},
 "special_categories":[],"subjects_estimate":4,"payload_chars":100,"unclassified_bytes":0,
 "classifier":{"version":"0.1.0","detectors":["email","iban","card","bsn","tckn","phone","ipv4","nl_postcode"],"ner":false},
 "prev":"50095e…","hash":"623fde…"}
```

### Install

Requirements: Claude Code, `python3` (3.10 or newer) on your `PATH`, Linux or macOS. No Python packages are needed.

In Claude Code:

```text
/plugin marketplace add can-pekdemir/agent-processing-ledger
/plugin install agent-processing-ledger@agent-processing-ledger
```

or from a shell:

```bash
claude plugin marketplace add can-pekdemir/agent-processing-ledger
claude plugin install agent-processing-ledger@agent-processing-ledger
```

Restart Claude Code. The plugin registers hooks for `PreToolUse`, `PostToolUse` and `PostToolUseFailure` on MCP tools (`mcp__.*`), plus `SessionStart` and `SessionEnd`.

### Configure

Everything lives in `<project>/.mcp-privacy/`, shared with the [Sensitivity Policy Enforcer](https://github.com/can-pekdemir/sensitivity-policy-enforcer):

| File | Purpose |
| --- | --- |
| `registry.json` | Describes your MCP servers: processor, region, DPA, labels. Start from [`examples/registry.example.json`](examples/registry.example.json). Server keys must match the `<server>` in tool names `mcp__<server>__<tool>`. |
| `apl.json` | Declares the processing purpose for this project and detection options. See [`examples/apl.example.json`](examples/apl.example.json). |
| `ledger/` | The ledger itself (`ledger.jsonl`). A `.gitignore` is written automatically so it is not committed. |

Servers missing from the registry are recorded under a salted digest (`unregistered:…`), because a server's own name could carry anything. `apl digest <name>` shows which digest a name maps to.

### Use

Run the command-line tool from the plugin folder (or clone the repo):

```bash
cd <project>
python3 <plugin-dir>/scripts/apl verify               # recompute the hash chain
python3 <plugin-dir>/scripts/apl anchor --to /safe/anchors.jsonl
python3 <plugin-dir>/scripts/apl verify --anchors /safe/anchors.jsonl
python3 <plugin-dir>/scripts/apl report art30 -o art30-draft.md
python3 <plugin-dir>/scripts/apl report dpia  -o dpia-screening.md
python3 <plugin-dir>/scripts/apl tail -n 20
```

**Anchoring matters.** A hash chain shows that records were changed, but someone with write access can rewrite the whole chain. Copy the current head with `apl anchor` to a place the agent's user cannot change (a document system, a signed e-mail to your DPO) at a regular interval; `apl verify --anchors` then also detects truncation and rewriting.

### How it works

1. A hook receives the tool name, input and response from Claude Code as JSON.
2. The payload is classified **in memory** by the detectors in [`mcp-privacy-core`](https://github.com/can-pekdemir/mcp-privacy-core): pattern detectors with checksums (IBAN mod-97, Luhn, Dutch BSN eleven-test, Turkish T.C. identity number); BSN and T.C. numbers count only with a context keyword nearby. Named-entity recognition via Presidio is optional and off by default.
3. Only counts and fixed-vocabulary fields are written. Every record is checked against a strict schema before writing; a record that could hold a value is rejected.
4. Each record carries the hash of the previous one: `h_i = SHA-256(h_{i-1} ‖ canonical_json(record))`.

The ledger never blocks or changes a tool call, and always exits 0. If something fails, it writes a `hook_error` record with only the exception type.

### Known limitations

- **Detection is best effort.** Names are not detected without Presidio. Some false positives (for example "1999 AB" looks like a Dutch postcode).
- **Subject counts** are distinct identifiers per call, not people; summed over calls they are upper bounds.
- **Coverage.** Only hosts with a hook interface (Claude Code). Not the web or mobile apps. Data typed directly into the prompt is not seen.
- **The ledger is personal data about the agent's user** (who searched what, when, for which purpose). Give it a retention period and access control, and list it in your own record of processing.
- **POSIX only** (file locking). Windows is not supported in v0.1.0.
- A live end-to-end run with a model was not possible where v0.1.0 was built. Tests feed the hook the JSON that Claude Code documents, and Claude Code's own `plugin validate` and marketplace install were run successfully.

### Tests

```bash
python3 -m pytest -q
```

The tests run the real hook script as a subprocess. They include a canary test (no personal-data value may appear anywhere on disk), tamper tests (modification, deletion, reordering, truncation with anchors), and a concurrency test.

### Papers and documents

- Paper: [`paper/evidence-over-declaration.pdf`](paper/evidence-over-declaration.pdf). Can Pekdemir, *Evidence over Declaration: A Logbook of What AI Assistants Do With Personal Data*, Pekventures Working Paper No. 2026-02, version 4, 2026. Also on the [Pekventures Research website](https://pekventures.com/research/evidence-over-declaration/), with APA and BibTeX citations.
- The maths, explained simply: [`paper/maths-explained.pdf`](paper/maths-explained.pdf) (source: [`maths-explained.tex`](paper/maths-explained.tex)). A companion to the paper for readers without a background in equations. Also on the [Pekventures Research website](https://pekventures.com/research/evidence-over-declaration/).
- Companion: [Sensitivity Policy Enforcer](https://github.com/can-pekdemir/sensitivity-policy-enforcer).
- Shared library: [mcp-privacy-core](https://github.com/can-pekdemir/mcp-privacy-core) (vendored here in `src/mcp_privacy_core/`).

### Citing

See [`CITATION.cff`](CITATION.cff), or use GitHub's "Cite this repository" button.

### Licence

Code: [Apache License 2.0](LICENSE). Papers and documents: [CC BY 4.0](LICENSE-docs). Copyright 2026 Pekventures B.V.

### Use of AI tools

The code, tests, documentation and papers were written with the help of an AI assistant (Claude, by Anthropic). The author reviewed them and is responsible for them.
