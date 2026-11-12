#include "board.h"
#include "../receiver.h"
#include <ti/devices/msp/msp.h>
#include <ti/driverlib/dl_gpio.h>
#include <ti/driverlib/dl_spi.h>
#include <ti/driverlib/dl_uart_main.h>
#include <ti/driverlib/m0p/sysctl/dl_sysctl_mspm0g1x0x_g3x0x.h>

#define PEER_READY_PIN DL_GPIO_PIN_0
#define PEER_DONE_PIN DL_GPIO_PIN_1
#define PEER_ACCEPT_PIN DL_GPIO_PIN_4
#define PEER_CS_MONITOR_PIN DL_GPIO_PIN_5
#define PEER_OUTPUT_PINS (PEER_READY_PIN | PEER_DONE_PIN | PEER_ACCEPT_PIN)
#define PEER_SPI_INTERRUPTS (DL_SPI_INTERRUPT_RX | DL_SPI_INTERRUPT_RX_OVERFLOW | \
    DL_SPI_INTERRUPT_IDLE)
#define PEER_SPI_RX_QUOTA 4u
#define PEER_UART_TX_QUOTA 4u
#define PEER_UART_BAUD 460800u
#define PEER_SYSOSC_HZ 32000000u

static rtostwin_spi_receiver_t receiver;
static rtostwin_spi_span_t uart_span;
static volatile bool spi_selected;
static volatile bool spi_closing;
static volatile bool uart_export_active;
static volatile uint16_t uart_offset;
static volatile uint32_t spi_overruns;

static uint32_t critical_enter(void)
{
    const uint32_t primask = __get_PRIMASK();
    __disable_irq();
    return primask;
}

static void critical_exit(uint32_t primask)
{
    __set_PRIMASK(primask);
}

static void increment_saturated(volatile uint32_t *value)
{
    if (*value != UINT32_MAX) ++*value;
}

static bool receiver_ready_locked(void)
{
    return !spi_selected && !spi_closing && rtostwin_spi_receiver_ready(&receiver);
}

static void update_ready_locked(void)
{
    if (receiver_ready_locked()) DL_GPIO_setPins(GPIOB, PEER_READY_PIN);
    else DL_GPIO_clearPins(GPIOB, PEER_READY_PIN);
}

static void service_spi_fifo_locked(void)
{
    uint32_t quota = PEER_SPI_RX_QUOTA;
    const uint32_t status = DL_SPI_getEnabledInterruptStatus(SPI1, PEER_SPI_INTERRUPTS);

    if ((status & DL_SPI_INTERRUPT_IDLE) != 0u)
        DL_SPI_clearInterruptStatus(SPI1, DL_SPI_INTERRUPT_IDLE);
    if ((status & DL_SPI_INTERRUPT_RX_OVERFLOW) != 0u) {
        DL_SPI_clearInterruptStatus(SPI1, DL_SPI_INTERRUPT_RX_OVERFLOW);
        increment_saturated(&spi_overruns);
        rtostwin_spi_receiver_invalidate(&receiver);
    }

    while (quota != 0u && !DL_SPI_isRXFIFOEmpty(SPI1)) {
        const uint8_t byte = DL_SPI_receiveData8(SPI1);
        if (spi_selected) rtostwin_spi_receiver_byte(&receiver, byte);
        --quota;
    }
}

static void service_spi_close(void)
{
    uint32_t primask = critical_enter();
    rtostwin_status_t status;

    if (!spi_closing) {
        critical_exit(primask);
        return;
    }

    service_spi_fifo_locked();
    if (DL_SPI_isBusy(SPI1) || !DL_SPI_isRXFIFOEmpty(SPI1)) {
        critical_exit(primask);
        return;
    }

    status = rtostwin_spi_receiver_end(&receiver);
    spi_selected = false;
    spi_closing = false;
    if (status == RTOSTWIN_STATUS_OK) DL_GPIO_setPins(GPIOB, PEER_ACCEPT_PIN);
    else DL_GPIO_clearPins(GPIOB, PEER_ACCEPT_PIN);
    update_ready_locked();
    DL_GPIO_setPins(GPIOB, PEER_DONE_PIN);
    critical_exit(primask);
}

