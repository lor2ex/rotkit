# Security Policy

## Reporting a Vulnerability

Preferred: use GitHub's private vulnerability reporting — the **Report a vulnerability** button on the [Security tab](https://github.com/lor2ex/rotkit/security/advisories/new). The report stays private until a fix is released; no email is needed.

For non-sensitive matters — hardening ideas, dependency updates, questions about the safety model — open a regular [issue](https://github.com/lor2ex/rotkit/issues).

Rotkit has no security email address; please don't send security reports by email.

## Security considerations

Rotkit scans untrusted code and processes untrusted input. Key safety measures:

1. **Detector isolation**: detectors are plain classes; an exception is recorded, the remaining detectors continue, and the CLI exits with a distinct code (3).
2. **Path confinement**: all file paths are resolved and confined to the scan root; symlinks leaving the root are skipped and paths with embedded NUL bytes are rejected.
3. **Network safety**: the HTTP client enforces HTTPS only, per-detector allowlists, timeouts, size limits, and no cross-host redirects.
4. **Output sanitization**: untrusted strings in reports are length-limited and stripped of C0 control characters.
5. **HTML safety**: reports are generated with Jinja2 autoescape on, include a Content Security Policy meta tag, and contain no inline scripts or external resources.

## Dependency updates

Dependencies are pinned with lower and upper bounds in `pyproject.toml`. GitHub Dependabot opens weekly update pull requests for the root package and both apps; security patches are applied promptly.
