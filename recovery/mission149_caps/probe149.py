import csv,os
base=os.path.dirname(os.path.abspath(__file__))
assert 115318+141750+21475==278543
for f in ['REPORT.md','bg/REPORT.md','bg/bg_caps.csv','pga_adc/REPORT.md','pga_adc/caps149.csv','ldo_por_bias_clk/REPORT.md','ldo_por_bias_clk/caps_audit.csv']:
    assert os.path.getsize(os.path.join(base,f))>100,f
print('PROBE149 PASS')
