# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in Rotkit, please email security@example.com with:
- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (if any)

Please do not open a public GitHub issue for security vulnerabilities.

## Security considerations

Rotkit scans untrusted code and processes untrusted input. Key safety measures:

1. **Sandboxing**: Detectors run in isolation. Errors are caught and reported; one detector's failure does not stop others.
2. **Path confinement**: All file paths are resolved and confined to the scan root. Symlinks leaving the root are skipped.
3. **Network safety**: HTTP client enforces HTTPS only, per-detector allowlists, timeouts, size limits, and no cross-host redirects.
4. **Output sanitization**: Untrusted strings in reports are length-limited and stripped of control characters.
5. **HTML safety**: Reports are generated with Jinja2 autoescape on, include a Content Security Policy meta tag, and contain no inline scripts or external resources.

## Dependency updates

Dependencies are pinned with lower and upper bounds in `pyproject.toml`. Security patches are applied promptly.
