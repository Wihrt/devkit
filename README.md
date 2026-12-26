# devkit

A standard base for any project: **mise** brings the tools and the tasks,
**GitLab CI** and **GitHub Actions** only orchestrate, **prek** runs the git
hooks, **Renovate** keeps everything current, and **Copier** stamps it all
into a project, then keeps it up to date.

```
            ┌──────────── devkit (one tag: X.Y.Z) ────────────┐
            │ mise/<brick>/mise.toml   tools + env             │
            │ mise/<brick>/tasks.toml  lint:* test:* build:* … │
            │ templates/check/         GitLab CI component     │
            │ .github/workflows/       GitHub reusable wf      │
            │ renovate/                Renovate presets        │
            │ template/ + copier.yml   project template        │
            └──────────────────────────────────────────────────┘
                 │ include git::…?ref=X.Y.Z      │ component …@X.Y.Z / uses …@X.Y.Z
                 ▼                               ▼
      your project: mise.toml ── mise run lint|test|build ◄── CI job = `mise run <task>`
```

The rule that holds it together: **a CI job never contains logic, it runs
`mise run <task>`**. What CI runs is what you run locally, with the same tool
versions, and switching between GitLab and GitHub changes nothing but the
orchestration.

Bricks available today: `base` (always), `python`, `go`, `image` (with a stack: build, scan, publish), `helm`, `gitops` (with `gitops=yes`). CI has three entry points: `mise run check`, once it passed `publish` (image and chart), and on a tag `gitops`.

## Start a project

```sh
mise use -g copier          # or: uv tool install copier
copier copy --trust gh:Wihrt/devkit my-project
cd my-project
mise run                    # pick a task
```

`--trust` is needed: Copier then runs `git init` (skipped in an existing
repository), `mise trust` and `mise install` in the new project, so mise must
be installed on your machine. Copier asks for:

| Question | Values | Default |
|---|---|---|
| `project_name` | lowercase letters, digits, dashes | — |
| `stack` | `go`, `python`, `none` | — |
| `scaffold` | generate a minimal working skeleton (asked before `chart`) | yes |
| `chart` | does the project ship a Helm chart | yes with a `stack` and the skeleton; no otherwise (a chart-only repository answers yes) |
| `ci` | `github`, `gitlab` (one) | `gitlab` |
| `github_owner` | GitHub owner (only with `ci=github`) | `wihrt` |
| `image_registry` | image repository, no tag (only when `stack` is not `none`) | GitHub: `ghcr.io/<owner>/<project>`; GitLab: `$CI_REGISTRY_IMAGE` |
| `chart_registry` | `oci://…` (only with `chart`) | GitHub: `oci://ghcr.io/<owner>/charts`; GitLab: `oci://$CI_REGISTRY_IMAGE/charts` |
| `gitops`, `gitops_repo`, `gitops_file`, `gitops_key`, `gitops_branch` | GitOps repository to update after a release; repo, file and key (a plain yq path: `.name` segments with optional `[n]` indexes, names of letters, digits, `_`, `-`) are required with `gitops` | `gitops` no, branch `main` |

