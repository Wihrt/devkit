# 4. La CI d'un projet est `check` → `publish` → `gitops`

Date: 2026-11-28

## Status

Proposed

Spec : [`docs/superpowers/specs/2026-11-28-socle-projet-design.md`](../superpowers/specs/2026-11-28-socle-projet-design.md)

## Context

- DevKit livre aujourd'hui un workflow ou un composant par brique (`base`, `go`, `python`, `helm`), chacun avec ses jobs ; un projet qui combine des piles en assemble plusieurs.
- Les tâches `mise` portent déjà les commandes : la CI ne fait que les appeler (`mise run <tâche>`).
- Le but du socle est qu'un projet généré publie son image et son chart sans CI écrite à la main.

Options considérées :

1. Garder un job par brique. Granularité fine, mais la logique de composition se répète dans chaque projet.
2. Un seul job qui fait tout. Simple, mais la publication partirait même quand `check` échoue.
3. Trois jobs en chaîne : `check`, `publish`, `gitops`.

## Decision

Nous ferons de la CI d'un projet trois jobs : `check` (historique complet, `mise run check`, `cog check` sur une MR), `publish` (image et chart, après `check` vert, sur `main` et sur tag) et `gitops` (sur tag, en option). Chaque job lance des tâches `mise` et ne porte aucune logique propre. Les jobs par brique sont remplacés.

## Consequences

Plus facile :

- Le même `mise run check` tourne sur le poste, dans les hooks et en CI.
- Un projet généré a une CI de quelques lignes.

Plus difficile :

- Un projet qui veut un job de plus doit l'ajouter lui-même.

Ce qui nous ferait revoir la décision :

- un besoin de jobs parallèles par brique pour tenir une durée de CI acceptable.
