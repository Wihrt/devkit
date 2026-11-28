# DevKit, socle d'un nouveau projet — plan d'implémentation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (via `stacked-tdd-mr`) to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `copier copy --trust gh:Wihrt/devkit <projet>` rend un Hello World Go ou Python reconnu par le harnais, vert sur `mise run check`, dont la CI publie image et chart et, en option, écrit dans un dépôt GitOps.

**Architecture:** les briques `mise/<brique>/` portent outils et tâches communs, inclus par `git::` au tag ; Copier écrit dans le projet ce qui dépend de lui (agrégats, `test:container`, mutation Python et Helm, squelette hexagonal, Dockerfile, compose, chart). La CI se réduit à trois composants réutilisables : `check`, `publish`, `gitops`. Les tests d'acceptation de DevKit rendent le template et lancent les commandes dans le projet rendu.

**Tech Stack:** mise ≥ 2026.11.10, Copier 9, pytest (tests d'acceptation de DevKit), Go, Python (uv, FastAPI, uvicorn), Helm 4, Docker + Compose, GitHub Actions, GitLab CI, yq, trivy, harnais de `Wihrt/mise`.

**Spec:** `docs/superpowers/specs/2026-11-28-socle-projet-design.md`.

## Global Constraints

- Un job de CI lance `mise run <tâche>`, rien d'autre ; aucune tâche ne lit `$CI`.
- Noms de tâches : `lint:go`, `test:go`, `lint:py`, `test:py`, `test:container`, `test:helm`, `lint:k8s`, `lint:docker`, `lint:compose`, `mutation:go`, `mutation:py`, `mutation:helm:<chart>`, `build:image`, `scan:image`, `publish:image`, `publish:helm`, `deploy:gitops`, `setup`, `hook:commit-msg`.
- Rapports : `.tdd/junit.xml` (unitaires et architecture), `.tdd/container.xml`, `.tdd/helm.xml`, `.tdd/cover/go.txt`, `.tdd/cover/py.lcov`. Chaque tâche de test écrit un rapport qui lui est propre.
- Noms de tests du socle : `TestARC001_…` à `TestARC003_…`, `TestFAC001_…` à `TestFAC005_…` (Go) ; `test_ARC001_…`, `test_FAC001_…` (Python).
- Versions d'outils : celles de `claude/skills/repo-tooling/templates/` et de `.config/mise.toml` de `Wihrt/mise` au jour du travail, épinglées exactement.
- Variables des tâches de publication : `IMAGE_REPOSITORY`, `VERSION`, `REGISTRY_USERNAME`, `REGISTRY_PASSWORD`, `HELM_REGISTRY`, `GITOPS_REPO`, `GITOPS_FILE`, `GITOPS_KEY`, `GITOPS_BRANCH`, `GITOPS_TOKEN`.
- Mutation : référence `MUTATION_BASE` absente du dépôt → tout le code est muté. Jamais de sortie 0 sans mutant faute de base.
- Actions GitHub épinglées par sha de commit ; `zizmor` et `actionlint` verts.
- Règle des scripts : bash enchaîne ; ce qui décide un résultat est en Python avec tests.
- Une tâche du plan = une branche = une MR, empilées. Ordre des commits d'une branche : `docs`, `chore(tooling)`, `test(<slug>): acceptance`, `feat(<slug>)`.
- Aucun code de test d'acceptation dans ce plan : l'acceptance-writer l'écrit depuis les critères de la spec.

## Review Focus

1. `project_name` avec un tiret (`mon-app`) : le paquet Python est `mon_app`, le chart et l'image gardent `mon-app`, `check` reste vert (tâche 4).
2. `scaffold=non` : seuls les fichiers d'outillage sont écrits, aucun `cmd/`, `src/`, `Dockerfile`, `charts/` (tâche 2).
3. Propriétaire GitHub avec majuscules (`Wihrt`) : les registres par défaut sont en minuscules, GHCR refuse le reste (tâche 6).
4. `GITOPS_TOKEN` n'apparaît ni dans la sortie de `deploy:gitops` ni dans le commit (tâche 7).
5. Dépôt de chart seul (`stack=none`, `chart=oui`) : `check` et `publish:helm` marchent sans image ni Dockerfile (tâches 5 et 6).

---

### Task 1: DevKit suit son propre standard

**Critères :** aucun. **Mode :** sans test, `chore(tooling)`. **Slug :** tooling.

**Files:**
- Create: `docs/adr/0001-…`, `docs/adr/0002-devkit-est-la-source-des-fichiers-d-un-projet.md` (les trois décisions de la section « Décisions à consigner » de la spec ; statut `Proposed`), `.adr-dir`.
- Modify: `mise/base/mise.toml` : outils prek, gitleaks, cocogitto, typos, editorconfig-checker, node, jq, actionlint, zizmor ; `[env]` `RENOVATE_VERSION`, `MUTATION_BASE`, `MUTATION_FULL` (formes de `templates/mutation-go.toml`). Le hook `enter` reste.
- Modify: `mise/base/tasks.toml` : `setup` (remplace `setup:hooks`), `lint:secrets`, `lint:typos`, `lint:editorconfig`, `lint:renovate`, `lint:actions` (actionlint puis zizmor), `hook:commit-msg`. `lint:prek` supprimé.
- Modify: `mise.toml` (DevKit) : `adr-tools`, `go`, harnais (`"go:github.com/Wihrt/mise/harness/cmd/harness"` à un commit épinglé), uv ; tâches `lint`, `test` (`depends = ["test:*"]`), `check` (`lint`, `test` ; pas de `mutation` : DevKit n'a pas de code de production), `test:template` = `uv run pytest tests/acceptance --junitxml=.tdd/junit.xml`.
- Create: `pyproject.toml` (groupe `dev` : pytest, pyyaml), `uv.lock`, `tests/acceptance/conftest.py` vide de tests, `cog.toml`, `_typos.toml`, `.editorconfig`.
- Modify: `.pre-commit-config.yaml` : celui de `repo-tooling` (hooks `mise run <tâche>`, commit-msg, pre-push `mise run test`).
- Modify: `.github/workflows/ci.yml` : un job `check` (historique complet, `mise run check`, `cog check` sur la MR), actions par sha. `mise-tasks/test/template` supprimé.
- Modify: `.gitignore` : `.tdd/`.

**Interfaces:**
- Produces: tâches `base` aux noms ci-dessus ; `mise run test:template` ; binaire `harness` dans le PATH de mise.

- [ ] **Step 1:** implementer : `docs(adr)` puis `chore(tooling)`.
- [ ] **Step 2:** `mise run check` trois fois de suite et `prek run --all-files` : code 0, sorties citées.

### Task 2: outillage généré et CI `check`

**Critères :** GAB-002 (profils `stack=none` avec `chart=non`, `ci=github` et `ci=gitlab`), GAB-006. **Mode :** atdd. **Tâche de test :** `test:template`. **Slug :** outillage.

**Files:**
- Modify: `copier.yml` : questions de la spec (`stack`, `chart`, `ci` choix unique, `image_registry`, `chart_registry`, `gitops*`, `scaffold`) ; réponse cachée `devkit_local_path` (défaut vide) : non vide, les includes du `mise.toml` rendu sont des chemins locaux absolus au lieu de `git::` (les tests d'acceptation s'en servent ; une seule épreuve rend en `git::`) ; `_tasks` : `git init`, `mise trust`, `mise install`.
- Modify: `template/mise.toml.jinja` : includes de `base` et des briques de la pile ; agrégats `lint`, `fmt`, `test`, `mutation`, `check` selon la pile (sans pile ni chart : `lint` et `check = ["lint"]`).
- Modify: `template/.pre-commit-config.yaml.jinja`, `template/.gitignore.jinja`, `template/renovate.json.jinja`, `template/README.md.jinja` ; Create: `template/cog.toml`, `template/_typos.toml`.
- Create: `templates/check/template.yml`, `.github/workflows/check.yml` (réutilisable) : historique complet, `MUTATION_BASE=origin/<cible>`, `mise run check`, `cog check <premier commit>..HEAD` sur une MR ; GitLab : service Docker-in-Docker. Delete: `templates/{base,go,python,helm}/`, `.github/workflows/{base,go,python,helm}.yml`.
- Modify: les deux fichiers de CI du template : un appel au composant `check`.
- Modify: `renovate/*.json`, `README.md`, `docs/mise-includes.md` : nouvelles questions, nouveaux noms.
- Test: `tests/acceptance/conftest.py` (helper `render(tmp_path, **réponses) -> Path` qui lance `copier copy --trust --defaults` avec `devkit_local_path`, fait le premier commit et rend le dossier ; helper `run(projet, *cmd)`), `tests/acceptance/test_outillage.py`.

**Interfaces:**
- Consumes: tâches `base` (tâche 1).
- Produces: `render` et `run` pour toutes les tâches suivantes ; composant `check` ; réponses Copier aux noms de la spec.

- [ ] **Step 1:** acceptance-writer : `test_outillage.py`, `test_GAB002_*` (profils sans pile, deux forges, plus une épreuve rendue en `git::` sur le commit testé), `test_GAB006_*`, et Review Focus 2 (`scaffold=non`).
- [ ] **Step 2:** rouge vu : `mise run test:template`.
- [ ] **Step 3:** implementer.
- [ ] **Step 4:** `mise run check` : code 0.

### Task 3: squelette Go

**Critères :** GAB-001 à GAB-005, profil `stack=go`. **Mode :** atdd. **Tâche de test :** `test:template`. **Slug :** squelette-go.

**Files:**
- Modify: `mise/go/mise.toml`, `mise/go/tasks.toml` : gotestsum, govulncheck, gremlins ; `lint:go`, `fmt:go`, `test:go`, `mutation:go` (fragment `mutation-go.toml` + repli « base absente → tout »). `build:go` supprimé.
- Create: `mise/image/mise.toml`, `mise/image/tasks.toml` : hadolint ; `lint:docker`, `lint:compose`, `build:image` (`docker buildx build -t "$IMAGE_REPOSITORY:$VERSION" --load .`).
- Modify: `template/mise.toml.jinja` (pile go) : `[tasks.test]` avec le `run` de conversion `go tool covdata textfmt`, `test:container`, `dev`, `[env] IMAGE_REPOSITORY`.
- Create (template, `scaffold` et `stack=go`) : `cmd/server/main.go`, `internal/domain/`, `internal/app/`, `internal/adapters/http/` avec leurs tests unitaires, `tests/architecture/arch_test.go` (copie du gabarit `hexagonal-go`), `test/` (frontière, `//go:build container`, `TestMain` parent/enfant de `compose-dev`), `Dockerfile` (`ARG GO_COVER_FLAGS`, non root, sans shell), `compose.yaml`, `compose.cover.yaml`, `.dockerignore`, `.golangci.yml` (linters de `hexagonal-go`), `go.mod`. Delete: `main.go`, `main_test.go` du template.
- Test: `tests/acceptance/test_squelette_go.py`.

**Interfaces:**
- Consumes: `render`, `run` (tâche 2).
- Produces: service `app` du compose, `GET /hello` qui répond la valeur de `GREETING`, variables `PORT` et `GREETING` ; brique `image` (tâches 4 et 6) ; `build:image`.

- [ ] **Step 1:** acceptance-writer : `test_squelette_go.py`, un test par critère GAB-001 à GAB-005.
- [ ] **Step 2:** rouge vu.
- [ ] **Step 3:** implementer. Le squelette n'a que la bibliothèque standard (pas de `go.sum`).
- [ ] **Step 4:** `mise run check` : code 0 ; dans un projet rendu gardé, `harness gate coverage --task test --coverage .tdd/cover/go.txt` : dernière ligne citée.

### Task 4: squelette Python

**Critères :** GAB-001 à GAB-005, profil `stack=python`. **Mode :** atdd. **Tâche de test :** `test:template`. **Slug :** squelette-py.

**Files:**
- Modify: `mise/python/mise.toml`, `mise/python/tasks.toml` : uv, ruff, ty ; `install:py`, `lint:py`, `fmt:py`, `test:py` (`uv run pytest -q tests/unit tests/architecture --junitxml=.tdd/junit.xml`). `build:python` supprimé.
- Modify: `template/mise.toml.jinja` (pile python) : `[env] UV_PYTHON_PREFERENCE`, `[tasks.test]` avec le `run` `coverage combine` / `coverage lcov`, `test:container`, `mutation:py` (fragment `mutation-py.toml`, chemin `src/<python_package>`, repli « base absente → tout »), `dev`.
- Modify: `copier.yml` : `_tasks` ajoute `uv lock` pour la pile python.
- Create (template, `scaffold` et `stack=python`) : `src/<pkg>/{domain,app,adapters,entrypoints}/`, `composition.py`, `serve.py`, `tests/unit/`, `tests/architecture/test_architecture.py` (copie du gabarit `hexagonal-py`), `tests/container/` (fixture de session de `compose-dev`), `Dockerfile` (uv, `ARG COVERAGE`, non root), `compose.yaml`, `compose.cover.yaml`, `.coveragerc`, `.dockerignore`, `pyproject.toml` (groupes `test`, `cov`, `dev` ; `pytest-gremlins` ; pas de `testpaths`).
- Test: `tests/acceptance/test_squelette_py.py`.

**Interfaces:**
- Consumes: `render`, `run` ; brique `image` (tâche 3).
- Produces: même contrat que la tâche 3 (`app`, `GET /hello`, `PORT`, `GREETING`).

- [ ] **Step 1:** acceptance-writer : `test_squelette_py.py`, GAB-001 à GAB-005, et Review Focus 1 (`project_name=mon-app`).
- [ ] **Step 2:** rouge vu.
- [ ] **Step 3:** implementer.
- [ ] **Step 4:** `mise run check` : code 0 ; porte de couverture sur un projet rendu, `--coverage .tdd/cover/py.lcov` : dernière ligne citée.

### Task 5: chart

**Critères :** GAB-002 (profil `stack=none` avec `chart=oui`, et chart présent avec chaque pile), GAB-005 (mutation du chart). **Mode :** atdd. **Tâche de test :** `test:template`. **Slug :** chart.

**Files:**
- Modify: `mise/helm/mise.toml`, `mise/helm/tasks.toml` : helm-mutation-test ; `setup:helm` (plugin helm-unittest, version épinglée, idempotent), `lint:k8s` (l'actuel `test:helm`), `test:helm` (`helm unittest -t JUnit -o .tdd/helm.xml`, dépend de `setup:helm`), `build:helm` avec `--version $VERSION --app-version $VERSION` quand `VERSION` est posé.
- Modify: `template/mise.toml.jinja` : `mutation:helm:<projet>` (fragment `mutation-helm.toml`, repli « base absente → tout »), `[env] HELM_REGISTRY`.
- Modify (template, `chart=oui`) : `charts/<projet>/` : Deployment restricted-PSS avec `PORT` et `GREETING`, Service, `values.yaml` (`image.repository` = `image_registry`, `image.tag` vide → `appVersion`), `tests/*_test.yaml`.
- Test: `tests/acceptance/test_chart.py`.

**Interfaces:**
- Consumes: `render`, `run`.
- Produces: `build:helm`, `publish:helm` lisant `VERSION` et `HELM_REGISTRY` ; valeur `image.repository`.

- [ ] **Step 1:** acceptance-writer : `test_chart.py` (GAB-002 et GAB-005 sur le chart, Review Focus 5 côté `check`).
- [ ] **Step 2:** rouge vu.
- [ ] **Step 3:** implementer.
- [ ] **Step 4:** `mise run check` : code 0.

### Task 6: publication de l'image et du chart

**Critères :** PUB-001, PUB-002. **Mode :** atdd. **Tâche de test :** `test:template`. **Slug :** publication.

**Files:**
- Modify: `mise/image/mise.toml`, `mise/image/tasks.toml` : trivy ; `scan:image` (`trivy image --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 "$IMAGE_REPOSITORY:$VERSION"`), `publish:image` (connexion si `REGISTRY_USERNAME` et `REGISTRY_PASSWORD` sont posés, puis `docker push`).
- Create: `templates/publish/template.yml`, `.github/workflows/publish.yml` : `main` → `VERSION=sha-<7>` : `build:image`, `scan:image`, `publish:image` ; tag `X.Y.Z` → idem puis `publish:helm` ; après `check` ; identifiants de la forge par défaut, `REGISTRY_*` sinon.
- Modify: `copier.yml` : défauts de `image_registry` et `chart_registry` en minuscules. Les deux fichiers de CI du template appellent `publish`. `template/README.md.jinja` : secrets à poser pour un autre registre.
- Test: `tests/acceptance/test_publication.py` (registre `registry:2` local lancé par une fixture).

**Interfaces:**
- Consumes: `build:image` (tâche 3), `build:helm`, `publish:helm` (tâche 5).
- Produces: composant `publish`, que `gitops` suit.

- [ ] **Step 1:** acceptance-writer : `test_publication.py`, PUB-001 (go et python), PUB-002, Review Focus 3 et 5 (`publish:helm` sur un chart seul).
- [ ] **Step 2:** rouge vu.
- [ ] **Step 3:** implementer.
- [ ] **Step 4:** `mise run check` : code 0.

### Task 7: GitOps

**Critères :** GIT-001, GIT-002, GIT-003. **Mode :** atdd. **Tâche de test :** `test:template`. **Slug :** gitops.

**Files:**
- Create: `mise/gitops/mise.toml` (yq), `mise/gitops/tasks.toml` : `deploy:gitops` selon la section du même nom de la spec ; le jeton passe par `GIT_CONFIG_*` (`insteadOf`), jamais dans l'URL affichée ni dans le dépôt cloné.
- Create: `templates/gitops/template.yml`, `.github/workflows/gitops.yml` : sur tag, après `publish`, `mise run deploy:gitops`.
- Modify: `template/mise.toml.jinja` (`gitops=oui`) : include de la brique, `[env]` `GITOPS_REPO`, `GITOPS_FILE`, `GITOPS_KEY`, `GITOPS_BRANCH` ; fichiers de CI : appel à `gitops` ; README généré : `GITOPS_TOKEN`.
- Test: `tests/acceptance/test_gitops.py` (dépôt git nu local ; `GITOPS_REPO` en chemin local).

**Interfaces:**
- Consumes: `render`, `run` ; `VERSION`.

- [ ] **Step 1:** acceptance-writer : `test_gitops.py`, GIT-001 à GIT-003, Review Focus 4.
- [ ] **Step 2:** rouge vu.
- [ ] **Step 3:** implementer.
- [ ] **Step 4:** `mise run check` : code 0.

### Task 8: `Wihrt/mise` renvoie à DevKit

**Critères :** aucun. **Mode :** sans test, « no behaviour change ». **Slug :** renvoi-devkit. **Dépôt :** `Wihrt/mise`, après la fusion de la pile DevKit et son premier tag.

**Files:**
- Modify: `claude/skills/repo-tooling/SKILL.md` : nouveau dépôt → `copier copy --trust gh:Wihrt/devkit` ; dépôt existant → includes des briques DevKit et fichiers de `template/` ; la phrase « inline only, never `mise-tasks/` files » retirée ; les règles restent.
- Delete: `claude/skills/repo-tooling/templates/` sauf `monorepo.toml`.
- Modify: `claude/skills/hexagonal-go/SKILL.md`, `hexagonal-py/SKILL.md`, `stack-go-app/SKILL.md`, `stack-py-app/SKILL.md`, `compose-dev/SKILL.md`, `stacked-tdd-mr/templates/socle-application.md` : les chemins de gabarits pointent vers `template/` de DevKit au tag. Delete: `hexagonal-go/templates/arch_test.go`, `hexagonal-py/templates/test_architecture.py`.
- Modify: les tests `harness/acceptance/mutation_*_test.go` et `monorepo_tooling_test.go` qui lisent les templates supprimés : ils prennent les fragments dans DevKit au tag, ou restent sur `monorepo.toml`. Si un de ces tests ne peut pas suivre, arrêter et le dire.

- [ ] **Step 1:** implementer, commit `docs(renvoi-devkit): …`.
- [ ] **Step 2:** `mise run check` : code 0.

---

## Hors plan, à faire par l'utilisateur

- Fermer les PR Renovate #1 à #10 de DevKit quand la tâche 1 est fusionnée (versions reprises).
- Fusionner la PR release-please après la tâche 7 : premier tag DevKit, requis par la tâche 8.
- Sur le premier projet réel de chaque forge : prouver les quatre points de « Ce qui ne se prouve qu'en vrai » de la spec.