`python_package` (with `stack=python`, skeleton or not: `mutation:py` mutates `src/<package>/`),
`go_module` (with the Go skeleton), `gitlab_component_path` and
`devkit_repo` are asked when relevant. On an existing project, answer "no" to
the skeleton: only the tooling files are written. A scaffolded Python project is pinned to Python 3.13 (the distroless image's interpreter); without the skeleton no Python version is imposed (no `.python-version`). The python brick still expects `tests/unit` and `tests/architecture` (`test:py`) and `tests/container` (boundary tests): an existing project adopts that layout or overrides `test:py` in its own `mise.toml`.

Later, follow a new devkit release with `copier update`: it bumps every
reference (mise includes, components, workflows) to the new tag.

### What gets generated

| File | Role |
|---|---|
| `mise.toml` | `include` of the `base` brick, the stack's and `helm` (with a chart), `task_config.includes` of their tasks, `lint`/`fmt`/`test`/`mutation`/`check` aggregates (with neither stack nor chart: `lint` and `check` only; `mutation` for Go, Python and a scaffolded chart) |
| `.pre-commit-config.yaml` | the hooks of the tooling standard, each running `mise run <task>`; `mise run test` on pre-push when there is code |
| `.editorconfig`, `cog.toml`, `_typos.toml`, `.gitignore` | editorconfig, conventional commits, typos, ignored files |
| `.gitlab-ci.yml` | `include: component:` for `check`, plus `publish` (with a stack or a chart) and `gitops` (with `gitops=yes`) |
| `.github/workflows/ci.yml` | calls to the reusable `check` workflow, plus `publish` (with a stack or a chart) and `gitops` (with `gitops=yes`) |
| `.github/zizmor.yml` | GitHub only: lets the devkit reusable workflows be referenced by tag (zizmor `ref-pin`) |
| `renovate.json` | `extends` the devkit presets |
| skeleton (optional) | Go: a hexagonal Hello World service (`cmd/server`, `internal/`, `tests/architecture`, `test/`, `Dockerfile`, `compose.yaml`); Python: the same service with FastAPI (`src/<package>/`, `tests/unit`, `tests/architecture`, `tests/container`, `pyproject.toml`, `uv.lock`, `Dockerfile`, `compose.yaml`); `charts/<name>/` (Deployment and Service of the service above under the restricted Pod Security Standard, helm-unittest suites killing every `mutation:helm:<name>` mutant) |

Git hooks install themselves: the base brick declares a mise `enter` hook
running `prek install` (or run `mise run setup`).

## Tasks

| Brick | Tasks | Tools (pinned) |
|---|---|---|
| base | `setup`, `lint:secrets`, `lint:typos`, `lint:editorconfig`, `lint:renovate`, `lint:actions`, `hook:commit-msg` | prek, gitleaks, cocogitto, typos, editorconfig-checker, node, jq, actionlint, zizmor |
| python | `install:py`, `lint:py` (ruff, ty), `fmt:py`, `test:py` (`.tdd/junit.xml`) | uv, ruff, ty (uv brings Python) |
| go | `lint:go` (golangci-lint, `go mod tidy -diff`, govulncheck), `fmt:go`, `test:go` (gotestsum, `.tdd/junit.xml`), `mutation:go` (gremlins) | go, golangci-lint, gotestsum, govulncheck, gremlins |
| image | `lint:docker`, `lint:compose`, `build:image` (`IMAGE_REPOSITORY`, `VERSION`), `scan:image` (trivy), `publish:image` | hadolint, trivy |
| helm | `setup:helm` (helm-unittest plugin at a pinned version, in `.helm/`), `deps:helm`, `lint:helm`, `lint:k8s` (helm template → kubeconform), `test:helm` (helm-unittest, `.tdd/helm.xml`), `docs:helm`, `build:helm` (`VERSION` becomes chart version and appVersion), `publish:helm` | helm, kubeconform, helm-docs, helm-mutation-test |
| gitops | `deploy:gitops` (`GITOPS_REPO`, `GITOPS_FILE`, `GITOPS_KEY`, `GITOPS_BRANCH`, `GITOPS_TOKEN`, `VERSION`) | yq |

Differences between local and CI are explicit variables set by the CI
wrappers, never a test on `$CI` inside a task: `UV_LOCKED=1` (set by the `check`
workflow and component: a stale `uv.lock` fails), `VERSION`, `HELM_REGISTRY`, `REGISTRY_USERNAME` / `REGISTRY_PASSWORD`,
`GO_TEST_FLAGS`, `KUBERNETES_VERSION`, `CHARTS_DIR`, `HELM_DIST_DIR`.

### Overriding

Your `mise.toml` always wins over devkit:

```toml
[tools]
ruff = "0.16.0"            # another version than devkit's

[env]
CHARTS_DIR = "deploy/charts"

[tasks."test:py"]          # replace a shared task
run = "uv run pytest -n auto"
```

Local file tasks go in `mise-tasks/`, listed after devkit's includes, so they
win too.

## Use the pieces à la carte

**mise only**

```toml
include = ["git::https://github.com/Wihrt/devkit.git//mise/go/mise.toml?ref=X.Y.Z"]

[settings]
experimental = true   # git:: task includes are experimental

[task_config]
includes = ["git::https://github.com/Wihrt/devkit.git//mise/go/tasks.toml?ref=X.Y.Z", "mise-tasks"]
```

**GitLab CI**

```yaml
stages: [test, publish, deploy]
include:
  - component: gitlab.com/wihrt/devkit/check@X.Y.Z   # mise run check + cog check on merge requests
  - component: gitlab.com/wihrt/devkit/publish@X.Y.Z   # after check: image (branch, tag) and chart (tag)
    inputs: { publish_image: true, publish_chart: true }       # stage: publish
  - component: gitlab.com/wihrt/devkit/gitops@X.Y.Z   # after publish, on a tag: mise run deploy:gitops (stage: deploy)
  - component: gitlab.com/wihrt/devkit/mise@X.Y.Z   # any task, as one job
    inputs: { job_prefix: e2e, task: "test:e2e", stage: test }
```

`check` runs `mise run check` over the full history (`GIT_DEPTH: 0`), with
`MUTATION_BASE` set to the target branch, then `cog check` on merge requests;
it starts a Docker-in-Docker service (not yet tried on a runner). Every component takes `job_prefix` (change it when a component is included
twice, otherwise jobs silently overwrite each other), `root_dir` (monorepo),
`git_auth` (see [private repositories](#private-repositories-who-clones-the-includes))
and `image` (default `jdxcode/mise:<version>-debian`). Add a masked `GITHUB_TOKEN`
CI/CD variable (a fine-grained token with no permission is enough) to avoid
GitHub rate limits when mise downloads tools. The `.mise/` directory is cached.

**GitHub Actions**

```yaml
jobs:
  check:
    uses: Wihrt/devkit/.github/workflows/check.yml@X.Y.Z   # mise run check + cog check on pull requests
  publish:
    needs: check
    uses: Wihrt/devkit/.github/workflows/publish.yml@X.Y.Z   # image on the default branch and tags, chart on tags
    permissions: { contents: read, packages: write }
    with: { publish_image: true, publish_chart: true }
  gitops:
    needs: publish
    uses: Wihrt/devkit/.github/workflows/gitops.yml@X.Y.Z   # on a tag: mise run deploy:gitops
    secrets: { gitops-token: "${{ secrets.GITOPS_TOKEN }}" }
  e2e:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: Wihrt/devkit@X.Y.Z      # composite action: any task
        with: { task: "test:e2e" }
```

**Publication**

`publish` only runs `mise run` tasks. The version is the only decision: a push to the default branch
publishes the image as `sha-<8 first characters of the commit>` (8 because GitLab's
`CI_COMMIT_SHORT_SHA` is 8 characters), a tag `X.Y.Z` (plain semver, no `v`) publishes the image and
the chart as `X.Y.Z`. Steps: `build:image`, `scan:image` (trivy, HIGH and CRITICAL with a fix),
`publish:image`, then `publish:helm` on a tag. Variables the tasks read:

| Variable | Meaning |
|---|---|
| `IMAGE_REPOSITORY`, `VERSION` | image repository (no tag) and tag; required by the image tasks. `IMAGE_REPOSITORY` starts with the registry host (Docker Hub: `docker.io/org/app`); `publish:image` refuses anything else |
| `HELM_REGISTRY` | `oci://host/path` the chart is pushed to |
| `REGISTRY_USERNAME`, `REGISTRY_PASSWORD` | login, skipped when either is unset; the passwords go through `--password-stdin` |
| `HELM_PLAIN_HTTP` | `true`: `--plain-http` on helm login and push (a local registry) |

When `IMAGE_REPOSITORY` is set, `build:helm` packages a copy of the chart whose default
`image.repository` is that value (the sources stay untouched), so the chart published at `X.Y.Z`
deploys `<IMAGE_REPOSITORY>:X.Y.Z` with no value set, on any forge. Unset (a chart-only project), the
chart is packaged as it is. Inputs: `publish_image`, `publish_chart`, `image_repository`, `chart_registry`
(empty: the project's `mise.toml` defaults). Credentials default to the forge's own (GitHub `github.actor`
and `github.token`, `packages: write`; GitLab `CI_REGISTRY_USER` and `CI_REGISTRY_PASSWORD`); for another registry set the
`REGISTRY_USERNAME` and `REGISTRY_PASSWORD` secrets (GitLab: masked variables).

The reusable workflow publishes for any tag it is called with: the caller's tag filter must stay `X.Y.Z` (the rendered `ci.yml` does). On GitLab the jobs carry registry credentials: protect the `*.*.*` tags (Settings, Repository, Protected tags).

**GitOps**

`deploy:gitops` (brick `gitops`, yq) writes `VERSION` at `GITOPS_KEY` (a plain yq path such as `.app.image.tag`; anything else is refused) in
`GITOPS_FILE` of `GITOPS_REPO` and pushes the commit `chore(deploy): <project> <VERSION>` **straight to
`GITOPS_BRANCH`** (no merge request). The `gitops` workflow/component runs it on a tag `X.Y.Z`, after `publish`.
Comments and the other keys of the file are kept. It stops with an error naming the key when the key is not in the
file (yq would create it silently); a value already equal makes no commit and exits 0; a rejected push (the branch
moved) fails the task, run it again.

| Variable | Meaning |
|---|---|
| `GITOPS_REPO`, `GITOPS_FILE`, `GITOPS_KEY`, `VERSION` | required; none may contain a newline or control character; `GITOPS_FILE` is also refused when absolute, with `..`, a symlink or not a regular file of the clone; the generated `mise.toml` sets the first three from the Copier answers, the environment overrides them |
| `GITOPS_BRANCH` | branch cloned and pushed to, default `main` |
| `GITOPS_TOKEN` | optional; with an https `GITOPS_REPO` git authenticates with it through a credential helper given by `GIT_CONFIG_*` environment variables (the task's git calls ignore the ambient git configuration, so a global `insteadOf` cannot override it; a proxy or a private CA on the runner must come from environment variables (`HTTPS_PROXY`, `GIT_SSL_CAINFO`); a non-https repo ignores the token with a warning): the token is in no URL, no clone config, no command line, no output. GitHub: required secret `gitops-token` of the reusable workflow (the generated CI passes `secrets.GITOPS_TOKEN`); GitLab: masked CI/CD variable `GITOPS_TOKEN` |
| `GITOPS_PROJECT` | name in the commit message, default the directory name (the generated `mise.toml` sets the project name) |

**Renovate**

```json
{ "extends": ["github>Wihrt/devkit//renovate/default", "github>Wihrt/devkit//renovate/go"] }
```

Presets are read from `main` without a version — `main` is protected and
reviewed. The default preset groups every devkit reference (mise includes,
task includes, components, workflows) into a single "devkit" PR.

## Monorepo

Include the `check` component once per sub-project with its own
`root_dir` and `job_prefix`. For larger monorepos, route from the root
`.gitlab-ci.yml` to child pipelines (`trigger:` + `rules:changes` with
`compare_to` + `strategy: depend`), each sub-directory carrying its own
`.gitlab-ci.yml` and `mise.toml`. Selectivity in CI comes from
`rules:changes` / `paths:`, not from mise `sources`/`outputs` (those help
locally).

## Versioning and releases

One tag for everything (`X.Y.Z`, no `v`: the GitLab CI/CD Catalog wants plain
semver). Conventional commits on `main` feed release-please; a tool bump in a
brick is a `fix`, so it ships as a patch.

Two Renovate levels:

1. on devkit, Renovate bumps the tools pinned in `mise/*/mise.toml`, the CI
   image and the actions;
2. on your projects, Renovate bumps the devkit tag (Renovate does not read the
   included files, so tools move only through devkit releases).

## Private repositories: who clones the includes?

mise clones its `git::` includes itself, inside the job, **before** any task
runs. With devkit public on GitHub nothing is needed. With a private copy (a
devkit mirror on your GitLab, private task repositories), the job needs an
identity, and git `insteadOf` gives it one without touching any URL in
`mise.toml` — mise honours it, as well as credential helpers (checked against
an HTTPS server requiring auth; the token never lands in the mise cache).

**GitLab** — every component rewrites `https://$CI_SERVER_FQDN/` to carry a
token (`git_auth: job_token`, the default):

- by default `CI_JOB_TOKEN`. On the **included** project (the devkit mirror,
  each private task repo): *Settings → CI/CD → Job token permissions →
  Authorized groups and projects*, add the consuming projects — adding their
  top-level group is a one-off. The job token carries the permissions of the
  user who runs the pipeline, who must be able to read that project.
- or a CI/CD variable `DEVKIT_GIT_TOKEN` (group access token or deploy token
  with `read_repository`, plus `DEVKIT_GIT_USER` for a deploy token's
  username), set once on the group: no allowlist to maintain, one secret to
  rotate.
- `git_auth: none` sends no credentials. Use it when everything included is
  public and the project is not in the allowlist: GitLab rejects a job token
  outside the allowlist even for a public project.

`include: component:` is checked separately: the user running the pipeline
must be able to read the components project.

**GitHub** — `github.token` only reads the current repository. Pass a token
with read access to the private repositories as the `git-token` secret of the
reusable workflows (or input of the action); the generated `ci.yml` forwards a
`DEVKIT_GIT_TOKEN` repository/organization secret when it exists.

**Locally** — your usual git credentials (credential helper, `glab auth
setup-git`, `gh auth setup-git`) are used.

**Renovate** needs read access too: a `hostRules` entry for your GitLab host
to look up devkit tags.

## GitLab CI/CD Catalog

Components must live in a GitLab project of the instance that includes them.
devkit is developed here and mirrored to GitLab:

1. Create the GitLab project (e.g. `gitlab.com/wihrt/devkit`), set a
   description, and turn on *Settings → General → Visibility → CI/CD Catalog
   project*.
2. Create a project access token (role Maintainer, scope `write_repository`).
3. On GitHub, add the repository variable `GITLAB_MIRROR`
   (`gitlab.com/wihrt/devkit.git`) and the secret `GITLAB_TOKEN`.

`mirror-gitlab.yml` then pushes `main` and tags, the release workflow pushes
release tags, and the GitLab pipeline publishes each tag to the catalog. A
self-managed GitLab gets its own mirror the same way.

## Developing devkit

```sh
mise install
mise run check        # the hooks, and the acceptance tests when the diff touches the template
mise run check full   # lint + test:template (acceptance tests of the Copier template)
```

`mise run check full` is also what CI runs, plus `cog check` on pull requests.

Further notes: [docs/README.md](docs/README.md) describes the repository, [MISE.md](MISE.md) lists its tasks, and [docs/mise-includes.md](docs/mise-includes.md) records how mise
includes actually behave (first checked against mise 2026.10; devkit pins 2026.11.10 and its acceptance tests exercise the includes).

## Roadmap

kustomize brick, a shared build cache for the image (`BUILDER`, `IMAGE_CACHE_REF`), Java,
PHP.
