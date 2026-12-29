.PHONY: all firmware luma-fetch luma-integrate luma-build companion 3ds test profilectl package package-bax boot-animation bax-animation clean help

LUMA_DIR ?= upstream/Luma3DS
LUMA_PIN := 78d2a27cc92220bde8365caa48e3291363f2e253
BOOT_FIRM ?= $(LUMA_DIR)/boot.firm
BAX_OUTPUT ?= dist/NoVaCORE-0.20.0-dev-BAX-SD.zip

# The default build is the CFW fork. The .3dsx companion is optional.
all: firmware

firmware:
	./tools/fetch_and_patch_luma.sh
	$(MAKE) luma-build

luma-fetch:
	./tools/fetch_and_patch_luma.sh

luma-integrate:
	python3 tools/apply_luma_integration.py --repo "$(LUMA_DIR)"

luma-build:
	@test -d "$(LUMA_DIR)/.git" || (echo "Luma source not fetched; run 'make luma-fetch'." >&2; exit 1)
	@test "$$(git -C "$(LUMA_DIR)" rev-parse HEAD)" = "$(LUMA_PIN)" || (echo "Luma checkout is not the pinned revision $(LUMA_PIN)." >&2; exit 1)
	@test -f "$(LUMA_DIR)/sysmodules/rosalina/source/novacore.c" || (echo "NoVaCORE compatibility menu patch missing; run 'make luma-integrate'." >&2; exit 1)
	@test -f "$(LUMA_DIR)/sysmodules/rosalina/source/novacore/novalauncher.c" || (echo "Native NovaLauncher source missing; run 'make luma-integrate'." >&2; exit 1)
	@grep -Fq 'NovaLauncher_Show();' "$(LUMA_DIR)/sysmodules/rosalina/source/menu.c" || (echo "NovaLauncher hotkey dispatch missing; run 'make luma-integrate'." >&2; exit 1)
	@grep -Fq 'NovaLauncher_IsLegacyShortcutHeld' "$(LUMA_DIR)/sysmodules/rosalina/source/novacore/novalauncher.c" || (echo "Luma rescue shortcut missing; refusing build." >&2; exit 1)
	@grep -Fq 'NovaLauncher_ShouldStartAtBoot()' "$(LUMA_DIR)/sysmodules/rosalina/source/menu.c" || (echo "One-shot NovaHome startup hook missing; refusing build." >&2; exit 1)
	@grep -Fq 'menuRequestNovaStartupOpen();' "$(LUMA_DIR)/sysmodules/rosalina/source/main.c" || (echo "Shell startup notification hook missing; refusing build." >&2; exit 1)
	@grep -Fq 'NoVaCORE BOOT MENU' "$(LUMA_DIR)/arm9/source/config.c" || (echo "NoVa Boot Menu patch missing; refusing build." >&2; exit 1)
	@grep -Fq 'novacore_bax_chain.enabled' "$(LUMA_DIR)/arm9/source/config.c" || (echo "BAX chain guard missing; refusing build." >&2; exit 1)
	@grep -Fq 'NoVaCORE Error Center' "$(LUMA_DIR)/sysmodules/rosalina/source/errdisp.c" || (echo "NoVaCORE fatal error display patch missing; refusing build." >&2; exit 1)
	@grep -Fq 'nova_errdisp_code_from_class' "$(LUMA_DIR)/sysmodules/rosalina/source/errdisp.c" || (echo "NoVaCORE ErrDisp mapper missing; refusing build." >&2; exit 1)
	@grep -Fq 'nova_errdisp_summary_from_class' "$(LUMA_DIR)/sysmodules/rosalina/source/errdisp.c" || (echo "NoVaCORE ErrDisp category summary missing; refusing build." >&2; exit 1)
	$(MAKE) -C "$(LUMA_DIR)"

# Optional standalone diagnostics/Profile Lab companion (not the firmware).
companion 3ds:
	$(MAKE) -C app

test:
	$(MAKE) -C tests/host run
	python3 tests/integration/test_luma_patch.py
	python3 tests/integration/test_novalauncher_integration.py
	python3 tests/integration/test_apply_luma_integration.py
	python3 tests/integration/test_errdisp_display.py
	python3 tests/integration/test_nova_boot_menu.py
	python3 tests/integration/test_firmware_renderer_syntax.py
	python3 tests/integration/test_firmware_home_storage_runtime.py
	python3 tests/integration/test_boot_assets.py
	python3 tests/integration/test_package_layout.py
	python3 tests/integration/test_novapulse_protocol.py
	python3 tests/integration/test_launcher_ui_syntax.py
	python3 tests/integration/test_title_scan.py
	python3 tests/integration/test_firmware_title_launch.py
	python3 tests/integration/test_bax_package.py
	python3 tests/integration/test_update_manifest_schema.py

boot-animation:
	python3 tools/generate_boot_animation.py --output-dir assets/boot

bax-animation:
	./tools/build_bax_animation.sh

profilectl:
	$(MAKE) -C tools all

package:
	python3 tools/package_release.py --boot-firm "$(BOOT_FIRM)"

# Optional two-stage boot package. Inputs must be supplied by the maintainer;
# this target never downloads, fabricates, or silently enables BAX.
package-bax:
	@test -n "$(BAX_FIRM)" || (echo "Set BAX_FIRM=/path/to/bax.firm" >&2; exit 2)
	@test -n "$(BAX_ANIMATION)" || (echo "Set BAX_ANIMATION=/path/to/novacore_intro.bax" >&2; exit 2)
	python3 tools/package_bax_release.py --bax-firm "$(BAX_FIRM)" --novacore-firm "$(BOOT_FIRM)" --animation-bax "$(BAX_ANIMATION)" --output "$(BAX_OUTPUT)"

clean:
	$(MAKE) -C app clean
	$(MAKE) -C tests/host clean
	$(MAKE) -C tools clean
	@if [ -d "$(LUMA_DIR)" ]; then $(MAKE) -C "$(LUMA_DIR)" clean; fi

help:
	@echo "NoVaCORE targets:"
	@echo "  make                 Fetch pinned Luma, apply NoVaCORE patch, build boot.firm"
	@echo "  make luma-fetch      Fetch the pinned Luma source and apply integration"
	@echo "  make luma-integrate  Apply patch to an existing clean, pinned Luma checkout"
	@echo "  make luma-build      Build the integrated Luma/NoVaCORE firmware with NovaHome startup and NoVa Boot Menu"
	@echo "  make test            Run host tests and integration checks for NovaHome startup, boot menu, BAX toggle and title launch"
	@echo "  make companion       Build the optional diagnostics/Profile Lab .3dsx"
	@echo "  make profilectl      Build desktop profile utility"
	@echo "  make package        Assemble an SD ZIP from a real boot.firm"
	@echo "  make package-bax    Assemble optional BAX-first SD ZIP (BAX_FIRM and BAX_ANIMATION required)"
	@echo "  make boot-animation Regenerate dormant design previews (manual only)"
	@echo "  make bax-animation  Legacy optional converter; never used by default"
	@echo "  make clean           Remove project build outputs"
