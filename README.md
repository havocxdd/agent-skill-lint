# Agent Skill Lint

Lint SKILL.md frontmatter, name collisions and broken local references before publishing Agent Skills for coding agents.

**Status:** alpha · MIT license · self-contained CLI

[Quick demo](docs/demo.md) · [Report an issue](https://github.com/havocxdd/agent-skill-lint/issues) · [Contribute](CONTRIBUTING.md) · [Roadmap](ROADMAP.md)

![Terminal demonstration; text version available in docs/demo.md](docs/demo.svg)

## Install directly from GitHub

With Git and Python installed, try the latest source without cloning manually:

```bash
python -m pip install "git+https://github.com/havocxdd/agent-skill-lint.git"
agent-skill-lint --help
```

Prefer isolated CLI tools? If you already use pipx, run `pipx install "git+https://github.com/havocxdd/agent-skill-lint.git"`.

The project is not being advertised as a published PyPI package. For the included example files, clone the repository instead:

```bash
git clone https://github.com/havocxdd/agent-skill-lint.git
cd agent-skill-lint
python -m pip install .
```

## Who this is for

- Run a lint check on a skill pack before distributing it to teammates.
- Use strict mode in CI to catch broken local references when documentation changes.


A static, CI-friendly linter for the `SKILL.md` files used by AI coding agents. Check a single skill or a collection before publishing, without running its scripts or instructions.

- Validate required name and description constraints, directory naming, optional field types, duplicate YAML keys and skill names.
- Flag missing relative Markdown references, paths escaping the skill directory, oversized files, and empty instructions.
- Emit stable finding codes as text or JSON; optionally fail on warnings.
- Read-only inspection; no agent credentials, model calls, or network requests.

## Quick start

Requires Python 3.10+.

```bash
python -m pip install .
agent-skill-lint examples
agent-skill-lint path/to/skills --strict
agent-skill-lint path/to/skills --json
```

Sample output from the included synthetic example:

```text
1 skill(s), 0 error(s), 0 warning(s)
```

Exit status is 0 when validation succeeds, 1 for errors (or warnings in strict mode), and 2 for invalid CLI arguments.

## CI integration

```yaml
- run: python -m pip install "git+https://github.com/havocxdd/agent-skill-lint.git"
- run: agent-skill-lint skills --strict
```

## Scope

Implements a focused subset of the [Agent Skills format](https://agentskills.io/specification), with extra project hygiene checks. It is not an official validator or security scanner; it does not verify instructions, embedded scripts, external URLs, every Markdown link syntax, or agent-specific extensions.

## Development

Run `python -m pip install -e .` and `python -m unittest discover -s tests -v`. See CONTRIBUTING.md. MIT license. Initial alpha; compatibility and community usage have not yet been established.

## Related tools

- [llm-cost-ledger](https://github.com/havocxdd/llm-cost-ledger)
- [local-markdown-search](https://github.com/havocxdd/local-markdown-search)

[Find a beginner-friendly contribution](https://github.com/havocxdd/agent-skill-lint/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22) or share a real reproducible use case.

Single-line Markdown reference definitions such as `[guide]: docs/start.md` and
`[file]: <local file.md>` use the same relative-path checks as inline links.
The linter checks definitions even if unused. It skips fenced examples and
remote URLs and does not resolve multiline definitions or undefined labels.
