#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "performance_capabilities.h"

static void test_old3ds_capabilities(void)
{
    NovaPerformanceCapabilities caps;
    nova_performance_get_capabilities(true, false, &caps);
    assert(caps.model_known);
    assert(!caps.is_new3ds);
    assert(!caps.supports_clock_boost);
    assert(!caps.supports_old3ds_300mhz);
    assert(!caps.supports_l2_cache_toggle);
    assert(!caps.supports_cpu_underclock);
    assert(!caps.supports_cpu_voltage_control);
    assert(caps.standard_clock_mhz == 268U);
    assert(caps.boost_clock_mhz == 0U);
}

static void test_new3ds_capabilities(void)
{
    NovaPerformanceCapabilities caps;
    nova_performance_get_capabilities(true, true, &caps);
    assert(caps.model_known);
    assert(caps.is_new3ds);
    assert(caps.supports_clock_boost);
    assert(!caps.supports_old3ds_300mhz);
    assert(caps.supports_l2_cache_toggle);
    assert(!caps.supports_cpu_underclock);
    assert(!caps.supports_cpu_voltage_control);
    assert(caps.standard_clock_mhz == 268U);
    assert(caps.boost_clock_mhz == 804U);
}

static void test_unknown_model_is_conservative(void)
{
    NovaPerformanceCapabilities caps;
    memset(&caps, 0xA5, sizeof(caps));
    nova_performance_get_capabilities(false, true, &caps);
    assert(!caps.model_known);
    assert(!caps.is_new3ds);
    assert(!caps.supports_clock_boost);
    assert(!caps.supports_old3ds_300mhz);
    assert(!caps.supports_l2_cache_toggle);
    assert(!caps.supports_cpu_underclock);
    assert(!caps.supports_cpu_voltage_control);
    assert(caps.standard_clock_mhz == 268U);
    assert(caps.boost_clock_mhz == 0U);
}

int main(void)
{
    test_old3ds_capabilities();
    test_new3ds_capabilities();
    test_unknown_model_is_conservative();
    puts("NoVaCORE performance capability tests: PASS");
    return 0;
}
