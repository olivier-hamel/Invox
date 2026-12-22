# Quality assurance

These rules apply to every change. Apply them alongside [AGENTS.md](../../AGENTS.md) and the documented QA rules for each affected technology.

## Before adopting a technology

Document stack-specific QA rules before adding project code, dependencies, configuration, or generated files that use a new technology. This applies to languages, runtimes, frameworks, databases, build systems, and foundational tools that introduce new verification needs.

Add a Markdown file for the technology in this directory, link it in [Stack-specific rules](#stack-specific-rules), and put the rules in place before implementation. For an existing technology with new QA requirements, update its rules before adopting the change. Cover all of the following in each file.

- Supported versions, affected paths, and the prerequisites for a clean checkout.
- Exact commands, working directories, and test setup for automated gates. Give steps and expected results for manual gates. For each gate, state when it applies and where to record the result. Name the CI job and trigger for CI gates.
- Testing conventions and required coverage for the technology's risks. Identify the boundaries to exercise, which dependencies are real or simulated, and any required upgrade or compatibility checks.
- How to reproduce failures locally. Describe fixtures, environment variables, service dependencies, and common causes of failure. Use safe example values.

After writing the rules, use the initial setup to verify the documented commands. Correct the rules and wire required CI checks before the first change using the technology is merged. Give commands or checks that do not apply a brief rationale in the technology's rules.

## Checks before merge

Choose verification based on the change and its callers. For a multi-module change, cover the affected modules and downstream consumers. Run broader checks when changing shared contracts, tooling, global configuration, or a common dependency.

| Change or risk | Required verification |
| --- | --- |
| Every change | Review the final diff against the task for unintended edits, sensitive data, and accidental generated artifacts. Check whitespace in the working tree with `git diff --check`, in the index with `git diff --cached --check`, and in the committed PR diff with `git diff --check origin/main...HEAD` after fetching `origin`. |
| Documentation and instructions | Check changed links and heading anchors. Check paths and examples against the repo. Verify changed commands and run any applicable documentation checks. |
| Code, configuration, or dependencies | Run applicable formatter checks, lint, static analysis, builds, and tests defined by the affected stack. Exercise the entry point that consumes the change. For dependency changes, verify reproducible setup and the affected integrations. |
| New or changed behavior | Add or update tests for the contract. Exercise the normal path, boundary cases, and relevant failures. Use a regression test for a bug fix and verify it catches the original failure when practical. |
| Contracts, storage, or migrations | Check affected callers and representative existing data. For migrations, verify the upgrade path, expected data changes, and rollback or recovery on representative data. |
| Concurrency or external side effects | Verify retries, partial failures, and overlapping operations where relevant. Check that failures preserve invariants and avoid unintended duplicate effects. |
| Sensitive boundaries or performance-critical paths | For auth, access control, or sensitive data, verify allowed and rejected behavior and inspect logging or storage for unexpected exposure. For expected performance impact, check representative workloads against a baseline or stated budget. |

For behavior that needs manual verification, record the inputs, steps, and expected outcomes alongside the automated results.

## Test quality and evidence

- Assert behavior through stable interfaces. Pick the smallest test scope that exercises the relevant risk and include integration coverage when correctness depends on real component interactions.
- Use deterministic, isolated tests with safe fixture data. Make errors actionable. Investigate intermittent failures and fix the cause.
- Fix failures introduced by the change. Preserve meaningful assertions and keep failed or skipped checks visible. Treat an applicable required check that is failing or unrun as a merge blocker.
- Run the applicable checks against the final version. Record commands and outcomes in the pull request or handoff, including how to repeat manual checks and the reason for any blocked check. Report a gate as passed only when its execution confirms it.

## Stack-specific rules

No stack has been adopted yet. Link each technology's QA rules here as part of the adoption process.
