# Changelog

## 1.0.0 (2026-11-28)


### Features

* bootstrap devkit — mise bricks, CI components, Renovate presets, Copier template ([cfe81ff](https://github.com/Wihrt/devkit/commit/cfe81ff34e069379095a24cd38304ea15c796bfa))
* **chart:** restricted Deployment and Service with helm-unittest suites, chart mutation ([a69b3e3](https://github.com/Wihrt/devkit/commit/a69b3e3706a1ee48c2f0fb92e840de37669fa108))
* DevKit as the base of a new project ([15668e8](https://github.com/Wihrt/devkit/commit/15668e86e3fe25226ca1bf1a354abd59dc526d5b))
* **gitops:** deploy:gitops task, gitops workflow and component ([026f779](https://github.com/Wihrt/devkit/commit/026f779b9bf3b752ef5c182c1b7073ebec68ad9b))
* **outillage:** generated project tooling and reusable check CI ([fe7a290](https://github.com/Wihrt/devkit/commit/fe7a290b529e07668bb8406675db426c4ef0a6cf))
* **publication:** publish image and chart, scan:image, publish component ([ce4b08c](https://github.com/Wihrt/devkit/commit/ce4b08ce94616fd4976d6b91abc2ae0cb74b870b))
* **squelette-go:** hexagonal Hello World service and image brick ([bc4c578](https://github.com/Wihrt/devkit/commit/bc4c578b5233f77e341a494ada0ba9d484fb4732))
* **squelette-py:** hexagonal Hello World service and python brick ([0e6ae9d](https://github.com/Wihrt/devkit/commit/0e6ae9d92cb54e667758f7bee440bb568bab0a80))


### Bug Fixes

* **chart:** suites independent of the project name, runAsGroup and fsGroup, tally in the task output ([1712ef7](https://github.com/Wihrt/devkit/commit/1712ef7179f1ab052bdface3027fc49a5e88945f))
* **ci:** GAB-006 sets the git identity in the repository config ([d898b64](https://github.com/Wihrt/devkit/commit/d898b64a3f89ee5b680555f0be1c5a6223ba96c9))
* **ci:** let zizmor run its online audits in CI ([372cda9](https://github.com/Wihrt/devkit/commit/372cda91c14b1223ff7043e3f555f10b7e715ded))
* existing-project questions, Renovate presets and hints, mise 2026.11.10 everywhere, validators ([82d1da3](https://github.com/Wihrt/devkit/commit/82d1da396b5f2189596111fc4bd27127f3e5dd42))
* **gitops:** ignore ambient git config, validate GITOPS_FILE and GITOPS_KEY ([7cbef02](https://github.com/Wihrt/devkit/commit/7cbef0282159c7abca5759140fa5fa53a6c6cfba))
* **gitops:** validate whole values, no line-by-line match ([a88d52c](https://github.com/Wihrt/devkit/commit/a88d52c89a1f16e5e2fa517d097f92c6a4d71b24))
* **outillage:** drop redundant fetch in cog check, pin dind, default-branch fallback ([43ee224](https://github.com/Wihrt/devkit/commit/43ee2241e4c34d33bd8c797a7d59c942c029d680))
* **publication:** stage order only, registry host check, publish_image/publish_chart inputs ([38859af](https://github.com/Wihrt/devkit/commit/38859af0ccced1ccb79105dda6646373097dd827))
* render HEAD in acceptance tests, lint-only GitLab mirror, UV_LOCKED in CI, mutation:go needs a mutant ([63d1a36](https://github.com/Wihrt/devkit/commit/63d1a36c63aecc3fd7f2910ae9a2323006c14d02))
* **squelette-go:** mutate the composition root, see the container tag ([859307b](https://github.com/Wihrt/devkit/commit/859307b3a103f80153f90e741b603992cb39d56f))
* **squelette-py:** distroless image, uv from its official image ([0217292](https://github.com/Wihrt/devkit/commit/0217292a3bec3157813388dde3d928ec326bd89c))
* **squelette-py:** fresh mutation verdict, best-effort teardown, layout documented ([6656e51](https://github.com/Wihrt/devkit/commit/6656e51dba422dfb2e3d25590fd0986af12d3a50))
* **squelette-py:** README spacing for every stack, no imposed Python version ([436ffd1](https://github.com/Wihrt/devkit/commit/436ffd16243684662fafd84044af415593db24b6))
