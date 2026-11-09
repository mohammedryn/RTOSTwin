#include "board.h"
#include "stm32f4xx.h"
#include <rtostwin/cortex_m_clock.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/port.h>
#include <rtostwin/stm32f4_uart_dma.h>

static bool wait_bits(volatile uint32_t *reg,uint32_t mask,uint32_t expected)
{
    for (uint32_t budget = 2000000u; budget != 0u; budget--)
        if ((*reg & mask) == expected) return true;
    return false;
}

bool board_init(void)
{
    /* Fresh-reset reference only: HSI16 -> PLL84, APB1=42/APB2=84 MHz.
     * No implicit bootloader clock takeover. Supply must be 2.7-3.6 V. */
    if ((RCC->CFGR & RCC_CFGR_SWS) != RCC_CFGR_SWS_HSI) return false;
    RCC->APB1ENR |= RCC_APB1ENR_PWREN;
    (void)RCC->APB1ENR;
    PWR->CR = (PWR->CR & ~PWR_CR_VOS) | PWR_CR_VOS_1;
    if (!wait_bits(&PWR->CSR,PWR_CSR_VOSRDY,PWR_CSR_VOSRDY)) return false;
    RCC->CR &= ~RCC_CR_PLLON;
    if (!wait_bits(&RCC->CR,RCC_CR_PLLRDY,0u)) return false;
    FLASH->ACR = FLASH_ACR_LATENCY_2WS | FLASH_ACR_ICEN | FLASH_ACR_DCEN | FLASH_ACR_PRFTEN;
    if (!wait_bits(&FLASH->ACR,FLASH_ACR_LATENCY,FLASH_ACR_LATENCY_2WS)) return false;
    RCC->PLLCFGR = 16u | (336u<<6) | (1u<<16) | (7u<<24);
    RCC->CFGR = (RCC->CFGR & ~(RCC_CFGR_HPRE|RCC_CFGR_PPRE1|RCC_CFGR_PPRE2)) | RCC_CFGR_PPRE1_DIV2;
    RCC->CR |= RCC_CR_PLLON;
    if (!wait_bits(&RCC->CR,RCC_CR_PLLRDY,RCC_CR_PLLRDY)) return false;
    RCC->CFGR = (RCC->CFGR & ~RCC_CFGR_SW) | RCC_CFGR_SW_PLL;
    if (!wait_bits(&RCC->CFGR,RCC_CFGR_SWS,RCC_CFGR_SWS_PLL)) return false;
    SystemCoreClock = 84000000u;

    RCC->AHB1ENR |= RCC_AHB1ENR_GPIOAEN | RCC_AHB1ENR_DMA1EN;
    RCC->APB1ENR |= RCC_APB1ENR_USART2EN;
    (void)RCC->AHB1ENR;
    GPIOA->MODER = (GPIOA->MODER & ~((3u<<4)|(3u<<10))) | (2u<<4) | (1u<<10);
    GPIOA->AFR[0] = (GPIOA->AFR[0] & ~(15u<<8)) | (7u<<8); /* PA2 USART2 TX */
    USART2->CR1 = 0u;
    USART2->CR2 = 0u;
    USART2->CR3 = 0u;
    USART2->BRR = (42000000u + 921600u/2u) / 921600u;
    USART2->CR1 = USART_CR1_TE | USART_CR1_UE;
    NVIC_SetPriority(USART2_IRQn,6u);
    NVIC_EnableIRQ(USART2_IRQn);
    NVIC_SetPriority(DMA1_Stream6_IRQn,6u);
    NVIC_EnableIRQ(DMA1_Stream6_IRQn);
    if (rtostwin_stm32f4_uart_dma_init() != RTOSTWIN_STATUS_OK) return false;
    return rtostwin_dwt_clock_init(1000u) == RTOSTWIN_STATUS_OK;
}

void board_toggle_led(void) { GPIOA->ODR ^= (1u<<5); }
void board_service_transport(void) { (void)rtostwin_stm32f4_uart_dma_service(); }
uint32_t board_timestamp_frequency(void) { return 84000000u; }
uint64_t rtostwin_application_service_guard(void) { return rtostwin_example_milliseconds; }

rtostwin_status_t rtostwin_port_tx_start(const uint8_t *data,size_t length)
{
    return rtostwin_stm32f4_uart_dma_tx_start(data,length);
}

void USART2_IRQHandler(void)
{
    rtostwin_stm32f4_uart_dma_uart_irq();
}
void DMA1_Stream6_IRQHandler(void) { rtostwin_stm32f4_uart_dma_irq(); }
