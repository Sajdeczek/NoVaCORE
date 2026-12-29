#include <assert.h>
#include <stdio.h>
#include "nova/compatibility.h"

int main(void)
{
    NovaCompatibilityReport report;
    nova_compatibility_report_init(&report);
    assert(report.is_luma_based_fork);
    assert(report.upstream_plugin_loader_retained);
    assert(!report.plugin_loader_runtime_verified);
    assert(!report.identity_spoofing_enabled);
    assert(report.stock_luma_chainloader_retained);
    assert(report.ctgp_status == NOVA_CTGP_STATUS_UNVERIFIED_FORK);
    assert(nova_ctgp_status_name(report.ctgp_status) != NULL);
    puts("NoVaCORE compatibility policy tests: PASS");
    return 0;
}
