# NaaB Tech — Coming Soon

[![Static site checks](https://github.com/NaaBTech/naab-coming-soon/actions/workflows/static-site-checks.yml/badge.svg?branch=main)](https://github.com/NaaBTech/naab-coming-soon/actions/workflows/static-site-checks.yml)
[![Security](https://github.com/NaaBTech/naab-coming-soon/actions/workflows/security.yml/badge.svg?branch=main)](https://github.com/NaaBTech/naab-coming-soon/actions/workflows/security.yml)
[![Documentation lint](https://github.com/NaaBTech/naab-coming-soon/actions/workflows/docs-lint.yml/badge.svg?branch=main)](https://github.com/NaaBTech/naab-coming-soon/actions/workflows/docs-lint.yml)
[![CodeQL](https://github.com/NaaBTech/naab-coming-soon/actions/workflows/codeql.yml/badge.svg?branch=main)](https://github.com/NaaBTech/naab-coming-soon/actions/workflows/codeql.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/NaaBTech/naab-coming-soon/badge)](https://scorecard.dev/viewer/?uri=github.com/NaaBTech/naab-coming-soon)
[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL_3.0-blue.svg)](LICENSE)

The official landing and coming soon page for [NaaB Tech](https://naabtech.ir).

> **Status: Maintenance.** This page holds the domain until the full NaaB Tech site
> launches; it is kept secure and working, not actively developed.
> **Start here:** [Deployment](#deployment) · live products:
> [NaaB Tools](https://naabtools.ir) ·
> [NaaB Gate](https://github.com/NaaBTech/naab-gate) ·
> [NaaB SysCheck](https://github.com/NaaBTech/naab-syscheck) ·
> [NaaB Security Checklist](https://github.com/NaaBTech/naab-security-checklist) ·
> [NaaB Smurf](https://github.com/NaaBTech/naab-smurf)

## Overview

This repository hosts the static coming soon page for NaaB Tech prior to the full corporate portal release. It provides a lightweight, accessible, RTL-ready presentation with official social channels and Apache security hardening.

## Preview

![NaaB Tech coming soon page preview](docs/preview.png)

## Tech Stack

- **HTML5 & CSS3**: Responsive layout, local `Vazirmatn` WOFF2 typography, reduced-motion support, and `<noscript>` fallback.
- **Vanilla JavaScript**: Lightweight particle network animation (`particles.min.js`), accessible typewriter effect, and Persian Solar Hijri copyright year.
- **Apache Web Server**: `.htaccess` configuration with request filtering, HTTPS redirect, CSP, strong HSTS (`max-age=31536000; includeSubDomains`, no preload, HTTPS responses only), compression, and asset caching.

## Deployment

No build step is required. Requires Apache 2.4.10 or newer (for `Header ... "expr=..."`) with `mod_rewrite`, `mod_headers`, `mod_expires`, `mod_deflate`, `mod_filter`, `mod_mime`, and `mod_dir` enabled, and `AllowOverride All` (`ServerSignature` requires `All`; the remaining directives require `FileInfo`, `Options`, and `Indexes`, with `DirectoryIndex` and `mod_expires` needing `Indexes`) for the document root. Upload only the static web assets to your Apache document root:

- `index.html`, `404.html`, `.htaccess`, `robots.txt`, `site.webmanifest`, `THIRD_PARTY_NOTICES.md`
- `favicon.ico`, `favicon-16x16.png`, `favicon-32x32.png`, `apple-touch-icon.png`, `android-chrome-192x192.png`, `android-chrome-512x512.png`, `android-chrome-maskable-512x512.png`
- `css/`, `fonts/`, `img/`, `js/`

To assemble exactly that set into a `dist/` folder (git-ignored, replaced on every run), use the standard-library packaging script instead of copying files by hand:

```bash
python scripts/build_dist.py
```

`dist/` is a snapshot of the sources at build time: re-run the script after any source change, or the folder silently goes stale (for example, an old `dist/` can be missing a newly added `.htaccess`). The script needs Python 3.8 or newer and refuses to build when a deployable file or asset directory is missing.

Files are copied verbatim — there is no minification step — and Apache compresses text assets in transit via `mod_deflate`.

Set `TraceEnable Off` in the virtual host (or server) configuration: Apache's core answers `TRACE` requests by echoing the request headers before any `.htaccess` rule runs, so the method allowlist in `.htaccess` cannot block it — only the virtual-host setting can. `ServerTokens Prod` in the same place likewise keeps the Apache version out of response headers, which `.htaccess` cannot control either.

**Strong HSTS — audit subdomains before deploying.** The `.htaccess` sends `Strict-Transport-Security: max-age=31536000; includeSubDomains` (deliberately no `preload`) and only on HTTPS responses. Deploy it only after auditing every subdomain of the host for working HTTPS (a valid certificate and no HTTP-only service): once a browser stores this policy it refuses plain HTTP for the host and all of its subdomains for a year, so an HTTP-only subdomain would break for its visitors until the policy expires. Behind a TLS-terminating proxy the header also relies on the `X-Forwarded-Proto` trust note in `.htaccess` — only deploy behind a proxy that overwrites that header.

Upload the contents of `dist/` into the document root itself. Do not point the virtual host's `DocumentRoot` at a subfolder while a copy of this `.htaccess` also sits in a parent folder where overrides are disabled: Apache merges parent `.htaccess` files during the directory walk and rejects `<IfModule>` sections parsed in that context, which turns every response into a 500.

Do not upload repository-only files (`.github/`, `docs/`, `scripts/`, `README.md`, `CHANGELOG.md`, `LICENSE`, or tool configs).

## Local Validation

Before pushing changes, run the validation checks:

```bash
node --check js/script.js
node --check js/particles.min.js
python scripts/check_internal_links.py .
npx --yes html-validate@9.7.1 "**/*.html"
npx --yes markdownlint-cli@0.50.1 "**/*.md"
python scripts/build_dist.py
python scripts/check_internal_links.py dist
```

## Governance

This project inherits the organization-wide community health defaults from [NaaBTech/.github](https://github.com/NaaBTech/.github):

- [Code of Conduct](https://github.com/NaaBTech/.github/blob/main/CODE_OF_CONDUCT.md)
- [Contributing Guidelines](https://github.com/NaaBTech/.github/blob/main/CONTRIBUTING.md)
- [Security Policy](https://github.com/NaaBTech/.github/blob/main/SECURITY.md) — security reports: [security@naabtech.ir](mailto:security@naabtech.ir)
- [Support](https://github.com/NaaBTech/.github/blob/main/SUPPORT.md)

## License

This project is licensed under the GNU Affero General Public License v3.0 (GNU AGPLv3). See [LICENSE](LICENSE) for details. NaaB Tech brand marks and logo SVGs (`img/logo.svg`) remain proprietary and reserved (see the organization [`TRADEMARK.md`](https://github.com/NaaBTech/.github/blob/main/TRADEMARK.md)); they are not relicensed under AGPL-3.0. Third-party components (`particles.js`, the Vazirmatn fonts, and the Feather social icons) keep their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

---

Part of [NaaB Tech](https://github.com/NaaBTech). Licensed under [AGPL-3.0](LICENSE); see [CHANGELOG.md](CHANGELOG.md) for notable changes.
