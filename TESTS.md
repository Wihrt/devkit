# Registre des critères d'acceptation

Ce fichier est le registre des critères d'acceptation du dépôt. Une spec ou un plan peut définir ou recopier un critère ; il doit exister ici, ou être nommé dans le `Replaces:` d'une entrée.

Une entrée commence par une ligne `**<ID> <titre>**`. `- Implemented by:` nomme les fichiers qui la prouvent ; chacun cite `[<ID>]`. `qg criteria`, lancé par `mise run check`, vérifie ces liens.

## `docs/superpowers/specs/2026-11-28-socle-projet-design.md`

Frontière commune, sauf mention : le projet rendu par `copier copy` avec `scaffold=oui`, après son premier commit.

**GAB-001 Le projet généré est reconnu par le harnais**
- **Étant donné** un projet généré avec une pile
- **Quand** `qg local stack --repo .` est lancé à sa racine
- **Alors** la sortie est la ligne `. stack=<skill de la pile> image=yes`
- **Profils** : `stack=go` (`stack-go-app`), `stack=python` (`stack-py-app`)
- Implemented by: `tests/acceptance/test_squelette_go.py`, `tests/acceptance/test_squelette_py.py`

**GAB-002 `mise run check` est vert et laisse l'arbre propre**
- **Étant donné** un projet généré, sans dépôt distant
- **Quand** `mise run check` est lancé
- **Alors**
  - la commande sort avec le code 0
  - avec une pile ou un chart, le rapport de mutation compte au moins un mutant tué
  - `git status --porcelain` est vide
- **Profils** : `stack=go`, `stack=python`, `stack=none` avec chart, `stack=none` sans chart ; `ci=github` pour les profils avec pile ou chart, `ci=gitlab` pour le profil sans pile seulement
- Implemented by: `tests/acceptance/test_chart.py`, `tests/acceptance/test_outillage.py`, `tests/acceptance/test_squelette_go.py`, `tests/acceptance/test_squelette_py.py`

**GAB-003 Le socle d'application est exécuté**
- **Étant donné** un projet généré avec une pile, après `mise run test`
- **Quand** les rapports sous `.tdd/` sont lus
- **Alors**
  - `.tdd/junit.xml` porte un test réussi pour chacun de ARC-001, ARC-002, ARC-003
  - `.tdd/container.xml` porte un test réussi pour chacun de FAC-001 à FAC-005
- **Profils** : `stack=go`, `stack=python`
- Implemented by: `tests/acceptance/test_squelette_go.py`, `tests/acceptance/test_squelette_py.py`

**GAB-004 Une violation d'architecture fait échouer `check`**
- **Étant donné** un projet généré où un fichier du domaine importe une bibliothèque tierce absente de la liste permise
- **Quand** `mise run check` est lancé
- **Alors**
  - la commande sort avec un code non nul
  - la sortie nomme le test de ARC-001
- **Profils** : `stack=go`, `stack=python`
- Implemented by: `tests/acceptance/test_squelette_go.py`, `tests/acceptance/test_squelette_py.py`

**GAB-005 La couverture et la mutation jugent le squelette**
- **Étant donné** un projet généré avec une pile
- **Quand** `qg gate coverage --task test --coverage <rapport de la pile>` (`.tdd/cover/go.txt` ou `.tdd/cover/py.lcov`) puis `MUTATION_FULL=1 mise run mutation` sont lancés
- **Alors**
  - la porte de couverture finit par `PASS`
  - la mutation sort avec le code 0
  - le rapport de mutation compte au moins un mutant tué
- **Profils** : `stack=go`, `stack=python` ; le chart, pour la mutation seule
- Implemented by: `tests/acceptance/test_chart.py`, `tests/acceptance/test_squelette_go.py`, `tests/acceptance/test_squelette_py.py`

**GAB-006 Un message de commit non conventionnel est refusé**
- **Étant donné** un projet généré, après `mise run setup`
- **Quand** un commit est tenté avec le message `mise à jour`
- **Alors** le commit n'est pas créé
- Implemented by: `tests/acceptance/test_outillage.py`

**PUB-001 L'image publiée est celle de l'application**
- **Étant donné** un projet généré avec une pile, un registre OCI local, `IMAGE_REPOSITORY` pointant dessus et `VERSION=1.2.3`
- **Quand** `mise run publish:image` est lancé
- **Alors**
  - le registre porte l'image sous le tag `1.2.3`
  - un conteneur lancé depuis cette image tirée du registre, avec `GREETING=bonjour`, répond `bonjour` sur `GET /hello`
- **Frontière** : registre OCI local
- **Profils** : `stack=go`, `stack=python`
- Implemented by: `tests/acceptance/test_publication.py`

**PUB-002 Le chart publié déploie l'image de la même version**
- **Étant donné** le même registre, `HELM_REGISTRY` pointant dessus et `VERSION=1.2.3`
- **Quand** `mise run publish:helm` est lancé, puis le chart `1.2.3` tiré du registre est rendu sans valeur
- **Alors** l'image du Deployment rendu est `<IMAGE_REPOSITORY>:1.2.3`
- **Frontière** : registre OCI local, rendu Helm
- Implemented by: `tests/acceptance/test_publication.py`

**GIT-001 La clé est mise à jour par un commit direct**
- **Étant donné** un dépôt git local dont le fichier YAML porte la clé visée à `0.0.1`, d'autres clés et un commentaire, et `VERSION=1.2.3`
- **Quand** `mise run deploy:gitops` est lancé
- **Alors**
  - la branche visée du dépôt a exactement un commit de plus
  - la clé visée vaut `1.2.3`
  - les autres clés et le commentaire sont inchangés
- **Frontière** : dépôt git local
- Implemented by: `tests/acceptance/test_gitops.py`

**GIT-002 Une version déjà en place ne crée pas de commit**
- **Étant donné** le même dépôt, la clé visée valant déjà `1.2.3`
- **Quand** `mise run deploy:gitops` est lancé avec `VERSION=1.2.3`
- **Alors**
  - la commande sort avec le code 0
  - la branche visée n'a aucun commit de plus
- **Frontière** : dépôt git local
- Implemented by: `tests/acceptance/test_gitops.py`

**GIT-003 Une clé absente arrête le déploiement**
- **Étant donné** le même dépôt et une clé `GITOPS_KEY` qui n'existe pas dans le fichier
- **Quand** `mise run deploy:gitops` est lancé
- **Alors**
  - la commande sort avec un code non nul
  - sa sortie nomme la clé
  - la branche visée n'a aucun commit de plus
- **Frontière** : dépôt git local
- Implemented by: `tests/acceptance/test_gitops.py`
