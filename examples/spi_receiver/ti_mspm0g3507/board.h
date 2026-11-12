#ifndef RTOSTWIN_MSPM0_SPI_RECEIVER_BOARD_H
#define RTOSTWIN_MSPM0_SPI_RECEIVER_BOARD_H

#include <stdbool.h>

bool board_init(void);
void board_service(void);
bool board_work_pending(void);

#endif
