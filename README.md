# NoVaCORE
An experimental Nintendo 3DS custom firmware project focused on performance, custom system tools, NovaHome and game-specific input remapping.



# NoVaCORE

### An experimental custom firmware project for the Nintendo 3DS family.

NoVaCORE is an experimental Nintendo 3DS custom firmware project focused on building an alternative system environment with its own interface, utilities, configuration system and additional features.

The goal is to go beyond simply reskinning existing CFW software and gradually develop original system components designed specifically for the Nintendo 3DS.

> **Development status:** Experimental / Work in Progress.

---

## Features and Development

### NovaHome
A custom system interface designed to provide a more modern and convenient experience.

Planned and ongoing features:
- Customizable home layout.
- System information and widgets.
- Quick access to NoVaCORE tools.
- Game shortcuts and metadata.
- Custom themes and visual customization.

### NovaLauncher
The central interface for managing NoVaCORE features and utilities.

Development goals:
- System diagnostics.
- Performance tools.
- Input diagnostics.
- Game profile management.
- Integration with NovaHome.
- Additional utilities not available in the standard Rosalina Menu.

### Nova Input Remapper
A game-specific controller remapping system.

Current development includes:
- Individual profiles for different games.
- Title ID-based profile identification.
- Button remapping configuration.
- Button disabling.
- Profile storage and loading.
- Profile activation controls.

**Important:** The remapping engine is currently under development. The system-level HID integration required to apply remapping inside games is not yet complete.

### Performance and Optimization
NoVaCORE aims to reduce unnecessary overhead and improve responsiveness.

Areas of development:
- Reduced unnecessary background activity.
- Efficient input handling.
- Memory monitoring.
- Performance configuration.
- Better separation between system policy and hardware-specific operations.

Performance comparisons with other CFW solutions will require testing on real hardware.

### NovaConfig
A planned configuration system for managing NoVaCORE settings.

### NovaServiceManager
A planned service management component intended to manage NoVaCORE-owned system services.

---

## Current Architecture

NoVaCORE is currently based on Luma3DS components.

The project is working toward gradually replacing selected dependencies with NoVaCORE-owned implementations.

Long-term goals include:
- More independent system components.
- A custom boot architecture.
- Reduced reliance on Luma3DS.
- A more modular firmware environment.

**NoVaCORE is NOT currently an independent replacement for Luma3DS.**

---

## Compatibility

Target platform:
- Nintendo 3DS
- Nintendo 3DS XL
- New Nintendo 3DS
- New Nintendo 3DS XL
- New Nintendo 2DS XL

Compatibility and feature availability may vary depending on the console model and system environment.

Hardware testing is still required for features that have only been tested in host environments.

---

## Development Status

| Component | Status |
|---|---|
| NovaHome | In development |
| NovaLauncher | In development |
| Performance Service | Implemented, hardware testing pending |
| Resource Monitor | Implemented |
| Input Tester | Implemented |
| Nova Input Remapper engine | Implemented, integration pending |
| Game-specific profiles | In development |
| NovaConfig | Planned |
| NovaServiceManager | Planned |
| Independent boot architecture | Long-term goal |

---

## Roadmap

### Near-term goals
- Improve NovaHome.
- Expand NovaLauncher.
- Complete the system-level input remapper integration.
- Add a graphical game profile editor.
- Improve configuration management.
- Expand diagnostics and system tools.

### Mid-term goals
- Develop NovaConfig.
- Develop NovaServiceManager.
- Improve performance and memory management.
- Add more NoVaCORE-native functionality.

### Long-term goals
- Reduce Luma3DS dependencies.
- Develop independent boot and system components.
- Work toward a more independent custom firmware environment.

---

## Building

This repository is currently a development source tree.

Build requirements and instructions will be documented as the build system and supported environments are finalized.

A successful host test run does not mean that a bootable firmware image has been produced.

---

## Contributing

Suggestions, bug reports and feature requests are welcome!

If you find an issue:
1. Check whether it has already been reported.
2. Open a GitHub Issue.
3. Include your console model and relevant environment details.
4. Include logs or reproduction steps when available.

Please avoid reporting unverified features as fully functional.

---

## Disclaimer

NoVaCORE is an experimental homebrew development project.

Use development builds with caution. Features may be incomplete, unstable or unavailable on certain hardware.

NoVaCORE is not affiliated with Nintendo or the Luma3DS development team.

---

## Project Philosophy

NoVaCORE is intended to become more than a visual modification of existing firmware.

The long-term vision is an alternative, modular Nintendo 3DS system environment built around original tools, services and interfaces.

**Built for the Nintendo 3DS community.**
