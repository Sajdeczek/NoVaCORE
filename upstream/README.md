# Luma3DS upstream source

The full upstream tree is intentionally fetched on demand rather than copied into this archive. The exact commit is recorded in `LUMA_REVISION.txt` and documented in `firmware/luma/PINNED_UPSTREAM.md`.

From the NoVaCORE project root, run:

```sh
make luma-fetch
```

This clones `LumaTeam/Luma3DS`, checks out the pinned commit, and applies the NoVaCORE Rosalina page patch. It refuses to patch a different revision or a dirty checkout.

Then build with:

```sh
make luma-build
```

The upstream project produces `boot.firm`. See `docs/BUILDING.md` for prerequisites and recovery notes.
