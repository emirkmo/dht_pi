#include <assert.h>
#include "Raspberry_Pi_2/pi_2_mmio.h"

static uint32_t registers[14];
volatile uint32_t *pi_2_mmio_gpio = registers;

int main(void) {
    const int pins[] = {0, 12, 31};
    const uint32_t masks[] = {UINT32_C(1), UINT32_C(0x1000), UINT32_C(0x80000000)};

    for (unsigned i = 0; i < sizeof(pins) / sizeof(pins[0]); i++) {
        registers[7] = UINT32_MAX;
        pi_2_mmio_set_high(pins[i]);
        assert(registers[7] == masks[i]);

        registers[10] = UINT32_MAX;
        pi_2_mmio_set_low(pins[i]);
        assert(registers[10] == masks[i]);

        registers[13] = UINT32_MAX;
        assert(pi_2_mmio_input(pins[i]) == masks[i]);
        registers[13] = UINT32_MAX ^ masks[i];
        assert(pi_2_mmio_input(pins[i]) == 0);
    }
    return 0;
}
