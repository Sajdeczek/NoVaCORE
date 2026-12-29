NoVaCORE updates

This directory is reserved for update metadata and verified staging data.
The current development build does not download updates or modify boot.firm.
No network requests are made.

The future updater will download a complete release ZIP over HTTPS, verify a
pinned Ed25519 manifest signature and SHA-256 package digest, stage it under a
temporary directory, and require explicit user confirmation before applying.
It must preserve the existing boot.firm and create a verified rollback copy
before any future replacement. Nintendo System Software updates are separate
and are not performed by NoVaCORE Update Center.
