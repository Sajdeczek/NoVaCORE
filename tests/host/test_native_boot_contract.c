#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "boot_contract.h"

static NovaNativeBootEvidence valid_evidence(void)
{
    NovaNativeBootEvidence evidence;
    memset(&evidence, 0, sizeof(evidence));
    evidence.model = NOVA_NATIVE_MODEL_OLD_3DS;
    evidence.model_supported = true;
    evidence.arm9_section_valid = true;
    evidence.arm11_section_valid = true;
    evidence.image_integrity_valid = true;
    evidence.storage_ready = true;
    evidence.horizon_patch_set_complete = true;
    evidence.configuration_valid = true;
    evidence.recovery_payload_available = true;
    return evidence;
}

int main(void)
{
    NovaNativeBootEvidence evidence = valid_evidence();
    NovaNativeBootDecision decision;

    decision = nova_native_boot_evaluate(&evidence);
    assert(decision.action == NOVA_NATIVE_BOOT_HANDOFF_HORIZON);
    assert(decision.blocker == NOVA_NATIVE_BOOT_BLOCK_NONE);
    assert(decision.permit_horizon_handoff);
    assert(!decision.use_safe_configuration_defaults);

    evidence.configuration_valid = false;
    decision = nova_native_boot_evaluate(&evidence);
    assert(decision.action == NOVA_NATIVE_BOOT_HANDOFF_HORIZON);
    assert(decision.use_safe_configuration_defaults);

    evidence = valid_evidence();
    evidence.arm11_section_valid = false;
    decision = nova_native_boot_evaluate(&evidence);
    assert(decision.action == NOVA_NATIVE_BOOT_ENTER_RECOVERY);
    assert(decision.blocker == NOVA_NATIVE_BOOT_BLOCK_IMAGE_INTEGRITY);
    assert(!decision.permit_horizon_handoff);

    evidence.recovery_payload_available = false;
    decision = nova_native_boot_evaluate(&evidence);
    assert(decision.action == NOVA_NATIVE_BOOT_HALT_SAFE);
    assert(!decision.permit_horizon_handoff);

    evidence = valid_evidence();
    evidence.model = NOVA_NATIVE_MODEL_UNKNOWN;
    decision = nova_native_boot_evaluate(&evidence);
    assert(decision.blocker == NOVA_NATIVE_BOOT_BLOCK_UNSUPPORTED_MODEL);

    evidence = valid_evidence();
    evidence.storage_ready = false;
    decision = nova_native_boot_evaluate(&evidence);
    assert(decision.blocker == NOVA_NATIVE_BOOT_BLOCK_STORAGE_UNAVAILABLE);

    evidence = valid_evidence();
    evidence.horizon_patch_set_complete = false;
    decision = nova_native_boot_evaluate(&evidence);
    assert(decision.blocker == NOVA_NATIVE_BOOT_BLOCK_PATCH_SET_INCOMPLETE);

    decision = nova_native_boot_evaluate(NULL);
    assert(decision.action == NOVA_NATIVE_BOOT_HALT_SAFE);
    assert(decision.blocker == NOVA_NATIVE_BOOT_BLOCK_INVALID_EVIDENCE);
    assert(!decision.permit_horizon_handoff);

    puts("NoVaCORE native boot contract tests: PASS");
    return 0;
}
