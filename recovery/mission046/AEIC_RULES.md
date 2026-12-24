# AEIC rules Mission046 Task A
R46-1 Fixed-fc RC LPF: gain/ripple R-invariant; trade is R-noise vs cap area vs ADC drive. R400k/C7.95p fc50k optimal here.
R46-2 LPF node cannot drive SC ADC sampling cap (even 0.25pF: +13mV shift). Architecture pick gated on ADC input type freeze.
R46-3 Input gm up => trim LSB down (85->51uV): recheck trim range/LSB after every core resize; restore via trim unit current.
R46-4 Hot-cal target -span/2 fails screen when span>~700uV; balance screens or periodic SAR re-cal.
R46-5 Sign-only SAR centres at target-LSB/2; <=6 decisions, meas-noise tolerant to ~25uV.
