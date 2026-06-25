# dupe-scan

A small command line tool that finds duplicate files by comparing size first,
then a SHA-256 hash of the contents. It prints each duplicate group and how
many bytes you could reclaim by keeping one copy.

## Why

Downloads folders and dotfile backups pile up copies of the same file under
different names. Comparing every pair is slow, so this tool only hashes files
that already share a size.

## What it does

- walks a directory recursively with `pathlib`
- ignores symlinks and unreadable files instead of crashing
- skips anything smaller than `--min-bytes`
- groups files by size, hashes only those groups, then regroups by hash
- prints one block per duplicate set plus a reclaimable total
- `--json` gives the same data for scripts

## Usage

```console
$ python dedupe.py ~/Downloads --min-bytes 4096
4096 bytes x 2 copies (9f2c1a0d7b44)
  /home/me/Downloads/report.pdf
  /home/me/Downloads/report (1).pdf

groups: 1
reclaimable: 4.0 KiB (4096 bytes)
```

JSON output:

```console
$ python dedupe.py ~/Downloads --min-bytes 4096 --json
```

## Edge cases

- empty directories produce an empty report, exit code 0
- a missing path or negative `--min-bytes` exits with code 2
- files that change while hashing are skipped, not retried
- hard links count as separate paths, so they show up as reclaimable space

## Tests

```console
python -m unittest discover -s tests
```

Only the standard library is used, so there is nothing to install.
