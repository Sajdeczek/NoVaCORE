CC ?= cc
CFLAGS ?= -std=c99 -Wall -Wextra -Werror -pedantic -O2
ROOT := ../..

.PHONY: all run clean
all: test_metrics test_profiles test_runtime test_diagnostics test_launcher test_performance test_compatibility test_community test_home test_home_storage test_title_catalog test_update test_backend test_sha256 test_system_snapshot test_errdisp_map test_native_boot_contract test_performance_service test_input_remapper

test_metrics: test_metrics.c $(ROOT)/app/source/core/metrics.c $(ROOT)/app/include/nova/metrics.h
	$(CC) $(CFLAGS) -I$(ROOT)/app/include test_metrics.c $(ROOT)/app/source/core/metrics.c -o $@

test_profiles: test_profiles.c \
	$(ROOT)/app/source/core/game_profile.c \
	$(ROOT)/app/source/core/profile_store.c \
	$(ROOT)/firmware/adapter/title_profile_hook.c
	$(CC) $(CFLAGS) -I$(ROOT)/app/include -I$(ROOT)/firmware/adapter \
		test_profiles.c $(ROOT)/app/source/core/game_profile.c \
		$(ROOT)/app/source/core/profile_store.c \
		$(ROOT)/firmware/adapter/title_profile_hook.c -o $@

test_runtime: test_runtime.c \
	$(ROOT)/app/source/core/game_profile.c \
	$(ROOT)/app/source/core/runtime_policy.c \
	$(ROOT)/app/source/core/resource_budget.c \
	$(ROOT)/app/source/ui/theme.c
	$(CC) $(CFLAGS) -I$(ROOT)/app/include test_runtime.c \
		$(ROOT)/app/source/core/game_profile.c \
		$(ROOT)/app/source/core/runtime_policy.c \
		$(ROOT)/app/source/core/resource_budget.c \
		$(ROOT)/app/source/ui/theme.c \
		$(ROOT)/firmware/overlay/overlay_model.c -o $@

test_diagnostics: test_diagnostics.c \
		$(ROOT)/app/source/diagnostics/error_catalog.c \
		$(ROOT)/app/source/diagnostics/error_bridge.c \
		$(ROOT)/app/source/diagnostics/event_log.c
	$(CC) $(CFLAGS) -I$(ROOT)/app/include test_diagnostics.c \
		$(ROOT)/app/source/diagnostics/error_catalog.c \
		$(ROOT)/app/source/diagnostics/error_bridge.c \
		$(ROOT)/app/source/diagnostics/event_log.c -o $@

test_launcher: test_launcher.c \
		$(ROOT)/firmware/launcher/launcher_model.c \
		$(ROOT)/app/source/diagnostics/error_catalog.c \
		$(ROOT)/app/source/diagnostics/error_bridge.c \
		$(ROOT)/app/source/diagnostics/event_log.c
	$(CC) $(CFLAGS) -I$(ROOT)/app/include -I$(ROOT)/firmware/launcher \
		test_launcher.c $(ROOT)/firmware/launcher/launcher_model.c \
		$(ROOT)/app/source/diagnostics/error_catalog.c \
		$(ROOT)/app/source/diagnostics/error_bridge.c \
		$(ROOT)/app/source/diagnostics/event_log.c -o $@

test_performance: test_performance.c $(ROOT)/firmware/adapter/performance_capabilities.c $(ROOT)/firmware/adapter/performance_capabilities.h
	$(CC) $(CFLAGS) -I$(ROOT)/firmware/adapter test_performance.c \
		$(ROOT)/firmware/adapter/performance_capabilities.c -o $@

test_compatibility: test_compatibility.c $(ROOT)/app/source/diagnostics/compatibility.c $(ROOT)/app/include/nova/compatibility.h
	$(CC) $(CFLAGS) -I$(ROOT)/app/include test_compatibility.c $(ROOT)/app/source/diagnostics/compatibility.c -o $@

test_community: test_community.c $(ROOT)/app/source/community/community_status.c \
		$(ROOT)/app/source/diagnostics/error_bridge.c \
		$(ROOT)/app/source/diagnostics/error_catalog.c
	$(CC) $(CFLAGS) -I$(ROOT)/app/include test_community.c \
		$(ROOT)/app/source/community/community_status.c \
		$(ROOT)/app/source/diagnostics/error_bridge.c \
		$(ROOT)/app/source/diagnostics/error_catalog.c -o $@

