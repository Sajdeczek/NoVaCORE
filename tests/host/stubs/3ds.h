#ifndef NOVA_TEST_3DS_H
#define NOVA_TEST_3DS_H
#include <stdbool.h>
#include <stdint.h>
typedef int32_t Result;
typedef uint32_t u32;
#define R_SUCCEEDED(value) ((value) >= 0)
#define MEMREGION_APPLICATION 0
Result APT_CheckNew3DS(bool *is_new);
Result APT_GetAppCpuTimeLimit(u32 *limit);
u32 osGetApplicationMemType(void);
u32 osGetMemRegionSize(int region);
u32 osGetMemRegionUsed(int region);
#endif
