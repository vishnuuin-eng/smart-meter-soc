dup=97778+53838+74583+32525
total=2*dup+114676+81638
assert dup==258724 or abs(dup-258723)<=2, dup
assert abs(total-713763)<=5, total
assert abs(62.68/88.64-0.707)<0.002
print(f"PROBE148 PASS dup={dup} total={total} x1_blocks={dup+114676}")
