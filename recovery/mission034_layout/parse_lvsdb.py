import klayout.db as db, sys
for fn in sys.argv[1:]:
    print('====', fn)
    lvs = db.LayoutVsSchematic(); lvs.read(fn); x = lvs.xref()
    for cp in x.each_circuit_pair():
        print('circuit', cp.first().name if cp.first() else None,
              cp.second().name if cp.second() else None, cp.status())
        for dp in x.each_device_pair(cp):
            def fmt(d):
                if not d: return None
                ps = [(p.name, d.parameter(p.name))
                      for p in d.device_class().parameter_definitions()]
                return f"{d.name} {d.device_class().name} {ps}"
            print(' dev', dp.status(), '|', fmt(dp.first()), '||', fmt(dp.second()))
        for np_ in x.each_net_pair(cp):
            if str(np_.status()) != 'Match':
                print(' net', np_.status(), np_.first().name if np_.first() else None,
                      np_.second().name if np_.second() else None)
        for pp in x.each_pin_pair(cp):
            if str(pp.status()) != 'Match':
                print(' pin', pp.status(), pp.first().name if pp.first() else None,
                      pp.second().name if pp.second() else None)
