pga=18450*3; ldo=6043; bias=3987; tot=pga+ldo+bias
assert tot==65380, tot
dens=1.272/(2.274+tot/1e6)
print(f"bbox_save={tot} um2 density_if_usable={dens:.3f} frac_of_0p269={tot/269000:.1%}")
print("PROBE150 PASS")
