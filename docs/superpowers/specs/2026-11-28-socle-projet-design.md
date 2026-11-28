# DevKit, socle d'un nouveau projet

Date : 2026-11-28. Statut : proposé. ADR : à écrire à l'approbation, sous `docs/adr/` de DevKit (voir « Décisions à consigner »).

## Intention

Créer un projet doit se réduire à `copier copy gh:Wihrt/devkit <projet>`. Le résultat est un Hello World que le harnais de `Wihrt/mise` reconnaît tel quel, qui porte déjà tous les garde-fous (test d'architecture, tests de frontière, couverture, mutation, hooks, CI) et dont la CI publie l'image et le chart. Le but est de livrer vite parce que le code est blindé dès le premier commit, pas après une MR `chore(tooling)` écrite à la main.

Aujourd'hui deux standards vivent côte à côte sans se connaître :
- DevKit (2 commits, 13 et 15 octobre 2026, aucun tag) : briques mise incluses par `git::`, CI réutilisable, Copier.
- `Wihrt/mise`, skill `repo-tooling` et skills de pile : le standard que le harnais attend, copié à la main depuis `claude/skills/repo-tooling/templates/`.

Écarts constatés le 2026-11-28 (lecture des deux dépôts) : DevKit n'a ni `check`, ni mutation, ni rapports `.tdd/`, ni `cog`, `typos`, `editorconfig-checker` ; ses tâches Python s'appellent `*:python` et non `*:py` ; son squelette Go (`main.go` à la racine) sort en `stack=none` de `harness local stack` ; il ne construit aucune image.

## Objectifs

- Un projet généré (Go ou Python) est reconnu par `harness local stack` et passe `mise run check` et la porte de couverture sans une ligne écrite à la main.
- Les noms de tâches, les rapports et la disposition des fichiers sont ceux que `repo-tooling`, `stack-go-app`, `stack-py-app` et `hexagonal-*` décrivent.
- La CI générée (GitHub Actions ou GitLab CI, au choix) publie l'image et le chart sur le registre de la forge, ou sur un autre registre indiqué à Copier.
- En option, la CI met à jour une clé d'un fichier d'un dépôt GitOps par un commit direct.
- Une seule source : ce qu'un projet reçoit vient de DevKit ; `repo-tooling` garde les règles et renvoie à DevKit pour les fichiers.

## Non-objectifs

- Le monorepo (plusieurs services, `config_roots`) : Copier génère un service à la racine. Le fragment `monorepo.toml` reste dans `Wihrt/mise`.
- Le déploiement sur un cluster par la CI : on s'arrête à la publication, plus l'écriture GitOps en option.
- La création du tag de version : la CI réagit à un tag `X.Y.Z` poussé ; qui le pousse (à la main, `cog bump`) est laissé au projet.
- `harness gate coverage` dans la CI du projet généré : la porte reste un outil du poste et du flux `stacked-tdd-mr`. La CI du projet lance `mise run check`.
- D'autres piles (OpenTofu, Ansible, Java, PHP, kustomize) et d'autres registres par défaut que GHCR et le registre GitLab.
- Un projet Go et Python à la fois à la racine.

## Anti-objectifs

- Un faux vert : un `check` qui passe sur le squelette sans avoir lancé le test d'architecture, les tests de frontière ou un seul mutant.
- Deux sources : un fichier de projet qui existe à la fois dans `template/` de DevKit et dans les templates de `repo-tooling`.
- De la logique dans le YAML de CI : un job lance `mise run <tâche>`, rien d'autre.

## Contraintes

- `include` de mise ne porte pas de tâche, `task_config.includes` oui, avec `experimental = true` pour `git::` (`docs/mise-includes.md`).
- Une dépendance joker sans tâche correspondante est une erreur (`depends = ["test:*"]` sans tâche `test:`) : les agrégats ne peuvent pas vivre dans une brique partagée, Copier les écrit selon la pile.
- `harness local stack` (`Wihrt/mise`, `harness/internal/domain/layout/layout.go`) : `go.mod` et `cmd/` ou `internal/` → `stack-go-app` ; `pyproject.toml` et `src/` → `stack-py-app` ; `Dockerfile` → `image=yes`.
- La porte de couverture lit `.tdd/cover/go.txt` ou `.tdd/cover/py.lcov`, que le `run` de `[tasks.test]` écrit après les `test:*` (`stack-go-app`, `stack-py-app`).
- Noms de tests : `TestARC001_…` / `test_ARC001_…`, de même pour `FAC` (`hexagonal-go`, `hexagonal-py`, `socle-application.md`).
- `test:container` démarre le produit par Compose : Docker est requis sur le poste et en CI. Runners GitHub hébergés : fourni. GitLab : non vérifié (Docker-in-Docker ou socket).
- Les composants GitLab ne s'incluent que depuis la même instance : le miroir GitLab de DevKit doit exister (README, « GitLab CI/CD Catalog »). Non vérifié qu'il est en place.
- `Wihrt/mise` et `Wihrt/devkit` sont publics (vérifié le 2026-11-28) : la CI de DevKit peut construire le harnais sans jeton.
- Règle des scripts (`CLAUDE.md` de `Wihrt/mise`) : un script bash enchaîne des commandes ; s'il décide un résultat, il passe en Python ou Go avec des tests.

## Approches

1. **Tout par include.** Le projet n'a qu'un `mise.toml` de quelques lignes. Mise à jour par un tag. Écartée : les tâches qui connaissent le projet (paquet Python à muter, une tâche de mutation par chart, binaire à instrumenter) devraient toutes passer par des variables d'environnement.
2. **Tout généré par Copier.** Conforme à la règle « inline only » de `repo-tooling`. Écartée : chaque évolution est une fusion à trois voies sur un gros `mise.toml`.
3. **Mixte (retenue).** Les briques DevKit portent ce qui est identique partout ; Copier écrit dans le projet ce qui dépend de lui. La règle « tâches inline seulement » de `repo-tooling` est levée (décision de l'utilisateur, 2026-11-28).

## Conception

### Questions de Copier

| Question | Valeurs | Défaut |
|---|---|---|
| `project_name` | minuscules, chiffres, tirets | — |
| `stack` | `go`, `python`, `none` | — |
| `scaffold` | oui / non (posée avant `chart`) | oui |
| `chart` | oui / non | oui si `stack` ≠ `none` et `scaffold` ; sans squelette, non sauf réponse explicite |
| `ci` | `github`, `gitlab` | `gitlab` |
| `github_owner` | propriétaire GitHub (posée seulement avec `ci=github`) | `wihrt` ; mis en minuscules dans les registres par défaut |
| `image_registry` | dépôt d'image sans tag | GitHub : `ghcr.io/<propriétaire>/<projet>` ; GitLab : `$CI_REGISTRY_IMAGE` |
| `chart_registry` | `oci://…` | GitHub : `oci://ghcr.io/<propriétaire>/charts` ; GitLab : `oci://$CI_REGISTRY_IMAGE/charts` |
| `gitops` | oui / non | non |
| `gitops_repo`, `gitops_file`, `gitops_key`, `gitops_branch` | URL https, chemin, chemin yq simple, branche | —, —, —, `main` |

`stack` remplace le choix multiple `stacks` ; `ci` devient un choix unique (le registre par défaut en dépend). `python_package` (toute pile Python, avec ou sans squelette : c'est lui que `mutation:py` mute), `go_module` (seulement avec le squelette Go), `gitlab_component_path`, `devkit_repo` restent. `python_version` est supprimée : le squelette Python est fixé à 3.13 (l'interpréteur de l'image distroless), sans squelette aucun `.python-version` n'est écrit. `stack=none` avec `chart=oui` (réponse explicite) donne un dépôt de chart seul. `image_registry` n'est demandé que si `stack` ≠ `none`, `chart_registry` que si `chart`.

Validateurs : `project_name` (minuscules, chiffres, tirets) ; `image_registry`, `chart_registry`, `gitops_repo`, `gitops_file`, `gitops_branch` refusent guillemet, antislash et accolade, parce que les réponses sont recopiées telles quelles dans du Tera, du TOML ou du YAML ; `gitops_key` doit être un chemin simple, `^(\.[A-Za-z0-9_-]+(\[[0-9]+\])*)+$`. Réponses cachées, jamais posées : `devkit_ref` (vaut `_commit`), `devkit_github` (`Wihrt/devkit`), `devkit_local_path` (vide ; non vide, les includes lisent les briques d'une copie locale, pour les tests d'acceptation).

### Ce que portent les briques (identique partout)

| Brique | Outils (épinglés) | Tâches |
|---|---|---|
| `base` | prek, gitleaks, cocogitto, typos, editorconfig-checker, node, jq, actionlint, zizmor ; `[env]` `RENOVATE_VERSION`, `MUTATION_BASE`, `MUTATION_FULL` | `setup`, `lint:secrets`, `lint:typos`, `lint:editorconfig`, `lint:renovate`, `lint:actions`, `hook:commit-msg` |
| `go` | go, golangci-lint, gotestsum, govulncheck, gremlins | `lint:go` (golangci-lint, `go mod tidy -diff`, govulncheck), `fmt:go`, `test:go` (gotestsum, `.tdd/junit.xml`, `-count=1`), `mutation:go` |
| `python` | uv, ruff, ty | `install:py`, `lint:py` (ruff, `ty check src`), `fmt:py`, `test:py` (`tests/unit` et `tests/architecture`, `.tdd/junit.xml`) |
| `helm` | helm, kubeconform, helm-docs, helm-mutation-test, yq ; `[env]` `CHARTS_DIR`, `HELM_DIST_DIR`, `HELM_PLUGINS` (le `.helm/` du dépôt) et `HELM_UNITTEST_VERSION` | `setup:helm` (installe le plugin helm-unittest à version épinglée), `deps:helm`, `lint:helm`, `lint:k8s` (rendu → kubeconform, l'actuel `test:helm`), `test:helm` (helm-unittest, `.tdd/helm.xml`), `docs:helm`, `build:helm` (empaquette une copie dont `image.repository` vient de `IMAGE_REPOSITORY` quand il est posé), `publish:helm` |
| `image` (nouvelle) | hadolint, trivy | `lint:docker`, `lint:compose`, `build:image`, `scan:image` (`trivy image`), `publish:image` (dépend de `build:image` ; refuse un `IMAGE_REPOSITORY` sans hôte de registre) |
| `gitops` (nouvelle) | yq ; `[env]` `GITOPS_BRANCH=main` | `deploy:gitops` |

- Les tâches `*:python` sont renommées `*:py`. `setup:hooks` devient `setup`.
- Les versions sont celles de `claude/skills/repo-tooling/templates/` et de `.config/mise.toml` de `Wihrt/mise` au jour du travail ; mise lui-même passe à une version ≥ 2026.11.10. Les PR Renovate ouvertes de DevKit deviennent sans objet.
- Le contenu des hooks et des tâches `base` est repris tel quel des templates de `repo-tooling`. Les tâches `mutation:*` aussi, à une différence près : quand la référence `MUTATION_BASE` n'existe pas dans le dépôt (projet tout juste généré, sans `origin`), elles mutent tout le code, comme avec `MUTATION_FULL=1`. Jamais de sortie 0 sans mutant faute de base : en mode complet ou sans base, le verdict exige au moins un mutant (Python, helm et Go ; en mode diff avec une base présente, zéro mutant est permis). L'agrégat est `mutation:**` et non `mutation:*`, car `*` s'arrête au `:` et manquerait `mutation:helm:<chart>`. C'est ce qui fait que `mise run check` juge le squelette dès le premier commit.
- `scan:image` est `trivy image --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1` : une vulnérabilité haute ou critique qui a un correctif bloque la publication ; les autres sont affichées.
- `build:image`, `publish:image`, `publish:helm`, `deploy:gitops` ne lisent que des variables explicites, jamais `$CI` : `IMAGE_REPOSITORY`, `VERSION`, `REGISTRY_USERNAME`, `REGISTRY_PASSWORD`, `HELM_REGISTRY`, `GITOPS_REPO`, `GITOPS_FILE`, `GITOPS_KEY`, `GITOPS_BRANCH`, `GITOPS_TOKEN`, `GITOPS_PROJECT`, `HELM_PLAIN_HTTP`. La CI les pose.
- Docker n'est pas un outil mise : `build:image` appelle `docker buildx build` du poste ou du runner.

### Ce que Copier écrit dans le projet

- `mise.toml` : includes des briques de la pile au tag DevKit ; agrégats `lint`, `fmt`, `test`, `mutation`, `check` (`lint`, `test`, `mutation` ; `check` n'inclut `mutation` que pour Go, pour Python et pour un chart avec squelette ; sans pile ni chart : `lint` seul) ; le `run` de conversion de couverture de `[tasks.test]` ; `test:container` ; `dev` ; `mutation:py` avec le chemin du paquet ; `mutation:helm:<projet>` ; `[env]` `UV_PYTHON_PREFERENCE=managed` (Python), `IMAGE_REPOSITORY` et `HELM_REGISTRY` quand ils ne viennent pas de la CI, et les `GITOPS_*` dont les valeurs par défaut sont les réponses (l'environnement l'emporte).
- `.pre-commit-config.yaml` de `repo-tooling` : hooks `mise run <tâche>`, `default_stages`, commit-msg, `mise run test` en pre-push.
- `.editorconfig`, `cog.toml`, `_typos.toml`, `.gitignore` (`.tdd/`, `bin/`, `dist/`), `renovate.json`, et avec `ci=github` `.github/zizmor.yml` (exception `ref-pin` pour les workflows de DevKit, référencés par tag).
- Le fichier de CI de la forge choisie : quelques lignes qui appellent les composants ou workflows réutilisables de DevKit au tag, avec leurs entrées (registres, `gitops`). La logique reste dans DevKit. Le `ci.yml` GitHub transmet les secrets `DEVKIT_GIT_TOKEN`, `REGISTRY_*` et `GITOPS_TOKEN` et filtre les tags par `[0-9]+.[0-9]+.[0-9]+`.
- Les fichiers de verrou : Copier lance en `_tasks` `git init`, `mise trust`, `mise install`, puis `uv lock` (Python). `copier copy` demande donc `--trust`, et mise sur le poste ; le README le dit. Le squelette Go n'a que la bibliothèque standard : pas de `go.sum`.
- Avec `scaffold` : le squelette ci-dessous. Sans `scaffold` : seulement l'outillage (projet existant).

### Squelette Go (`stack=go`)

```
cmd/server/main.go                 racine de composition : lit PORT et GREETING, assemble, sert, s'arrête sur SIGTERM
cmd/server/main_test.go            la racine de composition, testée en unitaire et mutée
internal/domain/                   la salutation (valeur, règle)
internal/app/                      le cas d'usage « saluer »
internal/adapters/http/            le handler GET /hello
tests/architecture/arch_test.go    ARC-001 à ARC-003 (gabarit hexagonal-go)
test/                              tests de frontière, //go:build container : FAC-001 à FAC-005, GET /hello
Dockerfile                         multi-étapes, ARG GO_COVER_FLAGS, utilisateur non root, image sans shell
compose.yaml, compose.cover.yaml   gabarit compose.go.yaml, sans service de base de données
.dockerignore, .golangci.yml, go.mod
```
Tests unitaires à côté du code (`cmd/server`, `internal/domain`, `internal/app`) : ce sont eux que `mutation:go` mesure.

### Squelette Python (`stack=python`)

```
src/<pkg>/domain/ app/ adapters/ entrypoints/ composition.py serve.py
tests/unit/                        ce que mutation:py mesure
tests/architecture/test_architecture.py   ARC-001 à ARC-003 (gabarit hexagonal-py)
tests/container/                   FAC-001 à FAC-005, GET /hello ; la fixture de session démarre le produit
Dockerfile                         multi-étapes, ARG COVERAGE ; image finale distroless
                                   gcr.io/distroless/python3-debian13:nonroot, constructeur python:3.13-slim,
                                   uv copié depuis ghcr.io/astral-sh/uv, dépendances par `uv export | uv pip install --target`
compose.yaml, compose.cover.yaml, .coveragerc, .dockerignore
ruff.toml, src/<pkg>/domain/ruff.toml
pyproject.toml (groupes dev, test, cov ; pytest-gremlins), .python-version, uv.lock
```
Service FastAPI + uvicorn, un processus, comme l'essai du 2026-11-18 décrit dans `stack-py-app`.

Dans les deux piles, `GREETING` est la variable obligatoire de FAC-002 : `GET /hello` répond avec sa valeur.

### Chart (`chart=oui`)

`charts/<projet>/` : Deployment conforme restricted-PSS (non root, `runAsUser`, `runAsGroup` et `fsGroup` à 10001, racine en lecture seule, `PORT` et `GREETING` en variables), Service, suites helm-unittest sous `tests/` ; le label de nom vaut par défaut le nom de la release. `image.repository` vaut `image_registry` seulement quand c'est un chemin d'hôte littéral ; avec `$CI_REGISTRY_IMAGE` ou pour un chart seul, c'est un espace réservé `registry.example.com/<projet>`, remplacé à l'empaquetage par `IMAGE_REPOSITORY` ; `image.tag` vide retombe sur `appVersion`. `build:helm` empaquette avec `--version $VERSION --app-version $VERSION` : le chart `X.Y.Z` déploie l'image `X.Y.Z` sans rien régler.

### CI

Les composants GitLab et workflows GitHub réutilisables par brique (`base`, `go`, `python`, `helm`) sont remplacés par trois, livrés par DevKit comme aujourd'hui, plus le générique `mise` existant :

| Job | Quand | Fait |
|---|---|---|
| `check` | chaque MR, chaque push sur `main`, chaque tag | historique complet, `MUTATION_BASE=origin/<cible>`, `mise run check`, puis `cog check <premier commit de la MR>..HEAD` sur une MR |
| `publish` | push sur `main` et tag, après `check` vert | `main` : `build:image`, `scan:image`, `publish:image` avec `VERSION=sha-<8>` (8 car. : `CI_COMMIT_SHORT_SHA` de GitLab en compte 8) ; tag `X.Y.Z` : idem avec `VERSION=X.Y.Z`, puis `publish:helm` |
| `gitops` | tag, après `publish`, si `gitops=oui` | `mise run deploy:gitops` |

Entrées de `publish` : `publish_image`, `publish_chart`, `image_repository`, `chart_registry`. GitHub publie quand `ref_type == tag` ou `ref_name == default_branch` ; `gitops` y dépend de `[check, publish]`. GitLab : `check` tourne sur chaque pipeline de branche, pas seulement `main` ; le job chart n'utilise que l'ordre des stages (pas de `needs`) ; le service Docker-in-Docker n'est posé que sur `check` et les jobs `-image`. Exception assumée à « rien d'autre » : la décision de `VERSION` et `cog check` vivent dans le YAML de CI.

- GitHub : identifiants du registre = `github.actor` / `github.token` avec `packages: write` ; actions épinglées par sha de commit.
- GitLab : `CI_REGISTRY_USER` / `CI_REGISTRY_PASSWORD` ; le job `check` et les jobs `-image` de `publish` demandent un service Docker-in-Docker.
- Autre registre : `REGISTRY_USERNAME` et `REGISTRY_PASSWORD` en secrets du projet, nommés dans le README généré.
- GitOps : `GITOPS_TOKEN` en secret du projet (écriture sur le dépôt GitOps), seule chose à régler à la main.
- La CI de DevKit elle-même passe à `mise run check`. Ses tests d'acceptation tournent sur les runners GitHub hébergés seulement (Docker et Compose fournis) ; la suite d'acceptation ne tourne sur aucun runner GitLab, miroir de DevKit compris : son `.gitlab-ci.yml` n'y lance que le lint (composant générique `mise`) et le job `release` du Catalogue. Le job `check` porte `UV_LOCKED=1`, dans le workflow GitHub comme dans le composant GitLab : un `uv.lock` périmé fait échouer le job au lieu d'être recalculé en silence.

### Compatibilité

Aucun projet connu n'a été généré depuis DevKit (aucun tag publié) : les réponses Copier et les noms de tâches changent sans migration.

### `deploy:gitops`

Clone `GITOPS_REPO` (branche `GITOPS_BRANCH`) avec `GITOPS_TOKEN`, refuse les caractères de contrôle, les chemins absolus, `..`, les liens symboliques et les clés non simples, ignore la configuration git ambiante (`GIT_CONFIG_GLOBAL=/dev/null`) et s'authentifie par un assistant d'identifiants posé via `GIT_CONFIG_*`, limité à l'hôte (le jeton n'est ni dans une URL ni dans une commande), vérifie que `GITOPS_KEY` existe dans `GITOPS_FILE`, y écrit `VERSION` avec yq, committe en tant que `devkit-gitops` `chore(deploy): <projet> <VERSION>` (le nom du projet vient de `GITOPS_PROJECT`) et pousse directement sur la branche (décision de l'utilisateur : pas de merge request). Valeur déjà égale : aucun commit, sortie 0. Clé absente : sortie non nulle qui nomme la clé, aucun commit (yq créerait sinon la clé en silence). Push refusé parce que la branche a avancé : le job échoue, on le relance ; pas de reprise automatique.

### Côté `Wihrt/mise`

Dernier lot. `repo-tooling` : nouveau dépôt → `copier copy` ; dépôt existant → inclure les briques DevKit et reprendre les fichiers de `template/`. Les règles (étapes, dépôt existant, preuves) restent ; `templates/` est supprimé sauf `monorepo.toml`. `hexagonal-go`, `hexagonal-py`, `stack-*`, `compose-dev` pointent vers les fichiers de `template/` de DevKit au lieu de leurs propres gabarits. La phrase « `[tasks.*]` inline only, never `mise-tasks/` files » est retirée.

## Lots, dans l'ordre

1. **Briques et outillage** : briques alignées, questions Copier, `mise.toml` / hooks / fichiers d'outillage générés, CI `check`. Critères GAB-002 (profils sans pile), GAB-006.
2. **Squelettes** Go, Python et chart reconnus par le harnais. Critères GAB-001 à GAB-005. Puis premier tag DevKit.
3. **Publication** : brique `image`, jobs `publish`. Critères PUB-001, PUB-002.
4. **GitOps** : brique `gitops`, job. Critères GIT-001 à GIT-003.
5. **`Wihrt/mise`** : `repo-tooling` et skills de pile renvoient à DevKit.

Une merge request par lot, empilées dans DevKit ; le lot 5 est une MR dans `Wihrt/mise`.

## Décisions à consigner (ADR)

- DevKit est la source des fichiers d'un projet ; `repo-tooling` n'en porte plus.
- Les tâches communes arrivent par `task_config.includes` ; la règle « inline only » est levée.
- La CI d'un projet est `check` → `publish` → `gitops`, plus de job par brique.

## Laissé au constructeur

- Décidé : pytest dans `tests/acceptance`, lancé par `mise run test` de DevKit (`test:template`) ; `mise-tasks/test/template` est supprimé.
- Décidé : le harnais vient d'un outil mise `go:` à un commit épinglé (`a2798c3`) de `github.com/Wihrt/mise/harness/cmd/harness`.
- Décidé : registre OCI local `mirror.gcr.io/library/registry:2@sha256:…` ; pour GIT, un dépôt nu local et un `git http-backend` en HTTPS.
- Le détail des Dockerfile, du handler et des suites helm-unittest, dans le respect des skills `dockerfile-restricted`, `k8s-restricted`, `twelve-factor`.

## Ce qui ne se prouve qu'en vrai

Aucun critère ne couvre ces points ; le premier projet réel sur chaque forge les prouve, et le dit dans sa MR :
- la publication sur GHCR et sur le registre GitLab avec les identifiants de la forge ;
- Docker-in-Docker sur un runner GitLab pour `test:container` et `build:image` (l'image `jdxcode/mise` n'a pas de client docker : limite connue du composant `check` sur GitLab) ;
- l'inclusion des composants depuis le miroir GitLab de DevKit ;
- le push sur un dépôt GitOps réel avec `GITOPS_TOKEN`.

## Critères d'acceptation

Frontière commune, sauf mention : le projet rendu par `copier copy` avec `scaffold=oui`, après son premier commit.

### GAB-001 — Le projet généré est reconnu par le harnais
- **Étant donné** un projet généré avec une pile
- **Quand** `harness local stack --repo .` est lancé à sa racine
- **Alors** la sortie est la ligne `. stack=<skill de la pile> image=yes`
- **Profils** : `stack=go` (`stack-go-app`), `stack=python` (`stack-py-app`)

### GAB-002 — `mise run check` est vert et laisse l'arbre propre
- **Étant donné** un projet généré, sans dépôt distant
- **Quand** `mise run check` est lancé
- **Alors**
  - la commande sort avec le code 0
  - avec une pile ou un chart, le rapport de mutation compte au moins un mutant tué
  - `git status --porcelain` est vide
- **Profils** : `stack=go`, `stack=python`, `stack=none` avec chart, `stack=none` sans chart ; `ci=github` pour les profils avec pile ou chart, `ci=gitlab` pour le profil sans pile seulement

### GAB-003 — Le socle d'application est exécuté
- **Étant donné** un projet généré avec une pile, après `mise run test`
- **Quand** les rapports sous `.tdd/` sont lus
- **Alors**
  - `.tdd/junit.xml` porte un test réussi pour chacun de ARC-001, ARC-002, ARC-003
  - `.tdd/container.xml` porte un test réussi pour chacun de FAC-001 à FAC-005
- **Profils** : `stack=go`, `stack=python`

### GAB-004 — Une violation d'architecture fait échouer `check`
- **Étant donné** un projet généré où un fichier du domaine importe une bibliothèque tierce absente de la liste permise
- **Quand** `mise run check` est lancé
- **Alors**
  - la commande sort avec un code non nul
  - la sortie nomme le test de ARC-001
- **Profils** : `stack=go`, `stack=python`

### GAB-005 — La couverture et la mutation jugent le squelette
- **Étant donné** un projet généré avec une pile
- **Quand** `harness gate coverage --task test --coverage <rapport de la pile>` (`.tdd/cover/go.txt` ou `.tdd/cover/py.lcov`) puis `MUTATION_FULL=1 mise run mutation` sont lancés
- **Alors**
  - la porte de couverture finit par `PASS`
  - la mutation sort avec le code 0
  - le rapport de mutation compte au moins un mutant tué
- **Profils** : `stack=go`, `stack=python` ; le chart, pour la mutation seule

### GAB-006 — Un message de commit non conventionnel est refusé
- **Étant donné** un projet généré, après `mise run setup`
- **Quand** un commit est tenté avec le message `mise à jour`
- **Alors** le commit n'est pas créé

### PUB-001 — L'image publiée est celle de l'application
- **Étant donné** un projet généré avec une pile, un registre OCI local, `IMAGE_REPOSITORY` pointant dessus et `VERSION=1.2.3`
- **Quand** `mise run publish:image` est lancé
- **Alors**
  - le registre porte l'image sous le tag `1.2.3`
  - un conteneur lancé depuis cette image tirée du registre, avec `GREETING=bonjour`, répond `bonjour` sur `GET /hello`
- **Frontière** : registre OCI local
- **Profils** : `stack=go`, `stack=python`

### PUB-002 — Le chart publié déploie l'image de la même version
- **Étant donné** le même registre, `HELM_REGISTRY` pointant dessus et `VERSION=1.2.3`
- **Quand** `mise run publish:helm` est lancé, puis le chart `1.2.3` tiré du registre est rendu sans valeur
- **Alors** l'image du Deployment rendu est `<IMAGE_REPOSITORY>:1.2.3`
- **Frontière** : registre OCI local, rendu Helm

### GIT-001 — La clé est mise à jour par un commit direct
- **Étant donné** un dépôt git local dont le fichier YAML porte la clé visée à `0.0.1`, d'autres clés et un commentaire, et `VERSION=1.2.3`
- **Quand** `mise run deploy:gitops` est lancé
- **Alors**
  - la branche visée du dépôt a exactement un commit de plus
  - la clé visée vaut `1.2.3`
  - les autres clés et le commentaire sont inchangés
- **Frontière** : dépôt git local

### GIT-002 — Une version déjà en place ne crée pas de commit
- **Étant donné** le même dépôt, la clé visée valant déjà `1.2.3`
- **Quand** `mise run deploy:gitops` est lancé avec `VERSION=1.2.3`
- **Alors**
  - la commande sort avec le code 0
  - la branche visée n'a aucun commit de plus
- **Frontière** : dépôt git local

### GIT-003 — Une clé absente arrête le déploiement
- **Étant donné** le même dépôt et une clé `GITOPS_KEY` qui n'existe pas dans le fichier
- **Quand** `mise run deploy:gitops` est lancé
- **Alors**
  - la commande sort avec un code non nul
  - sa sortie nomme la clé
  - la branche visée n'a aucun commit de plus
- **Frontière** : dépôt git local
