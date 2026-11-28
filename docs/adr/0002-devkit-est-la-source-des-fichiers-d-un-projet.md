# 2. DevKit est la source des fichiers d'un projet

Date: 2026-11-28

## Status

Proposed

Spec : [`docs/superpowers/specs/2026-11-28-socle-projet-design.md`](../superpowers/specs/2026-11-28-socle-projet-design.md)

## Context

Deux standards vivent côte à côte sans se connaître (spec, section « Intention ») :

- DevKit : briques mise incluses par `git::`, CI réutilisable, template Copier.
- `Wihrt/mise`, skill `repo-tooling` : le standard que le harnais attend, copié à la main depuis `claude/skills/repo-tooling/templates/`.

Faits relevés le 2026-11-28 : DevKit n'a ni `check`, ni mutation, ni rapports `.tdd/`, ni `cog`, `typos`, `editorconfig-checker` ; ses tâches Python s'appellent `*:python` et non `*:py`. Un fichier de projet (`.pre-commit-config.yaml`, `.editorconfig`, `cog.toml`, `_typos.toml`) existe donc à deux endroits, et chaque évolution doit être reportée deux fois.

Options considérées :

1. Garder les deux sources et les synchroniser à la main. Aucun changement, mais les deux dérivent, comme aujourd'hui.
2. Faire de `repo-tooling` la source et laisser DevKit y renvoyer. DevKit ne peut plus générer un projet seul, et le template Copier dépend d'un autre dépôt.
3. Faire de DevKit la source unique ; `repo-tooling` garde les règles et renvoie à DevKit pour les fichiers.

## Decision

Nous ferons de DevKit la seule source des fichiers d'un projet : briques mise, `.pre-commit-config.yaml`, `.editorconfig`, `cog.toml`, `_typos.toml`, `.gitignore`, `renovate.json`, fichier de CI. `repo-tooling` ne porte plus de template, sauf `monorepo.toml` ; il garde les règles et renvoie aux fichiers de `template/` de DevKit. DevKit applique son propre standard : son dépôt passe `mise run check`, avec les mêmes outils et les mêmes tâches que ceux qu'il livre.

## Consequences

Plus facile :

- Un fichier d'outillage n'a qu'une version : une évolution du standard est une MR dans DevKit.
- Un projet neuf s'obtient par `copier copy`, sans MR `chore(tooling)` écrite à la main.

Plus difficile :

- `Wihrt/mise` dépend de DevKit pour ses fichiers : un changement de DevKit peut casser un projet qui reprend ses briques.
- DevKit doit rester vert sur son propre `check`, ce qui l'oblige à tester son template (tests d'acceptation).

Ce qui nous ferait revoir la décision :

- des projets qui copient puis modifient les fichiers au point que la mise à jour par Copier devienne ingérable ;
- un second consommateur des templates qui ne passe pas par DevKit.
