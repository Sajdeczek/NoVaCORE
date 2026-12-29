#include <3ds.h>
#include <assert.h>
#include <stdio.h>
#include "nova/system_snapshot.h"

static Result model_result;
static Result cpu_result;
static bool model_is_new;
static u32 cpu_limit;

Result APT_CheckNew3DS(bool *is_new)
{
    if (model_result >= 0 && is_new != NULL) *is_new = model_is_new;
    return model_result;
}

Result APT_GetAppCpuTimeLimit(u32 *limit)
{
    if (cpu_result >= 0 && limit != NULL) *limit = cpu_limit;
    return cpu_result;
}

u32 osGetApplicationMemType(void) { return 7U; }
u32 osGetMemRegionSize(int region) { (void)region; return 1024U * 1024U; }
u32 osGetMemRegionUsed(int region) { (void)region; return 512U * 1024U; }

int main(void)
{
    NovaSystemSnapshot snapshot;

    model_result = 0;
    cpu_result = 0;
    model_is_new = false;
    cpu_limit = 80U;
    nova_system_snapshot_collect(&snapshot);
    assert(snapshot.model_known && !snapshot.is_new3ds);
    assert(snapshot.cpu_limit_valid && snapshot.cpu_time_limit_percent == 80U);
    assert(!snapshot.model_query_failed && !snapshot.cpu_limit_query_failed);
    assert(snapshot.application_memory.valid);
    assert(snapshot.application_memory.free_bytes == 512U * 1024U);

    model_result = -0x1234;
    cpu_result = -0x2345;
    nova_system_snapshot_collect(&snapshot);
    assert(!snapshot.model_known && snapshot.model_query_failed);
    assert(snapshot.model_query_result == (uint32_t)model_result);
    assert(!snapshot.cpu_limit_valid && snapshot.cpu_limit_query_failed);
    assert(snapshot.cpu_limit_query_result == (uint32_t)cpu_result);

    puts("NoVaCORE system snapshot failure metadata tests: PASS");
    return 0;
}
