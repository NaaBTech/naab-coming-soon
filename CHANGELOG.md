# Changelog

All notable changes to this project are recorded here. This project follows
[Semantic Versioning](https://semver.org/) and the
[Keep a Changelog](https://keepachangelog.com/) format.

## [Unreleased]

### Security

- Dependabot auto-merge rewritten to the org safest-maximal policy:
  the caller no longer gates on the bot actor (which defeated the
  reusable workflow's stale-queue revocation) and now names its
  required checks (`Check the site`, both CodeQL analyses, gitleaks,
  Trivy, actionlint, markdownlint, and the labeler). Patch updates
  and minor updates of >=1.0 SHA-pinned `github-actions` dependencies
  merge only after every required check succeeds; major and
  0.x-minor updates never auto-merge, and missing metadata fails
  closed. Dependabot is weekly with a 7-day cooldown, and the CodeQL
  action group is minor/patch only.

### Fixed

- Auto-merge workflow passes only the optional `AUTO_MERGE_TOKEN` secret to
  the reusable workflow instead of inheriting all repository secrets.

### Added

- `.editorconfig` and `.gitattributes` aligned with the NaaBTech org
  hygiene standard (UTF-8, LF, final newline).
- Strong HSTS locked in and documented: `max-age=31536000;
  includeSubDomains`, no `preload`, HTTPS responses only. The checker
  now requires that exact `.htaccess` form, and the README warns to
  deploy only after auditing every subdomain for working HTTPS.
