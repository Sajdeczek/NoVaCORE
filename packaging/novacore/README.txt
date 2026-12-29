NoVaCORE data directory (SD:/novacore/)

This is NoVaCORE's own SD-card data root, parallel to Luma3DS's /luma/ folder.
It will hold NoVaCORE configuration, game profiles, themes, logs, plugin metadata,
temporary cache, and user-exported diagnostic reports.

Important for the current hybrid phase: keep the existing /luma/ folder. Luma3DS
still provides the firmware backend, plugin loader, configuration and rescue path.
NoVaCORE does not delete, rename, or migrate /luma/.

NovaHome is now embedded in the firmware and opens once after initial system Shell startup by default. Hold SELECT during power-on and press Y in NoVa Boot Menu to change this preference. Some folders remain reserved in this development version. NovaHome's layout file
at `/novacore/home/layout.nvh` is now read and written by both the firmware
adapter and optional companion app. Other folders may not yet be connected to
firmware storage adapters. See README_INSTALL.txt and docs/RELEASE_LAYOUT.md.

NovaPulse networking is not implemented. Its future counter will report temporary active sessions, not unique people.

The `/novacore/library/` folder is reserved for a future title metadata cache. Firmware NovaHome scans installed SD applications/demos on demand and keeps a bounded catalogue in memory; it does not write a title cache here.

The `/novacore/updates/` folder is reserved. The current updater has no network
transport or SD installer and does not replace `boot.firm`.
