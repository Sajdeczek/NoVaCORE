#include <assert.h>
#include <stdio.h>

#include "nova/errdisp_map.h"
#include "nova/error_catalog.h"

int main(void)
{
    assert(nova_errdisp_code_from_class(NOVA_ERRDISP_CLASS_MEDIA_REMOVED) == NOVA_ERROR_CFW_MEDIA_REMOVED);
    assert(nova_errdisp_code_from_class(NOVA_ERRDISP_CLASS_STORAGE_INTEGRITY) == NOVA_ERROR_CFW_STORAGE_INTEGRITY);
    assert(nova_errdisp_code_from_class(NOVA_ERRDISP_CLASS_STORAGE_FAILURE) == NOVA_ERROR_CFW_STORAGE_FAILURE);
    assert(nova_errdisp_code_from_class(NOVA_ERRDISP_CLASS_CPU_EXCEPTION) == NOVA_ERROR_CFW_CPU_EXCEPTION);
    assert(nova_errdisp_code_from_class(NOVA_ERRDISP_CLASS_COMPONENT_FAILURE) == NOVA_ERROR_CFW_COMPONENT_FAILURE);
    assert(nova_errdisp_code_from_class(NOVA_ERRDISP_CLASS_GENERIC_FAILURE) == NOVA_ERROR_CFW_GENERIC_FAILURE);
    assert(nova_errdisp_code_from_class(NOVA_ERRDISP_CLASS_UNKNOWN) == NOVA_ERROR_CFW_UNCLASSIFIED);
    assert(nova_errdisp_code_from_class((NovaErrDispClass)99) == NOVA_ERROR_CFW_UNCLASSIFIED);
    assert(nova_errdisp_summary_from_class(NOVA_ERRDISP_CLASS_MEDIA_REMOVED) != NULL);
    assert(nova_errdisp_summary_from_class(NOVA_ERRDISP_CLASS_UNKNOWN) != NULL);
    assert(nova_errdisp_summary_from_class((NovaErrDispClass)99) != NULL);
    assert(nova_error_catalog_status(NOVA_ERROR_CFW_MEDIA_REMOVED) == NOVA_ERROR_CATALOG_CONDITIONAL);
    assert(nova_error_lookup(NOVA_ERROR_CFW_CPU_EXCEPTION) != NULL);
    puts("NoVaCORE ErrDisp mapping tests: PASS");
    return 0;
}