test_home: test_home.c $(ROOT)/app/source/home/home_model.c $(ROOT)/app/include/nova/home_model.h
	$(CC) $(CFLAGS) -I$(ROOT)/app/include test_home.c $(ROOT)/app/source/home/home_model.c -o $@

test_title_catalog: test_title_catalog.c $(ROOT)/app/source/titles/title_catalog.c
	$(CC) $(CFLAGS) -I$(ROOT)/app/include test_title_catalog.c $(ROOT)/app/source/titles/title_catalog.c -o $@

test_home_storage: test_home_storage.c \
		$(ROOT)/app/source/home/home_model.c \
		$(ROOT)/app/source/home/home_store.c \
		$(ROOT)/app/source/storage/home_fs.c
	$(CC) $(CFLAGS) -I$(ROOT)/app/include test_home_storage.c \
		$(ROOT)/app/source/home/home_model.c \
		$(ROOT)/app/source/home/home_store.c \
		$(ROOT)/app/source/storage/home_fs.c -o $@

test_update: test_update.c $(ROOT)/app/source/update/update.c $(ROOT)/app/source/update/sha256.c
	$(CC) $(CFLAGS) -I$(ROOT)/app/include test_update.c $(ROOT)/app/source/update/update.c $(ROOT)/app/source/update/sha256.c -o $@

test_sha256: test_sha256.c $(ROOT)/app/source/update/sha256.c
	$(CC) $(CFLAGS) -I$(ROOT)/app/include test_sha256.c $(ROOT)/app/source/update/sha256.c -o $@

test_backend: test_backend.c $(ROOT)/firmware/backend/backend.c
	$(CC) $(CFLAGS) -I$(ROOT)/firmware/backend/include test_backend.c $(ROOT)/firmware/backend/backend.c -o $@

test_system_snapshot: test_system_snapshot.c $(ROOT)/app/source/diagnostics/collector.c $(ROOT)/app/source/core/metrics.c
	$(CC) $(CFLAGS) -I$(ROOT)/tests/host/stubs -I$(ROOT)/app/include test_system_snapshot.c \
		$(ROOT)/app/source/diagnostics/collector.c $(ROOT)/app/source/core/metrics.c -o $@

test_errdisp_map: test_errdisp_map.c $(ROOT)/app/source/diagnostics/errdisp_map.c $(ROOT)/app/source/diagnostics/error_catalog.c
	$(CC) $(CFLAGS) -I$(ROOT)/app/include test_errdisp_map.c \
		$(ROOT)/app/source/diagnostics/errdisp_map.c \
		$(ROOT)/app/source/diagnostics/error_catalog.c -o $@

test_native_boot_contract: test_native_boot_contract.c $(ROOT)/firmware/native/boot_contract.c
	$(CC) $(CFLAGS) -I$(ROOT)/firmware/native test_native_boot_contract.c \
		$(ROOT)/firmware/native/boot_contract.c -o $@

test_performance_service: test_performance_service.c $(ROOT)/firmware/core/performance_service.c
	$(CC) $(CFLAGS) -I$(ROOT)/firmware/core test_performance_service.c \
		$(ROOT)/firmware/core/performance_service.c -o $@

test_input_remapper: test_input_remapper.c $(ROOT)/app/source/core/input_remapper.c
	$(CC) $(CFLAGS) -I$(ROOT)/app/include test_input_remapper.c $(ROOT)/app/source/core/input_remapper.c -o $@

run: all
	./test_metrics
	./test_profiles
	./test_runtime
	./test_diagnostics
	./test_launcher
	./test_performance
	./test_compatibility
	./test_community
	./test_home
	./test_home_storage
	./test_title_catalog
	./test_update
	./test_sha256
	./test_backend
	./test_system_snapshot
	./test_errdisp_map
	./test_native_boot_contract
	./test_performance_service
	./test_input_remapper

clean:
	rm -f test_metrics test_profiles test_runtime test_diagnostics test_launcher test_performance test_compatibility test_community test_home test_home_storage test_title_catalog test_update test_backend test_sha256 test_system_snapshot test_errdisp_map test_native_boot_contract test_performance_service test_input_remapper
