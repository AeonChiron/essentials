# Contributing to Essentials

Contributions, bug reports, and skill improvements are welcome.

## Reporting Issues

- Use the GitHub Issue templates for bug reports and feature requests.
- For bugs, include the exact steps to reproduce, your OS, Python version, and Claude Code version.

## Making Changes

1. Fork the repository and create a branch from `main`.
2. Keep core scripts dependent on the Python standard library only.
3. Avoid introducing machine-specific paths or private credentials.
4. Validate the plugin manifest before opening a pull request:
   ```bash
   claude plugin validate .
   ```
5. Open a pull request describing the problem, the change, and how you verified it.
