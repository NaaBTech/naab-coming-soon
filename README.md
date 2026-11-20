# NaaB Tech — Coming Soon Webpage

[![Static site checks](https://github.com/naabtech/comingsoon-webpage/actions/workflows/static-site-checks.yml/badge.svg?branch=main)](https://github.com/naabtech/comingsoon-webpage/actions/workflows/static-site-checks.yml)
[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL_3.0-blue.svg)](LICENSE)

The official landing and coming soon webpage for [NaaB Tech](https://naabtech.ir).

## Overview

This repository hosts the static landing page for NaaB Tech before the full corporate portal release. It features a lightweight, accessible, and fast presentation of the organization's core focus areas and official contact channels.

## Tech Stack

- **HTML5 & CSS3**: Responsive styling, custom typography, and accessible markup.
- **Vanilla JavaScript**: Lightweight particle network animation (`particles.min.js`) and interaction logic.
- **Apache Web Server**: Custom `.htaccess` configuration with security headers and caching rules.

## Local Validation

Before pushing changes, run the validation scripts:

```bash
python scripts/check_internal_links.py .
npx --yes html-validate@9.7.1 "**/*.html"
```

## Governance

This project follows the organization-wide standards defined in [NaaBTech/.github](https://github.com/NaaBTech/.github):

- [Code of Conduct](https://github.com/NaaBTech/.github/blob/main/CODE_OF_CONDUCT.md)
- [Contributing Guidelines](https://github.com/NaaBTech/.github/blob/main/CONTRIBUTING.md)
- [Security Policy](https://github.com/NaaBTech/.github/blob/main/SECURITY.md)

## License

This project is licensed under the GNU Affero General Public License v3.0 (GNU AGPLv3). See [LICENSE](LICENSE) for details.
