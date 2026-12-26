## `check`

Check the change: lite (prek on the index), normal (the suites the diff touches), full (every suite)


- Depends: setup

- **Usage:** `check [--plan] [level]`

### Arguments
- **`[level]`**

  **Choices:** `lite`, `normal`, `full`

  **Default:** `normal`

  **Environment Variable:** `CHECK_LEVEL`

### Flags
- **`--plan`** — say what the level would run, and why, without running it

  **Environment Variable:** `CHECK_PLAN`

## `docs:mise`

- **Usage:** `docs:mise`

Regenerate MISE.md, the documentation of the mise tasks

## `hook:commit-msg`

Check a commit message with cocogitto (commit-msg hook only)


- **Usage:** `hook:commit-msg <file>`

### Arguments
- **`<file>`**

## `lint`

- Depends: lint:*

- **Usage:** `lint`

Every lint:* task

## `lint:actions`

- **Usage:** `lint:actions`

Lint GitHub Actions workflows (no-op without .github/workflows)

## `lint:editorconfig`

- **Usage:** `lint:editorconfig`

Check files against .editorconfig

## `lint:mise-docs`

- **Usage:** `lint:mise-docs`

Check that MISE.md is what mise generate task-docs prints

## `lint:renovate`

- **Usage:** `lint:renovate`

Validate the Renovate config

## `lint:secrets`

- **Usage:** `lint:secrets`

Scan the tree for secrets

## `lint:shell`

- **Usage:** `lint:shell`

Lint and format-check the mise task files (fix the format with `shfmt -i 2 -w`)

## `lint:typos`

- **Usage:** `lint:typos`

Spell-check the tree

## `setup`

- **Usage:** `setup`

Install the git hooks (also done by the mise `enter` hook)

## `test`

- Depends: test:*

- **Usage:** `test`

Run every test:* task

## `test:template`

- **Usage:** `test:template`

Acceptance tests: render the Copier template and check the result
