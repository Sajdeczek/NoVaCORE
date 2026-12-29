#include <assert.h>
#include <stdio.h>
#include "nova/backend.h"

int main(void)
{
    NovaBackendStatus status;
    nova_backend_get_status(&status);
    assert(status.active_backend == NOVA_BACKEND_LUMA_HYBRID);
    assert(!status.native_backend_ready);
    assert(status.luma_compatibility_available);
    assert(nova_backend_has_capability(&status, NOVA_BACKEND_CAP_PLUGIN_LOADER));
    assert(nova_backend_has_capability(&status, NOVA_BACKEND_CAP_RECOVERY_CHAINLOAD));
    assert(nova_backend_has_capability(&status, NOVA_BACKEND_CAP_NOVAHOME_DASHBOARD));
    assert(nova_backend_has_capability(&status, NOVA_BACKEND_CAP_NOVACORE_ERRDISP));
    assert(nova_backend_has_capability(&status, NOVA_BACKEND_CAP_NOVA_PERFORMANCE_POLICY));
    assert(!nova_backend_has_capability(&status, NOVA_BACKEND_CAP_FIRMWARE_UPDATE));
    assert(nova_backend_name(NOVA_BACKEND_NATIVE_EXPERIMENTAL)[0] != '\0');
    puts("NoVaCORE backend capability tests: PASS");
    return 0;
}
