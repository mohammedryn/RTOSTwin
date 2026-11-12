from pathlib import Path


def test_voltage_ready_wait_follows_pll_enable():
    root = Path(__file__).resolve().parents[2]
    board = (root / 'examples/stm32f401re/board.c').read_text(encoding='utf-8')
    enable = board.index('RCC->CR |= RCC_CR_PLLON;')
    ready = board.index('wait_bits(&PWR->CSR,PWR_CSR_VOSRDY,PWR_CSR_VOSRDY)')
    switch = board.index('RCC->CFGR = (RCC->CFGR & ~RCC_CFGR_SW) | RCC_CFGR_SW_PLL;')
    assert enable < ready < switch
