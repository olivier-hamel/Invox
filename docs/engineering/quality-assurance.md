# Quality assurance

These rules apply to every change. Apply them alongside [AGENTS.md](../../AGENTS.md) and the documented QA rules for each affected technology.

## Before adopting a technology

Document stack-specific QA rules before adding project code, dependencies, configuration, or generated files that use a new technology. This applies to languages, runtimes, frameworks, databases, build systems, and foundational tools that introduce new verification needs.

Add a Markdown file for the technology in this directory and link it in [Stack-specific rules](#stack-specific-rules) before scaffolding or implementation. For an existing technology with new QA requirements, update its rules before adopting the change. Cover all of the following in each file.

- Supported versions, affected paths, and the prerequisites for a clean checkout.
- Exact commands, working directories, and test setup for automated gates. Give steps and expected results for manual gates. For each gate, state when it applies and where to record the result. Name the CI job and trigger for CI gates.
- Testing conventions and required coverage for the technology's risks. Identify the boundaries to exercise, which dependencies are real or simulated, and any required upgrade or compatibility checks.
- How to reproduce failures locally. Describe fixtures, environment variables, service dependencies, and common causes of failure. Use safe example values.

Give normally expected checks that do not apply a brief rationale in the technology's rules.

### Review each adoption

1. Ask a read-only sub-agent to independently review the draft against the affected paths, the technology's risks, and this guide. Have it look for missing checks, gaps in failure or compatibility coverage, and steps a new contributor could not reproduce. If sub-agent delegation is unavailable, get the same review from an independent reviewer.
2. Resolve the findings and have the reviewer recheck the revised rules before scaffolding or implementation.
3. Once the initial setup exists, verify the documented setup and commands from a clean checkout and configure the required CI checks.
4. Before merging, have the reviewer check the final adoption diff and verification results against the rules. Resolve and recheck any further findings. Record the findings, resolutions, and verification results in the adoption pull request or handoff.

The rules, implementation, and CI can land in the same pull request once these steps are complete.

## Checks before merge

Choose verification based on the change and its callers. For a multi-module change, cover the affected modules and downstream consumers. Run broader checks when changing shared contracts, tooling, global configuration, or a common dependency.

| Change or risk | Required verification |
| --- | --- |
| Every change | Review the final diff against the task for unintended edits, sensitive data, and accidental generated artifacts. Check whitespace in the working tree with `git diff --check`, in the index with `git diff --cached --check`, and in the committed PR diff with `git diff --check origin/main...HEAD` after fetching `origin`. |
| Every pull request to `main` | Check the source branch shown on the PR and every introduced commit subject against [Git conventions](../../AGENTS.md#work-through-git). Use `git branch --show-current` before pushing and `git log --format=%s origin/main..HEAD` from the checked-out PR branch. Verify the final commit title when using squash merge. |
| Documentation and instructions | Check changed links and heading anchors. Check paths and examples against the repo. Verify changed commands and run any applicable documentation checks. |
| Hand-written code | Complete the [code quality review](#code-quality-review) for the changed code and its callers. |
| Code, configuration, or dependencies | Run applicable formatter checks, lint, static analysis, builds, and tests defined by the affected stack. Exercise the entry point that consumes the change. For dependency changes, verify reproducible setup and the affected integrations. |
| New or changed behavior | Add or update tests for the contract. Exercise the normal path, boundary cases, and relevant failures. Use a regression test for a bug fix and verify it catches the original failure when practical. For interchangeable implementations, exercise the shared contract against each affected implementation. |
| Contracts, storage, or migrations | Check affected callers and any relevant existing data. For migrations, verify the upgrade path, expected data changes, and rollback or recovery. For staged rollouts, test the versions that may coexist and document recovery for irreversible steps. |
| Generated files | Run the documented generator from tracked inputs and verify it reproduces the proposed output. Review the source and generated diff, then check affected consumers. |
| Concurrency or external side effects | Verify retries, partial failures, and overlapping operations where relevant. Check that failures preserve invariants and avoid unintended duplicate effects. |
| Sensitive boundaries or performance-critical paths | For auth, access control, or sensitive data, verify allowed and rejected behavior and inspect logging or storage for unexpected exposure. For expected performance impact, check representative workloads against a baseline or stated budget. |

For behavior that needs manual verification, record the inputs, steps, and expected outcomes alongside the automated results.

### Code quality review

Authors and reviewers apply this checklist to the changed code before approval.

- **Focus.** Can you summarize a new or expanded file's responsibility and a changed function's purpose in one sentence each? Check for mixed responsibilities, deeply nested branches, and wrappers without a clear purpose. Apply any documented size or complexity limits for the stack.
- **Names and values.** Can you tell what files, functions, and values mean from their names and call sites? Check that fixed policy values use named constants, units are explicit, and deployment-specific values come from validated configuration.
- **Placement and ownership.** Can you find the behavior and its tests from the feature or module? Check that each business rule has one owner, callers use public interfaces across module boundaries, and shared code has a clear owner.
- **Traceability and cleanup.** Follow the normal and failure paths through affected callers. Check that comments explain decisions or invariants, errors are handled explicitly, and the diff is clear of unused code, temporary logs, and placeholders.

## Test quality and evidence

- Assert behavior through stable interfaces. Pick the smallest test scope that exercises the relevant risk and include integration coverage when correctness depends on real component interactions.
- Use deterministic, isolated tests with safe fixture data. Make errors actionable. Investigate intermittent failures and fix the cause.
- Fix failures introduced by the change and preserve meaningful assertions. A passing test suite must have run the tests relevant to the change. Treat an applicable check that fails, is skipped, or cannot run as a merge blocker.
- In the pull request or handoff, record the revision tested, commands and outcomes, and how to repeat manual checks. Explain each blocked check and each normally expected check marked inapplicable. A check whose prerequisites are missing is blocked when it applies.

## Stack-specific rules

No stack has been adopted yet. Link each technology's QA rules here as part of the adoption process.
