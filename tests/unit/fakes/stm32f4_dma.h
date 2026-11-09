#ifndef RTOSTWIN_FAKE_STM32F4_DMA_H
#define RTOSTWIN_FAKE_STM32F4_DMA_H
#include <stdint.h>
#define STM32F401xE 1
typedef struct { uint32_t CR, NDTR; uintptr_t PAR, M0AR; uint32_t FCR; } fake_dma_stream_t;
typedef struct { uint32_t HISR, HIFCR; } fake_dma_t;
typedef struct { uint32_t SR, DR, BRR, CR1, CR2, CR3; } fake_usart_t;
typedef struct { uint32_t AHB1ENR; } fake_rcc_t;
extern fake_dma_stream_t test_dma_stream;
extern fake_dma_t test_dma;
extern fake_usart_t test_usart;
extern fake_rcc_t test_rcc;
#define DMA1_Stream6 (&test_dma_stream)
#define DMA1 (&test_dma)
#define USART2 (&test_usart)
#define RCC (&test_rcc)
#define RCC_AHB1ENR_DMA1EN (1u << 21)
#define USART_CR1_UE (1u << 13)
#define USART_CR1_TE (1u << 3)
#define USART_CR1_TXEIE (1u << 7)
#define USART_CR1_TCIE (1u << 6)
#define USART_CR3_DMAT (1u << 7)
#define USART_SR_TC (1u << 6)
#define DMA_SxCR_EN 1u
#define DMA_SxCR_TCIE (1u << 4)
#define DMA_SxCR_TEIE (1u << 2)
#define DMA_SxCR_DMEIE (1u << 1)
#define DMA_SxCR_DIR_0 (1u << 6)
#define DMA_SxCR_MINC (1u << 10)
#define DMA_SxCR_CHSEL_2 (1u << 27)
#define DMA_SxFCR_FEIE (1u << 7)
#define DMA_HISR_FEIF6 (1u << 16)
#define DMA_HISR_DMEIF6 (1u << 18)
#define DMA_HISR_TEIF6 (1u << 19)
#define DMA_HISR_HTIF6 (1u << 20)
#define DMA_HISR_TCIF6 (1u << 21)
#define __DMB() ((void)0)
void test_request_disable(void);
void test_clear_dma_flags(uint32_t flags);
#define RTOSTWIN_F401_DMA_REQUEST_DISABLE() test_request_disable()
#define RTOSTWIN_F401_DMA_CLEAR_FLAGS(flags) test_clear_dma_flags(flags)
#endif
