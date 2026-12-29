#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "nova/update.h"

static bool accept_test_signature(const char *payload, size_t length,
                                  const char *signature, const char *key_id,
                                  void *context)
{
    const bool *accept = (const bool *)context;
    assert(payload != NULL && length > 0U);
    assert(signature != NULL && strlen(signature) == NOVA_UPDATE_ED25519_HEX_LENGTH);
    assert(key_id != NULL && strcmp(key_id, "test-key") == 0);
    return accept != NULL && *accept;
}

static void fill_manifest(NovaUpdateManifest *manifest)
{
    memset(manifest, 0, sizeof(*manifest));
    manifest->version.major = 0U;
    manifest->version.minor = 17U;
    manifest->version.patch = 0U;
    (void)snprintf(manifest->channel, sizeof(manifest->channel), "dev");
    manifest->supported_models = NOVA_UPDATE_MODEL_OLD3DS | NOVA_UPDATE_MODEL_NEW3DS;
    manifest->min_boot9strap_major = 1U;
    manifest->min_boot9strap_minor = 4U;
    manifest->package_size = 8192U;
    (void)snprintf(manifest->package_url, sizeof(manifest->package_url),
                   "https://github.com/example/novacore/releases/download/v0.17/NoVaCORE-SD.zip");
    memset(manifest->sha256_hex, 'a', NOVA_UPDATE_SHA256_HEX_LENGTH);
    manifest->sha256_hex[NOVA_UPDATE_SHA256_HEX_LENGTH] = '\0';
    memset(manifest->signature_hex, 'b', NOVA_UPDATE_ED25519_HEX_LENGTH);
    manifest->signature_hex[NOVA_UPDATE_ED25519_HEX_LENGTH] = '\0';
    (void)snprintf(manifest->key_id, sizeof(manifest->key_id), "test-key");
}

static NovaUpdateDevice old3ds_device(void)
{
    NovaUpdateDevice device;
    memset(&device, 0, sizeof(device));
    device.current_version.major = 0U;
    device.current_version.minor = 16U;
    device.current_version.patch = 0U;
    device.boot9strap_major = 1U;
    device.boot9strap_minor = 4U;
    device.is_new3ds = false;
    return device;
}

static void test_manifest_and_secure_staging(void)
{
    NovaUpdateManifest manifest;
    NovaUpdateDevice device = old3ds_device();
    NovaUpdateManager manager;
    bool signature_ok = true;
    NovaUpdateError error;
    char payload[640];
    size_t written = 0U;
    NovaSha256 sha;
    uint8_t digest[32];
    uint8_t package_bytes[8192];
    memset(package_bytes, 0x5a, sizeof(package_bytes));

    fill_manifest(&manifest);
    nova_sha256_init(&sha);
    assert(nova_sha256_update(&sha, package_bytes, 2048U));
    assert(nova_sha256_update(&sha, package_bytes + 2048U, 4096U));
    assert(nova_sha256_update(&sha, package_bytes + 6144U, 2048U));
    assert(nova_sha256_final(&sha, digest));
    assert(nova_sha256_to_hex(digest, manifest.sha256_hex));
    assert(nova_update_manifest_is_well_formed(&manifest, &error));
    assert(error == NOVA_UPDATE_ERROR_NONE);
    assert(nova_update_build_signed_payload(&manifest, payload, sizeof(payload), &written));
    assert(written > 0U && strstr(payload, "version=0.17.0") != NULL);

    assert(nova_update_check_manifest(&manager, &manifest, &device,
        accept_test_signature, &signature_ok) == NOVA_UPDATE_STATUS_AVAILABLE);
    assert(nova_update_begin_download(&manager));
    assert(nova_update_report_download(&manager, 4096U));
    assert(nova_update_report_download(&manager, 8192U));
    assert(nova_update_finish_download(&manager, 8192U));
    assert(manager.status == NOVA_UPDATE_STATUS_VERIFYING);
    assert(nova_update_finish_verification_digest(&manager, digest));
    assert(manager.status == NOVA_UPDATE_STATUS_STAGED);
    assert(manager.error == NOVA_UPDATE_ERROR_NONE);

    /* The state machine stages an artifact; it has no API to overwrite boot.firm. */
    nova_update_cancel(&manager);
    assert(manager.status == NOVA_UPDATE_STATUS_DISABLED);
}

