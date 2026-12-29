#include <assert.h>
#include <stdio.h>
#include "nova/community_status.h"

int main(void)
{
    NovaPulseStatus status;
    nova_pulse_init(&status);
    assert(!status.opted_in && !status.has_count && !status.has_error && status.state == NOVA_PULSE_DISABLED);
    assert(nova_pulse_status_code(&status) == NOVA_ERROR_NONE);
    assert(!nova_pulse_apply_aggregate_count(&status, 37U, 2U));
    nova_pulse_set_opt_in(&status, true, false);
    assert(status.opted_in && status.state == NOVA_PULSE_BACKEND_NOT_CONFIGURED);
    assert(status.has_error && status.last_error.code == NOVA_ERROR_PULSE_BACKEND_NOT_CONFIGURED);
    assert(nova_pulse_status_code(&status) == NOVA_ERROR_PULSE_BACKEND_NOT_CONFIGURED);
    nova_pulse_mark_connecting(&status);
    assert(status.state == NOVA_PULSE_CONNECTING && !status.has_error);
    assert(nova_pulse_apply_aggregate_count(&status, 37U, 2U));
    assert(status.has_count && status.active_sessions == 37U && status.state == NOVA_PULSE_ONLINE);
    nova_pulse_mark_offline(&status);
    assert(status.state == NOVA_PULSE_OFFLINE && !status.has_count && status.active_sessions == 0U);
    assert(status.sample_age_seconds == 0U);
    assert(status.has_error && status.last_error.code == NOVA_ERROR_PULSE_NETWORK_UNAVAILABLE);
    nova_pulse_mark_failure(&status, NOVA_EXTERNAL_FAILURE_TIMEOUT,
                            NOVA_ERROR_ORIGIN_NETWORK, 0xDEADBEEFU, true);
    assert(status.has_error && status.last_error.code == NOVA_ERROR_PULSE_TIMEOUT);
    assert(status.last_error.has_native_code && status.last_error.native_code == 0xDEADBEEFU);
    nova_pulse_mark_connecting(&status);
    assert(status.state == NOVA_PULSE_CONNECTING && !status.has_count && status.active_sessions == 0U);
    assert(!nova_pulse_apply_aggregate_count(&status, 37U, NOVA_PULSE_MAX_SAMPLE_AGE_SECONDS + 1U));
    assert(status.state == NOVA_PULSE_STALE && !status.has_count);
    assert(status.active_sessions == 0U);
    assert(status.has_error && status.last_error.code == NOVA_ERROR_PULSE_STALE_RESPONSE);
    assert(!nova_pulse_apply_aggregate_count(&status, NOVA_PULSE_MAX_SESSIONS + 1U, 1U));
    assert(status.state == NOVA_PULSE_INVALID_RESPONSE);
    assert(status.active_sessions == 0U);
    nova_pulse_set_opt_in(&status, false, false);
    assert(!status.opted_in && !status.has_count && !status.has_error && status.state == NOVA_PULSE_DISABLED);
    puts("NoVaCORE NovaPulse privacy/state tests: PASS");
    return 0;
}
