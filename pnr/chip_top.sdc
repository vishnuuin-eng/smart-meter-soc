# chip_top timing constraints (milestone 5z, local PnR)
# clk 10 MHz system, mclk 13.1072 MHz ADC master, rtc_clk 32.768 kHz.
# Clock plan rationale: rtl/chip_top.v header.
create_clock -name clk  -period 100.00 [get_ports clk]
create_clock -name mclk -period 76.29  [get_ports mclk]
create_clock -name rtc_clk -period 30517.58 [get_ports rtc_clk]

# Asynchronous domains: clk <-> mclk sample transfer is a toggle
# synchroniser with multi-cycle data hold (156 us); rtc_clk is
# synchronised inside the RTC peripheral. No timed paths between
# the three domains.
set_clock_groups -asynchronous -group {clk} -group {mclk} -group {rtc_clk}

# I/O delays: slow board-level interfaces (UART/SPI/LCD/relay/ADC
# timing); 20% of the system period is a placeholder until the pad
# ring / board timing is defined.
set_input_delay  20.0 -clock clk [all_inputs]
set_output_delay 20.0 -clock clk [all_outputs]
# clocks themselves and the ADC-domain pins are not clk-timed
set_input_delay  0.0 -clock clk [get_ports {clk mclk rtc_clk v_bit i_bit in_bit}]
set_output_delay 15.0 -clock mclk [get_ports {adc_phi1 adc_phi2 adc_comp_clk1n adc_comp_clk2 adc_latch_en}]

set_max_transition 1.5 [current_design]
set_max_fanout 9 [current_design]
# Async input pins feed synchronisers / mclk-domain CICs: no clk-domain
# timing (zero input delay above created a false -1.84 ns hold path
# rtc_clk -> clk flop in mid-PnR STA, 2026-12-18).
set_false_path -from [get_ports {rtc_clk v_bit i_bit in_bit}]
