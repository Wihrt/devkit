# devkit documentation

## What devkit does

devkit is the shared base of the projects that follow the `Wihrt/mise` tooling
standard. It is not an application: it ships files that projects include or
copy.

| Part | Role |
|---|---|
| `mise/<brick>/` | mise bricks: tools and env (`mise.toml`), tasks (`tasks.toml`), included by a project at a tag |
| `template/`, `copier.yml` | the Copier template that creates and updates a project |
| `.github/workflows/{check,publish,gitops}.yml`, `action.yml` | reusable GitHub workflows and action |
| `templates/` | GitLab CI/CD components |
| `renovate/` | Renovate presets |

The [main README](../README.md) is the user guide: starting a project, the list
of tasks, overriding a brick, private repositories.

## How it is built

- The repository declares what it is in `stack.toml`: no application tool
  (`tools = []`), since the `go.mod`, `Dockerfile` and `Chart.yaml` files under
  `template/` are sources of the template, not of devkit.
- devkit includes its own `base` brick from the working tree (`mise.toml`). The
  tasks that only concern devkit are files under `mise-tasks/`.
- The acceptance tests (`tests/acceptance`) render the template, then run the
  tasks of the generated project. They are the only suite of the repository.
- A release is one tag for every part, cut by release-please.

## How to run it

```sh
mise install
mise run check          # lint hooks, and the acceptance tests when the diff touches their sources
mise run check full     # everything, as CI does
mise run docs:mise      # regenerate MISE.md after a change of a task
```

The acceptance tests need Docker and network access: container registries
(`ghcr.io`, `gcr.io`, `docker.io`), language package registries and
`vuln.go.dev`. One test includes the bricks from GitHub at the current commit:
it is skipped until that commit is pushed, and `check full` refuses a skipped
test, so push the branch before running it. When `GITHUB_TOKEN` is set but
`api.github.com` cannot be reached, set `ZIZMOR_OFFLINE=true`.

## Further reading

- [`MISE.md`](../MISE.md): the mise tasks of this repository, generated.
- [mise includes](mise-includes.md): how mise includes behave, as checked.
- [Decision records](adr/): why devkit is built this way.
- [Specs and plans](superpowers/): the design of each lot (in French).
