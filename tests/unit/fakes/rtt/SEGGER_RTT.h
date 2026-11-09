#ifndef TEST_SEGGER_RTT_H
#define TEST_SEGGER_RTT_H
#define SEGGER_RTT_MAX_NUM_UP_BUFFERS 3u
#define SEGGER_RTT_MODE_NO_BLOCK_SKIP 0u
int SEGGER_RTT_ConfigUpBuffer(unsigned channel, const char *name, void *buffer, unsigned size, unsigned flags);
unsigned SEGGER_RTT_WriteSkipNoLock(unsigned channel, const void *buffer, unsigned size);
#endif
