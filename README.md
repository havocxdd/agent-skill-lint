# Agent Skill Lint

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
