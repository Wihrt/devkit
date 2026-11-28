# 3. Les tâches communes arrivent par `task_config.includes`

Date: 2026-11-28

## Status

Proposed

Spec : [`docs/superpowers/specs/2026-11-28-socle-projet-design.md`](../superpowers/specs/2026-11-28-socle-projet-design.md)

## Context

- `include` de mise ne porte pas de tâche ; `task_config.includes` oui, avec `experimental = true` pour `git::` (`docs/mise-includes.md`).
- Une dépendance joker sans tâche correspondante est une erreur (`depends = ["test:*"]` sans tâche `test:`) : les agrégats ne peuvent pas vivre dans une brique partagée.
- La règle de `repo-tooling` « `[tasks.*]` inline only, never `mise-tasks/` files » interdit aujourd'hui ce partage.

Options considérées :

1. Tout inline, écrit par Copier. Conforme à la règle, mais chaque évolution est une fusion à trois voies sur un gros `mise.toml`.
2. Tout par include. Mise à jour par un tag, mais les tâches qui connaissent le projet (paquet à muter, un chart par tâche) passeraient toutes par des variables d'environnement.
3. Mixte : les briques portent les tâches identiques partout, Copier écrit dans le projet les agrégats et ce qui dépend du projet.

## Decision

Nous livrerons les tâches communes dans `tasks.toml` de chaque brique, incluses par `task_config.includes`, et Copier écrira dans le `mise.toml` du projet les agrégats (`lint`, `test`, `check`…) et les tâches qui dépendent du projet. La règle « tâches inline seulement » de `repo-tooling` est levée.

## Consequences

Plus facile :

- Une évolution d'une tâche commune arrive par un changement de tag DevKit.

Plus difficile :

- Les tâches d'un projet sont réparties entre son `mise.toml` et les briques : lire un projet demande `mise tasks`.
- `git::` dans `task_config.includes` reste expérimental dans mise.

Ce qui nous ferait revoir la décision :

- la fin ou le changement de comportement de `task_config.includes` dans mise ;
- des projets qui surchargent la plupart des tâches des briques.
