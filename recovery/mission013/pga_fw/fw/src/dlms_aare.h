/* Build an AARE APDU into resp (see dlms_aare.c). diag is the
 * ACSE result-source-diagnostic. Returns APDU length. */
#ifndef DLMS_AARE_H
#define DLMS_AARE_H
#include "dlms_hdlc.h"
uint16_t dlms_build_aare(dlms_hdlc_t *h, uint8_t *resp, int accepted,
                         uint8_t diag, uint8_t context_id,
                         int include_stoc);
#endif
