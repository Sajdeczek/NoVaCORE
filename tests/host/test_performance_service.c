#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>

#include "performance_service.h"

typedef struct MockPlatform {
    NovaPerformanceState state;
    bool fail_read;
    bool fail_clock;
    bool fail_l2;
    unsigned int clock_writes;
    unsigned int l2_writes;
} MockPlatform;

static bool read_state(void *context, NovaPerformanceState *out)
{
    MockPlatform *mock = (MockPlatform *)context;
    if (mock->fail_read) return false;
    *out = mock->state;
    return true;
}

static bool toggle_clock(void *context)
{
    MockPlatform *mock = (MockPlatform *)context;
    ++mock->clock_writes;
    if (mock->fail_clock) return false;
    mock->state.cpu_clock_mhz = mock->state.cpu_clock_mhz == 268U ? 804U : 268U;
    return true;
}

static bool toggle_clock_noop(void *context)
{
    MockPlatform *mock = (MockPlatform *)context;
    ++mock->clock_writes;
    return true;
}

static bool toggle_l2(void *context)
{
    MockPlatform *mock = (MockPlatform *)context;
    ++mock->l2_writes;
    if (mock->fail_l2) return false;
    mock->state.l2_cache_enabled = !mock->state.l2_cache_enabled;
    return true;
}

static NovaPerformancePlatform make_platform(MockPlatform *mock)
{
    NovaPerformancePlatform platform;
    platform.context = mock;
    platform.read_state = read_state;
    platform.toggle_cpu_clock = toggle_clock;
    platform.toggle_l2_cache = toggle_l2;
    return platform;
}

static void test_new3ds_cpu_policy(void)
{
    MockPlatform mock = {{268U, 804U, false}, false, false, false, 0U, 0U};
    NovaPerformancePlatform platform = make_platform(&mock);
    NovaPerformanceState state;
    assert(nova_performance_apply(NOVA_PERFORMANCE_TOGGLE_CPU_BOOST,
                                  true, true, &platform, &state) == NOVA_PERFORMANCE_APPLIED);
    assert(state.cpu_clock_mhz == 804U);
    assert(mock.clock_writes == 1U);
}

static void test_l2_policy(void)
{
    MockPlatform mock = {{268U, 804U, false}, false, false, false, 0U, 0U};
    NovaPerformancePlatform platform = make_platform(&mock);
    NovaPerformanceState state;
    assert(nova_performance_apply(NOVA_PERFORMANCE_TOGGLE_L2_CACHE,
                                  true, true, &platform, &state) == NOVA_PERFORMANCE_APPLIED);
    assert(state.l2_cache_enabled);
    assert(mock.l2_writes == 1U);
}

static void test_restore_standard(void)
{
    MockPlatform mock = {{804U, 804U, true}, false, false, false, 0U, 0U};
    NovaPerformancePlatform platform = make_platform(&mock);
    NovaPerformanceState state;
    assert(nova_performance_apply(NOVA_PERFORMANCE_RESTORE_STANDARD,
                                  true, true, &platform, &state) == NOVA_PERFORMANCE_APPLIED);
    assert(state.cpu_clock_mhz == 268U);
    assert(!state.l2_cache_enabled);
    assert(mock.clock_writes == 1U && mock.l2_writes == 1U);
}

static void test_old3ds_never_calls_new3ds_controls(void)
{
    MockPlatform mock = {{268U, 804U, false}, false, false, false, 0U, 0U};
    NovaPerformancePlatform platform = make_platform(&mock);
    NovaPerformanceState state;
    assert(nova_performance_apply(NOVA_PERFORMANCE_TOGGLE_CPU_BOOST,
                                  true, false, &platform, &state) == NOVA_PERFORMANCE_UNSUPPORTED_MODEL);
    assert(mock.clock_writes == 0U && mock.l2_writes == 0U);
}

static void test_unknown_model_is_rejected(void)
{
    MockPlatform mock = {{268U, 804U, false}, false, false, false, 0U, 0U};
    NovaPerformancePlatform platform = make_platform(&mock);
    NovaPerformanceState state;
    assert(nova_performance_apply(NOVA_PERFORMANCE_TOGGLE_L2_CACHE,
                                  false, true, &platform, &state) == NOVA_PERFORMANCE_UNSUPPORTED_MODEL);
    assert(mock.l2_writes == 0U);
}

static void test_read_and_write_failures(void)
{
    MockPlatform mock = {{268U, 804U, false}, true, false, false, 0U, 0U};
    NovaPerformancePlatform platform = make_platform(&mock);
    NovaPerformanceState state;
    assert(nova_performance_apply(NOVA_PERFORMANCE_TOGGLE_CPU_BOOST,
                                  true, true, &platform, &state) == NOVA_PERFORMANCE_READ_FAILED);
    assert(mock.clock_writes == 0U);
    mock.fail_read = false;
    mock.fail_clock = true;
    assert(nova_performance_apply(NOVA_PERFORMANCE_TOGGLE_CPU_BOOST,
                                  true, true, &platform, &state) == NOVA_PERFORMANCE_WRITE_FAILED);
    mock.fail_clock = false;
    /* A backend that reports success without changing hardware is rejected. */
    platform.toggle_cpu_clock = toggle_clock_noop;
    assert(nova_performance_apply(NOVA_PERFORMANCE_TOGGLE_CPU_BOOST,
                                  true, true, &platform, &state) == NOVA_PERFORMANCE_WRITE_FAILED);
}

int main(void)
{
    test_new3ds_cpu_policy();
    test_l2_policy();
    test_restore_standard();
    test_old3ds_never_calls_new3ds_controls();
    test_unknown_model_is_rejected();
    test_read_and_write_failures();
    puts("NoVaCORE-owned performance service tests: PASS");
    return 0;
}
