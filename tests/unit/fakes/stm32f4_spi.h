#ifndef RTOSTWIN_TEST_STM32F4_SPI_H
#define RTOSTWIN_TEST_STM32F4_SPI_H
#include <stdint.h>

typedef struct { volatile uint32_t MODER, OTYPER, OSPEEDR, PUPDR, IDR, ODR, BSRR, LCKR, AFR[2]; } GPIO_TypeDef;
typedef struct { volatile uint32_t CR1, CR2, SR, DR; } SPI_TypeDef;
typedef struct { volatile uint32_t AHB1ENR, APB1ENR; } RCC_TypeDef;

extern GPIO_TypeDef test_gpio_b, test_gpio_c;
extern SPI_TypeDef test_spi2;
extern RCC_TypeDef test_rcc;
#define GPIOB (&test_gpio_b)
#define GPIOC (&test_gpio_c)
#define SPI2 (&test_spi2)
#define RCC (&test_rcc)

#define RCC_AHB1ENR_GPIOBEN (1u << 1)
#define RCC_AHB1ENR_GPIOCEN (1u << 2)
#define RCC_APB1ENR_SPI2EN (1u << 14)
#define SPI2_IRQn 36u
#define NVIC_SetPriority(irq, priority) ((void)(irq), (void)(priority))
#define NVIC_EnableIRQ(irq) ((void)(irq))

#define SPI_CR1_CPHA (1u << 0)
#define SPI_CR1_CPOL (1u << 1)
#define SPI_CR1_MSTR (1u << 2)
#define SPI_CR1_BR (7u << 3)
#define SPI_CR1_BR_0 (1u << 3)
#define SPI_CR1_BR_1 (1u << 4)
#define SPI_CR1_BR_2 (1u << 5)
#define SPI_CR1_SPE (1u << 6)
#define SPI_CR1_SSI (1u << 8)
#define SPI_CR1_SSM (1u << 9)
#define SPI_CR1_DFF (1u << 11)
#define SPI_CR2_ERRIE (1u << 5)
#define SPI_CR2_RXNEIE (1u << 6)
#define SPI_CR2_TXEIE (1u << 7)
#define SPI_SR_RXNE (1u << 0)
#define SPI_SR_TXE (1u << 1)
#define SPI_SR_CRCERR (1u << 4)
#define SPI_SR_MODF (1u << 5)
#define SPI_SR_OVR (1u << 6)
#define SPI_SR_BSY (1u << 7)

void test_gpio_reset(void);
void test_spi_reset(void);

#endif
