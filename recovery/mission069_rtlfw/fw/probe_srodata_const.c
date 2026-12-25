/* Mission074 positive: small constant explicitly in .srodata. */
#include <stdint.h>
__attribute__((used, section(".srodata.probe"))) const uint32_t probe_sconst = 0x5a5a5a5au;
