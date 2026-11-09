#include "stack.h"
#include <stddef.h>
bool rtostwin_health_stack_begin(rtostwin_health_stack_scan_t *scan,
                                 const volatile uint32_t *words, uint32_t count,
                                 uint32_t pattern, uint32_t generation)
{
    if (scan==NULL) return false;
    scan->active=false;
    if (words==NULL || count==0u || generation==0u) return false;
    scan->words=words; scan->count=count; scan->pattern=pattern;
    scan->generation=generation; scan->offset=0u; scan->active=true;
    return true;
}
bool rtostwin_health_stack_step(rtostwin_health_stack_scan_t *scan,
                                uint32_t generation, uint32_t budget,
                                uint32_t *value, uint32_t *words_read)
{
    if (value==NULL || words_read==NULL) return false;
    *value=*words_read=0u;
    if (scan==NULL || !scan->active || generation!=scan->generation || budget==0u) return false;
    if (budget>64u) budget=64u;
    while (*words_read<budget && scan->offset<scan->count) {
        uint32_t word=scan->words[scan->offset];
        ++*words_read;
        if (word!=scan->pattern) { *value=scan->offset; scan->active=false; return true; }
        ++scan->offset;
    }
    if (scan->offset==scan->count) { *value=scan->offset; scan->active=false; return true; }
    return false;
}
