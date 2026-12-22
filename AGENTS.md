# Invox engineering rules

Read this file before changing the repository. Follow the [QA guide](docs/engineering/quality-assurance.md) and any nested `AGENTS.md` files that apply to the paths you touch. Use nested guidance to add area-specific requirements. The shared rules apply throughout the repository.

## Before editing

- Run `git status --short --branch` and inspect the affected code, tests, documentation, and callers. Preserve unrelated work already in the tree.
- Identify the behavior the change must deliver, the contracts it must preserve, and the checks that will show both. Find the existing owner of each behavior before adding code.
- When a change requires a technology new to Invox, pause the work that depends on it. Follow the [stack-specific QA process](docs/engineering/quality-assurance.md#before-adopting-a-technology) to write the rules and have them independently reviewed before scaffolding or implementation. Apply the process even when the need becomes clear partway through a change.

## Make code easy to read

- Use names that express domain intent. Use consistent terms for the same concept and make units, optional values, and side effects evident where they matter.
- Put the main path in a predictable order. Keep branching and nesting shallow, and make failure paths explicit. A reader should be able to trace an entry point from input to outcome without chasing layers that only forward calls.
- Keep related behavior together. Extract a function or module when its name can express a distinct responsibility, policy, or side effect. Keep helpers near their callers until they have a clear reason to be shared.
- Give each business rule one authoritative implementation. Reuse an existing owner when the behavior is the same, and keep similar code separate when it represents independent policies.
- Explain why a surprising decision exists and which invariant a future edit must preserve. Update comments when the code they describe changes.
- Resolve speculative abstractions, unused code, placeholders, and silent failure paths before handing off. Prefer the smallest complete change that meets the acceptance criteria and works through the normal entry points.

## Apply SOLID at real boundaries

- **Single responsibility.** Give a module one coherent purpose and a clear reason to change. Keep business rules, orchestration, and delivery concerns distinct where their responsibilities differ.
- **Open/closed.** Preserve stable contracts when adding variants. Add an extension point when real variation calls for one.
- **Liskov substitution.** Every implementation must honor the shared contract, including input expectations, outputs, side effects, and error behavior.
- **Interface segregation.** Expose operations that callers need through small, coherent interfaces. Keep implementation details private.
- **Dependency inversion.** When application policy depends on I/O or an external system, let the policy define the contract it needs. Keep integration details in adapters that implement that contract.

For cross-module changes, identify the owner of the behavior and keep dependency direction clear. Integrate through public contracts and resolve dependency cycles before merge. Check compatibility for existing callers and stored data when a contract or schema changes.

## Keep the repo navigable and runnable

- Follow the conventions of the area you change. Keep directory, file, and symbol names searchable. Place new code, tests, and documentation where a developer would look for them first.
- As modules are added, link a map of their responsibilities and public entry points from the README. Update it when those boundaries move.
- Document setup, prerequisites, validation commands, and local workflows as they are introduced. Link to the canonical instructions from the README. Use the same commands locally and in CI wherever practical. Make failures actionable by showing what failed and where to look.
- Update affected docs in the same change as behavior, public contracts, configuration, or workflows. Keep a short decision record for architectural choices with lasting cross-module impact. Record the rationale and consequences.
- Read the changed code as someone new to the area would. Clarify the names, flow, or docs wherever the behavior is hard to trace. For generated files, change the source of truth and verify the resulting output.

## Work through Git

- Keep `main` for reviewed integrations. Start new work from up-to-date `main` on a descriptive branch with the `feature/` prefix. Continue on the current task branch when extending an existing change.
- Keep each change focused. Stage intended files explicitly and review the staged diff. Keep credentials, private data, and local artifacts out of Git.
- Use Conventional Commits for commit subjects and squash merge titles. Write `type(scope): summary` with an optional scope and a short imperative summary. For example, `fix(billing): preserve invoice totals`.
- Use `feat` for a new capability, `fix` for a bug fix, `docs` for documentation, `refactor` for internal code changes that preserve behavior, `test` for test-only changes, `build` for build or dependency changes, `ci` for pipeline changes, and `chore` for other maintenance. Mark breaking changes with `!` before the colon or a `BREAKING CHANGE:` footer. Explain the impact and any migration steps.
- Preserve other contributors' work and shared history. Coordinate before rewriting published history. Integrate concurrent changes with the repository's established merge or rebase workflow, then rerun affected checks.
- Use a pull request to integrate changes into `main`. Summarize the purpose, relevant compatibility or rollout details, and QA evidence. Before merging, resolve review findings, have a reviewer who did not author the change approve the final diff, and verify that applicable checks pass on that revision.

## Definition of done

- The change meets the acceptance criteria through the affected entry points, and existing behavior has been checked where it matters.
- A reviewer can trace each changed behavior from its entry point to the rule that owns it, including side effects and failures. Docs and tests describe the behavior the code actually implements.
- The final diff contains only intended changes. The [applicable QA gates](docs/engineering/quality-assurance.md#checks-before-merge) have passed. The handoff records the checks run, outcomes, and any outstanding blockers.