static void test_rejections(void)
{
    NovaUpdateManifest manifest;
    NovaUpdateDevice device = old3ds_device();
    NovaUpdateManager manager;
    bool signature_ok = true;
    NovaUpdateError error;

    fill_manifest(&manifest);
    (void)snprintf(manifest.package_url, sizeof(manifest.package_url), "http://example.invalid/update.zip");
    assert(!nova_update_manifest_is_well_formed(&manifest, &error));
    assert(error == NOVA_UPDATE_ERROR_UNSAFE_URL);

    fill_manifest(&manifest);
    manifest.supported_models = NOVA_UPDATE_MODEL_NEW3DS;
    assert(nova_update_check_manifest(&manager, &manifest, &device,
        accept_test_signature, &signature_ok) == NOVA_UPDATE_STATUS_FAILED);
    assert(manager.error == NOVA_UPDATE_ERROR_UNSUPPORTED_MODEL);

    fill_manifest(&manifest);
    manifest.min_boot9strap_major = 2U;
    assert(nova_update_check_manifest(&manager, &manifest, &device,
        accept_test_signature, &signature_ok) == NOVA_UPDATE_STATUS_FAILED);
    assert(manager.error == NOVA_UPDATE_ERROR_BOOT9STRAP_TOO_OLD);

    fill_manifest(&manifest);
    (void)snprintf(manifest.key_id, sizeof(manifest.key_id), "test\nkey");
    assert(!nova_update_manifest_is_well_formed(&manifest, &error));
    assert(error == NOVA_UPDATE_ERROR_INVALID_MANIFEST);

    fill_manifest(&manifest);
    signature_ok = false;
    assert(nova_update_check_manifest(&manager, &manifest, &device,
        accept_test_signature, &signature_ok) == NOVA_UPDATE_STATUS_FAILED);
    assert(manager.error == NOVA_UPDATE_ERROR_SIGNATURE_REJECTED);

    fill_manifest(&manifest);
    assert(nova_update_check_manifest(&manager, &manifest, &device,
        NULL, NULL) == NOVA_UPDATE_STATUS_FAILED);
    assert(manager.error == NOVA_UPDATE_ERROR_SIGNATURE_REJECTED);
}

static void test_bad_downloads_and_versions(void)
{
    NovaUpdateManifest manifest;
    NovaUpdateDevice device = old3ds_device();
    NovaUpdateManager manager;
    bool signature_ok = true;

    fill_manifest(&manifest);
    assert(nova_update_check_manifest(&manager, &manifest, &device,
        accept_test_signature, &signature_ok) == NOVA_UPDATE_STATUS_AVAILABLE);
    assert(nova_update_begin_download(&manager));
    assert(!nova_update_report_download(&manager, 9000U));
    assert(!nova_update_finish_download(&manager, 8192U));
    assert(manager.error == NOVA_UPDATE_ERROR_SIZE_MISMATCH);

    fill_manifest(&manifest);
    assert(nova_update_check_manifest(&manager, &manifest, &device,
        accept_test_signature, &signature_ok) == NOVA_UPDATE_STATUS_AVAILABLE);
    assert(nova_update_begin_download(&manager));
    assert(nova_update_report_download(&manager, 8192U));
    assert(nova_update_finish_download(&manager, 8192U));
    {
        uint8_t incorrect_digest[32] = { 0U };
        assert(!nova_update_finish_verification_digest(&manager, incorrect_digest));
    }
    assert(manager.error == NOVA_UPDATE_ERROR_HASH_REJECTED);

    fill_manifest(&manifest);
    device.current_version = manifest.version;
    assert(nova_update_check_manifest(&manager, &manifest, &device,
        accept_test_signature, &signature_ok) == NOVA_UPDATE_STATUS_CURRENT);
    assert(manager.error == NOVA_UPDATE_ERROR_NO_UPDATE);
    assert(nova_semver_compare((NovaSemanticVersion){1U, 0U, 0U},
                               (NovaSemanticVersion){0U, 99U, 99U}) > 0);
}

int main(void)
{
    test_manifest_and_secure_staging();
    test_rejections();
    test_bad_downloads_and_versions();
    puts("NoVaCORE secure update-state tests: PASS");
    return 0;
}
