# Contributing to Essentials

Contributions, bug reports, and skill improvements are welcome.

## Reporting Issues

- Use the GitHub Issue templates for bug reports and feature requests.
- For bugs, include the exact steps to reproduce, your OS, Python version, and Claude Code version.

## Making Changes

1. Fork the repository and create a branch from `main`.
2. Keep core scripts dependent on the Python standard library only.
3. Avoid introducing machine-specific paths or private credentials.
4. Every rule a script keeps has a test, and every fault that was found leaves one that failed before the repair. Run them with `python -m unittest discover tests`. GitHub runs them on every pull request and on main, on Windows, macOS and Linux; don't merge while one is red.
5. Validate the plugin manifest before opening a pull request:
   ```bash
   claude plugin validate .
   ```
6. Open a pull request describing the problem, the change, and how you verified it.

## Releasing

An update isn't finished until it runs. Whoever makes the change does all of it, without leaving a step to the owner:

1. Raise `version` in `.claude-plugin/plugin.json`. Accounts only take an update whose version changed.
2. Merge once every check is green and the owner has said yes to the change.
3. Accounts that added this repository as a marketplace with **Sync automatically** then get it by themselves.
4. Start a fresh chat and see that the new version is the one that loads. Only then call it updated.
