#include "board.h"
#include <ti/devices/msp/msp.h>

int main(void)
{
    if (!board_init()) {
        for (;;) __WFI();
    }

    for (;;) {
        board_service();
        __disable_irq();
        if (board_work_pending()) {
            __enable_irq();
            continue;
        }
        __DSB();
        __WFI();
        __enable_irq();
    }
}