static void service_uart_start(void)
{
#if !defined(RTOSTWIN_MSPM0_PEER_TEST_PAUSE_EXPORT)
    uint32_t primask = critical_enter();

    if (!uart_export_active) {
        if (rtostwin_spi_receiver_peek(&receiver, &uart_span) == RTOSTWIN_STATUS_OK) {
            uart_offset = 0u;
            uart_export_active = true;
            DL_UART_Main_enableInterrupt(UART0, DL_UART_MAIN_INTERRUPT_TX);
        }
    }

    critical_exit(primask);
#endif
}

bool board_init(void)
{
    const DL_SPI_Config spi_config = {
        DL_SPI_MODE_PERIPHERAL,
        DL_SPI_FRAME_FORMAT_MOTO4_POL0_PHA0,
        DL_SPI_PARITY_NONE,
        DL_SPI_DATA_SIZE_8,
        DL_SPI_BIT_ORDER_MSB_FIRST,
        DL_SPI_CHIP_SELECT_0
    };
    const DL_SPI_ClockConfig spi_clock = {
        DL_SPI_CLOCK_BUSCLK,
        DL_SPI_CLOCK_DIVIDE_RATIO_1
    };
    const DL_UART_Main_Config uart_config = {
        DL_UART_MODE_NORMAL,
        DL_UART_DIRECTION_TX,
        DL_UART_FLOW_CONTROL_NONE,
        DL_UART_PARITY_NONE,
        DL_UART_WORD_LENGTH_8_BITS,
        DL_UART_STOP_BITS_ONE
    };
    const DL_UART_Main_ClockConfig uart_clock = {
        DL_UART_CLOCK_BUSCLK,
        DL_UART_CLOCK_DIVIDE_RATIO_1
    };

    DL_SYSCTL_setSYSOSCFreq(DL_SYSCTL_SYSOSC_FREQ_BASE);
    DL_GPIO_reset(GPIOA);
    DL_GPIO_enablePower(GPIOA);
    DL_GPIO_reset(GPIOB);
    DL_GPIO_enablePower(GPIOB);
    DL_SPI_reset(SPI1);
    DL_SPI_enablePower(SPI1);
    DL_UART_Main_reset(UART0);
    DL_UART_Main_enablePower(UART0);
    delay_cycles(16u);

    if (rtostwin_spi_receiver_init(&receiver) != RTOSTWIN_STATUS_OK) return false;

    /* PB6 is peripheral CS0; PB5 is a separate GPIO view of the same CS net. */
    DL_GPIO_initPeripheralInputFunction(IOMUX_PINCM23, IOMUX_PINCM23_PF_SPI1_CS0);
    DL_GPIO_initPeripheralInputFunction(IOMUX_PINCM25, IOMUX_PINCM25_PF_SPI1_PICO);
    DL_GPIO_initPeripheralInputFunction(IOMUX_PINCM26, IOMUX_PINCM26_PF_SPI1_SCLK);
    DL_GPIO_initDigitalInput(IOMUX_PINCM18);
    DL_GPIO_initDigitalOutput(IOMUX_PINCM12);
    DL_GPIO_initDigitalOutput(IOMUX_PINCM13);
    DL_GPIO_initDigitalOutput(IOMUX_PINCM17);
    DL_GPIO_setLowerPinsPolarity(GPIOB, DL_GPIO_PIN_5_EDGE_RISE_FALL);
    DL_GPIO_clearPins(GPIOB, PEER_OUTPUT_PINS);
    DL_GPIO_enableOutput(GPIOB, PEER_OUTPUT_PINS);
    DL_GPIO_clearInterruptStatus(GPIOB, PEER_CS_MONITOR_PIN);
    DL_GPIO_enableInterrupt(GPIOB, PEER_CS_MONITOR_PIN);

    DL_SPI_init(SPI1, &spi_config);
    DL_SPI_setClockConfig(SPI1, &spi_clock);
    DL_SPI_setFIFOThreshold(SPI1, DL_SPI_RX_FIFO_LEVEL_ONE_FRAME,
        DL_SPI_TX_FIFO_LEVEL_EMPTY);
    DL_SPI_disablePeripheralAlignDataOnChipSelect(SPI1);
    /* Keep the default bidirectional SPI datapath; POCI is not pin-muxed or wired. */
    DL_SPI_clearInterruptStatus(SPI1, PEER_SPI_INTERRUPTS);
    DL_SPI_enableInterrupt(SPI1, PEER_SPI_INTERRUPTS);
    DL_SPI_enable(SPI1);

    DL_GPIO_initPeripheralOutputFunction(IOMUX_PINCM21, IOMUX_PINCM21_PF_UART0_TX);
    DL_UART_Main_init(UART0, &uart_config);
    DL_UART_Main_setClockConfig(UART0, &uart_clock);
    DL_UART_Main_configBaudRate(UART0, PEER_SYSOSC_HZ, PEER_UART_BAUD);
    DL_UART_Main_enableFIFOs(UART0);
    DL_UART_Main_setTXFIFOThreshold(UART0, DL_UART_TX_FIFO_LEVEL_EMPTY);
    DL_UART_Main_enable(UART0);

    NVIC_SetPriority(GPIOB_INT_IRQn, 1u);
    NVIC_SetPriority(SPI1_INT_IRQn, 1u);
    NVIC_SetPriority(UART0_INT_IRQn, 2u);
    NVIC_ClearPendingIRQ(GPIOB_INT_IRQn);
    NVIC_ClearPendingIRQ(SPI1_INT_IRQn);
    NVIC_ClearPendingIRQ(UART0_INT_IRQn);
    NVIC_EnableIRQ(GPIOB_INT_IRQn);
    NVIC_EnableIRQ(SPI1_INT_IRQn);
    NVIC_EnableIRQ(UART0_INT_IRQn);

    {
        const uint32_t primask = critical_enter();
        update_ready_locked();
        critical_exit(primask);
    }
    return true;
}

