# Security Policy

## Overview

GitPulse is a read-only analysis tool that inspects local git repositories. It does not:
- Accept network connections
- Store sensitive data
- Execute arbitrary code
- Modify repository contents

## Subprocess Usage

GitPulse calls `git` via subprocess to extract repository data. All git commands are:
- Read-only (log, blame, ls-tree, diff-tree)
- Executed in the repository's working directory
- Not vulnerable to command injection (arguments are passed as a list, not shell strings)

## Dependencies

GitPulse has minimal dependencies:
- `click` — CLI framework
- `rich` — Terminal formatting

No network-dependent or security-sensitive libraries are used.

## Reporting

If you discover a security vulnerability, please report it responsibly by opening an issue on GitHub.
