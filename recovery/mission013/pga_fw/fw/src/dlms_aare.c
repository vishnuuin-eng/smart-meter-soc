/* AARE construction (5aj), extracted from dlms_hdlc.c in 5bf:
 * it runs from the AARE overlay slot on target (association is
 * rare; the ~620 B funds DLMS block transfer in imem). Host
 * tests link this file directly and install it as aare_hook. */
#include "dlms_aare.h"

/* Build an AARE APDU into resp. diag is the ACSE
 * result-source-diagnostic (0 null, 1 no-reason, 2 context not
 * supported, 11 mechanism not recognised, 13 auth failure,
 * 14 auth required). InitiateResponse advertises conformance
 * GET + selective-access + multiple-references + ACTION and a
 * 176-byte max receive PDU (our frame size). Conformance bits:
 * block-transfer-with-get (10), multiple-references (13), get
 * (18), selective-access (20), action (22). */
uint16_t dlms_build_aare(dlms_hdlc_t *h, uint8_t *resp, int accepted,
                         uint8_t diag, uint8_t context_id,
                         int include_stoc)
{
    uint16_t n = 0;
    resp[n++] = 0x61u;
    resp[n++] = 0;                       /* length, patched below */
    resp[n++] = 0xA1u; resp[n++] = 0x09u;
    resp[n++] = 0x06u; resp[n++] = 0x07u;
    resp[n++] = 0x60u; resp[n++] = 0x85u; resp[n++] = 0x74u;
    resp[n++] = 0x05u; resp[n++] = 0x08u; resp[n++] = 0x01u;
    resp[n++] = context_id;
    resp[n++] = 0xA2u; resp[n++] = 0x03u;
    resp[n++] = 0x02u; resp[n++] = 0x01u;
    resp[n++] = accepted ? 0u : 1u;      /* 0 accepted, 1 rejected-perm */
    resp[n++] = 0xA3u; resp[n++] = 0x05u;
    resp[n++] = 0xA1u; resp[n++] = 0x03u;
    resp[n++] = 0x02u; resp[n++] = 0x01u; resp[n++] = diag;
    if (accepted && h->assoc && h->assoc->server_sys_title) {
        resp[n++] = 0xA7u; resp[n++] = 0x0Au;   /* responding-AP-title */
        resp[n++] = 0x80u; resp[n++] = 0x08u;
        for (int i = 0; i < 8; i++) resp[n++] = h->assoc->server_sys_title[i];
    }
    if (accepted && include_stoc) {
        resp[n++] = 0xACu;
        resp[n++] = (uint8_t)(2u + h->stoc_len);
        resp[n++] = 0x80u; resp[n++] = h->stoc_len;
        for (int i = 0; i < h->stoc_len; i++) resp[n++] = h->stoc[i];
    }
    if (accepted) {
        /* Byte-wise, no const table: ROM is not data-readable. */
        resp[n++] = 0xBEu; resp[n++] = 0x10u;
        resp[n++] = 0x04u; resp[n++] = 0x0Eu;
        resp[n++] = 0x08u; resp[n++] = 0x00u; resp[n++] = 0x06u;
        resp[n++] = 0x5Fu; resp[n++] = 0x1Fu; resp[n++] = 0x04u;
        resp[n++] = 0x00u; resp[n++] = 0x00u; resp[n++] = 0x24u;
        resp[n++] = 0x2Au; resp[n++] = 0x00u; resp[n++] = 0xB0u;
        resp[n++] = 0x00u; resp[n++] = 0x07u;
    }
    resp[1] = (uint8_t)(n - 2u);
    return n;
}