void board_service(void)
{
    service_spi_close();
    service_uart_start();
}

bool board_work_pending(void)
{
    return spi_closing && !DL_SPI_isBusy(SPI1) && DL_SPI_isRXFIFOEmpty(SPI1);
}

void GROUP1_IRQHandler(void)
{
    const uint32_t status = DL_GPIO_getEnabledInterruptStatus(GPIOB, PEER_CS_MONITOR_PIN);
    uint32_t primask;

    if ((status & PEER_CS_MONITOR_PIN) == 0u) return;
    DL_GPIO_clearInterruptStatus(GPIOB, PEER_CS_MONITOR_PIN);
    primask = critical_enter();
    if ((DL_GPIO_readPins(GPIOB, PEER_CS_MONITOR_PIN) & PEER_CS_MONITOR_PIN) == 0u) {
        if (spi_selected || spi_closing) {
            rtostwin_spi_receiver_invalidate(&receiver);
        } else {
            (void)rtostwin_spi_receiver_begin(&receiver);
            spi_selected = true;
            spi_closing = false;
        }
        DL_GPIO_clearPins(GPIOB, PEER_OUTPUT_PINS);
    } else {
        DL_GPIO_clearPins(GPIOB, PEER_READY_PIN);
        if (spi_selected) spi_closing = true;
        else {
            DL_GPIO_clearPins(GPIOB, PEER_ACCEPT_PIN);
            update_ready_locked();
            DL_GPIO_setPins(GPIOB, PEER_DONE_PIN);
        }
    }
    critical_exit(primask);
}

void SPI1_IRQHandler(void)
{
    const uint32_t primask = critical_enter();
    service_spi_fifo_locked();
    critical_exit(primask);
    service_spi_close();
}

void UART0_IRQHandler(void)
{
    uint32_t quota = PEER_UART_TX_QUOTA;
    uint32_t primask = critical_enter();
    const uint32_t status = DL_UART_Main_getEnabledInterruptStatus(
        UART0, DL_UART_MAIN_INTERRUPT_TX);

    if ((status & DL_UART_MAIN_INTERRUPT_TX) == 0u) {
        critical_exit(primask);
        return;
    }

    while (uart_export_active && quota != 0u &&
           uart_offset < uart_span.length && !DL_UART_Main_isTXFIFOFull(UART0)) {
        DL_UART_Main_transmitData(UART0, uart_span.data[uart_offset]);
        ++uart_offset;
        --quota;
    }

    if (uart_export_active && uart_offset == uart_span.length) {
        (void)rtostwin_spi_receiver_complete(&receiver, uart_span.token, true);
        uart_export_active = false;
        update_ready_locked();
    } else if (!uart_export_active) {
        DL_UART_Main_disableInterrupt(UART0, DL_UART_MAIN_INTERRUPT_TX);
    }

    critical_exit(primask);
}
