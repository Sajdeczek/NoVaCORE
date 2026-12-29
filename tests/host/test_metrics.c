#include <assert.h>
#include <stdio.h>
#include "nova/metrics.h"

int main(void)
{
    NovaMemorySnapshot snapshot;

    assert(nova_memory_snapshot_make(&snapshot, 1024U * 1024U, 256U * 1024U));
    assert(snapshot.valid);
    assert(snapshot.free_bytes == 768U * 1024U);
    assert(nova_bytes_to_kib(snapshot.total_bytes) == 1024U);
    assert(nova_memory_used_percent(&snapshot) == 25U);

    assert(nova_memory_snapshot_make(&snapshot, 100U, 0U));
    assert(nova_memory_used_percent(&snapshot) == 0U);
    assert(nova_memory_snapshot_make(&snapshot, 100U, 100U));
    assert(nova_memory_used_percent(&snapshot) == 100U);

    assert(!nova_memory_snapshot_make(&snapshot, 0U, 0U));
    assert(!snapshot.valid);
    assert(!nova_memory_snapshot_make(&snapshot, 100U, 101U));
    assert(!snapshot.valid);
    assert(nova_memory_used_percent(&snapshot) == 0U);
    assert(!nova_memory_snapshot_make(NULL, 100U, 10U));
    assert(nova_bytes_to_kib(2047U) == 1U);

    puts("NoVaCORE host tests: PASS");
    return 0;
}
