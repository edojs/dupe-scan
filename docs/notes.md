# Design notes

## Why size first

Hashing every file in a large tree is expensive. Files can only be duplicates
if their byte counts match, so the first pass buckets entries by size and drops
every bucket with a single member.

## Hashing

Candidates are read in 256 KiB chunks with `hashlib.sha256`. Reading in chunks
keeps memory flat when a bucket contains disk images or archive backups.

## Shell profile snapshots

The tool was first used on a folder of `bashrc`, `zshrc`, and `profile` backups
where the same snippet appeared under dated names. Size plus hash caught all of
them; mtime was ignored on purpose so renamed copies still group together.

## Trade-offs

- no digest cache: every run rehashes candidates
- hard links appear as separate paths, so they inflate the reclaimable number
- unreadable files are skipped quietly; use `find` if you need a full audit
- duplicate empty files are only reported when `--min-bytes 0` is used

## Possible follow-ups

- store digests in sqlite3 keyed by path, size, and mtime
- add a `--delete` mode behind an explicit confirmation flag
