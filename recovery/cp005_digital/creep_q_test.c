/* CP005 D-28 creep-Q evidence. Build twice:
 *  current: gcc -I fw recovery/cp005_digital/creep_q_test.c fw/dlms_model.c
 *  patched: gcc -DCREEP_Q_GATED_EXPECTED -I fw \
 *             recovery/cp005_digital/creep_q_test.c \
 *             recovery/cp005_digital/dlms_model_creepq_patched.c
 * Window = 2 s. SUM scale: cp004_metrology_test SUM_2300W for
 * 2300 W; here P=Q=2.3 W-equivalent per window (below any plausible
 * creep threshold is NOT asserted -- threshold unconfirmed, D-14;
 * creep flag is forced true to isolate semantics). */
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include "dlms_model.h"

#define SUM_2300W 23044598892254LL
static double ckwh(int64_t whole, int64_t acc)
{ return (double)whole + (double)acc / 18446744073709551616.0 * 0; }

int main(void)
{
    dlms_objects_t o; int fails = 0;
    /* 100 creep windows, P=Q=2.3 W/var equiv, phase cal 0 */
    dlms_init(&o); dlms_set_phase_cal(&o, 0);
    for (int k = 0; k < 100; k++)
        dlms_on_window(&o, SUM_2300W/1000, SUM_2300W/1000, 12800,
                       0, 0, 128, true, false);
    printf("creep x100: active_import=%lld p_acc=%lld "
           "reactive_import=%lld q_acc_imp=%lld\n",
           (long long)o.active_import, (long long)o.p_acc_imp,
           (long long)o.reactive_import, (long long)o.q_acc_imp);
    if (o.active_import != 0 || o.p_acc_imp != 0) { printf("FAIL P not suppressed\n"); fails++; }
    else printf("ok: creep suppresses active energy\n");
#ifdef CREEP_Q_GATED_EXPECTED
    if (o.reactive_import == 0 && o.q_acc_imp == 0)
        printf("ok: PATCHED creep also suppresses reactive energy\n");
    else { printf("FAIL patched Q still accumulates\n"); fails++; }
#else
    if (o.reactive_import > 0 || o.q_acc_imp > 0)
        printf("ok: CURRENT reactive energy accumulates under creep (D-28 reproduced)\n");
    else { printf("FAIL D-28 not reproduced\n"); fails++; }
#endif
    /* Non-creep control: Q must still accumulate when flag clear */
    dlms_init(&o); dlms_set_phase_cal(&o, 0);
    for (int k = 0; k < 100; k++)
        dlms_on_window(&o, SUM_2300W/1000, SUM_2300W/1000, 12800,
                       0, 0, 128, false, false);
    if ((o.reactive_import > 0 || o.q_acc_imp > 0) &&
        (o.active_import > 0 || o.p_acc_imp > 0))
        printf("ok: non-creep P and Q both accumulate (control)\n");
    else { printf("FAIL control\n"); fails++; }
    (void)ckwh;
    printf(fails ? "CREEP_Q TEST FAIL\n" : "CREEP_Q TEST PASS\n");
    return fails != 0;
}
