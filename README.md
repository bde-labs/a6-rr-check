Check one saved A6 line for a prefix length, an IPv6 address, and a prefix name.

[![Checks](https://github.com/bde-labs/a6-rr-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/a6-rr-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen) ![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

Run from the repository:

```sh
python3 -B -m a6_rr_check samples/clean.txt
```

```text
length: 48
address: 2001:db8:1::
name: prefix.sample.test.
```

Or run and install from Git:

```sh
uvx --from git+https://github.com/bde-labs/a6-rr-check a6-rr-check samples/clean.txt
pipx install git+https://github.com/bde-labs/a6-rr-check
```

## What it checks

The tool reads one saved line and checks its length, address, and absolute prefix name. It prints one error on invalid input.

## Scope and non-goals

It does not walk an A6 chain, query DNS, or publish a record.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` to test offline.
