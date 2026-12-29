y=8.0
# RES strip bottom: divider R1(21u)/R2(20u) unit W1 L135.229 seg67.6145x2/unit,
# columns R1|R2 with dummy rows; attenuator + mega resistors ppolyf_u W1
# (350 ohm/sq from mission124 extraction: L122/W1=42.7k).
terms={}; yt_max=0
def res_col(x0,seq,W):
    global yt_max
    t_,yt,ends=resistor_array(x0,y,seq,W)
    for n,ts in t_.items(): terms.setdefault(n,[]).extend(ts)
    yt_max=max(yt_max,yt); return ends
def rseq(tag,nseg,seg,dum=True):
    s=[('dum',seg)] if dum else []
    return s+[(tag,seg)]*nseg+([('dum',seg)] if dum else [])
# divider: seg 67.6145, R1 42 segs, R2 40 segs
e=res_col(16.0,rseq('R1',42,67.6145),1.0)
terms.setdefault('out',[]).append(e['R1'][0]+('r',0,0))
terms.setdefault('fb',[]).append(e['R1'][1]+('r',0,0))
e=res_col(100.0,rseq('R2',40,67.6145),1.0)
terms.setdefault('fb',[]).append(e['R2'][0]+('r',0,0))
terms.setdefault('vss',[]).append(e['R2'][1]+('r',0,0))
# attenuators: RdivA1 700k L2000 seg62.5x32, A2 500k seg62.5x22.857->use seg55.556x25.714 no:
# exact L: 700k/350=2000=62.5*32; 500k L1428.571=59.524*24; 684k L1954.286=61.071*32; 516k L1474.286=61.429*24
for x0,tag,nseg,seg,n1,n2 in [
    (184.0,'RA1',32,62.5,'vpre','na'),(184.0,'RA2',24,59.5238,'na','vss')]:
    pass
# RA1/RA2 stacked in one column via two arrays would overlap y; use separate cols
e=res_col(184.0,rseq('RA1',32,62.5),1.0)
terms.setdefault('vpre',[]).append(e['RA1'][0]+('r',0,0)); terms.setdefault('na',[]).append(e['RA1'][1]+('r',0,0))
# second row of resistor columns handled in RES2 strip below MOS? keep one strip:
# place remaining resistors east cols (field widened)
e=res_col(262.0,rseq('RB1',32,61.0714),1.0)
terms.setdefault('vsw',[]).append(e['RB1'][0]+('r',0,0)); terms.setdefault('nb',[]).append(e['RB1'][1]+('r',0,0))
ch_y=yt_max+4.0; nt=14
pending.append(['RES',terms,ch_y,nt])
y=ch_y+nt*PITCH+2.9
info['bands']['RES']=dict(y=8.0,h_um=round(y-8.0,1),nets=nt)
# RES2: RA2/RB2/Rz/Rg/Rsense/Rgc + mega Rgpd/Rcpu (3.3M each L9428.6 seg58.929x160)
terms={}; yt_max=0; y0res2=y
def res_col2(x0,seq,W):
    global yt_max
    t_,yt,ends=resistor_array(x0,y0res2,seq,W)
    for n,ts in t_.items(): terms.setdefault(n,[]).extend(ts)
    yt_max=max(yt_max,yt); return ends
e=res_col2(16.0,rseq('RA2',24,59.5238),1.0)
terms.setdefault('na',[]).append(e['RA2'][0]+('r',0,0)); terms.setdefault('vss',[]).append(e['RA2'][1]+('r',0,0))
e=res_col2(92.0,rseq('RB2',24,61.4286),1.0)
terms.setdefault('nb',[]).append(e['RB2'][0]+('r',0,0)); terms.setdefault('vss',[]).append(e['RB2'][1]+('r',0,0))
# Rz100k L285.714 seg57.143x5; Rgc20k L57.143; Rsense4k W2 L22.857; Rg1k W2 L5.714
e=res_col2(168.0,rseq('Rz',5,57.1429),1.0)
terms.setdefault('gcm',[]).append(e['Rz'][0]+('r',0,0)); terms.setdefault('out',[]).append(e['Rz'][1]+('r',0,0))
e=res_col2(240.0,[('dum',57.1429),('Rgc',57.1429),('dum',57.1429)],1.0)
terms.setdefault('vpre',[]).append(e['Rgc'][0]+('r',0,0)); terms.setdefault('gc',[]).append(e['Rgc'][1]+('r',0,0))
ch_y=yt_max+4.0; nt=14
pending.append(['RES2',terms,ch_y,nt])
y=ch_y+nt*PITCH+2.9
info['bands']['RES2']=dict(y=round(y0res2,1),h_um=round(y-y0res2,1),nets=nt)
# RES3 mega resistors: two cols 160 segs seg58.929 pitch3.2 h~518 -> split 4 cols x80
terms={}; yt_max=0; y0res3=y
def res_col3(x0,seq,W):
    global yt_max
    t_,yt,ends=resistor_array(x0,y0res3,seq,W)
    for n,ts in t_.items(): terms.setdefault(n,[]).extend(ts)
    yt_max=max(yt_max,yt); return ends
# Rgpd gpre-vss: cols A/B series via rgpd_mid; Rcpu body-cout2 cols C/D
for x0,tag,n1,n2 in [(16.0,'RgpdA','gpre','rgpd_mid'),(92.0,'RgpdB','rgpd_mid','vss'),
                      (168.0,'RcpuA','body','rcpu_mid'),(244.0,'RcpuB','rcpu_mid','cout2')]:
    e=res_col3(x0,rseq(tag,80,58.9286),1.0)
    terms.setdefault(n1,[]).append(e[tag][0]+('r',0,0)); terms.setdefault(n2,[]).append(e[tag][1]+('r',0,0))
ch_y=yt_max+4.0; nt=12
pending.append(['RES3',terms,ch_y,nt])
y=ch_y+nt*PITCH+2.9
info['bands']['RES3']=dict(y=round(y0res3,1),h_um=round(y-y0res3,1),nets=nt)

# Error OTA ota_I: inp=fb inn=vref out=ga
y=place_strip('ERRIN',y,pair_rows('ERRIN',2.0,True,'mp1','mp2',8,10,
       {'mp1':('nt','nd1a','fb'),'mp2':('nt','nd2a','vref'),'_tap':'nt'},x0=40.0)
  +[(120.0,0,(1.0,True,[('DUMTAIL',10)]+rep('mtail',24,10)+[('DUMTAIL',10)],
     {'mtail':('vdd','nt','pb_tail'),'DUMTAIL':('vdd','vdd','vdd'),'_tap':'vdd'},None))])
y=place_strip('ERRFOLD',y,pair_rows('ERRFOLD',6.0,False,'mnf1','mnf2',8,10,
       {'mnf1':('nd1a','vss','pb_fold'),'mnf2':('nd2a','vss','pb_fold'),'_tap':'vss'},x0=40.0))
y=place_strip('ERRNC',y,unit_pair_rows('ERRNC',3.0,False,'mnc1','mnc2',6,10,
       {'mnc1':('nd1a','na','nb_cascn'),'mnc2':('nd2a','ga','nb_cascn'),'_tap':'vss'},x0=40.0))
pm_dev={'mpref':('vdd','nb2','nb2'),'mpout':('vdd','no','nb2'),
 'mpc1':('nb2','na','na'),'mpc2':('no','ga','na'),'_tap':'vdd'}
mir_row=[('DUMPMIR',10)]+[(d,10) for d in ['mpref' if a=='A' else 'mpout' for a in abba(12)]]+[('DUMPMIR',10)]
cas_row=[('DUMPMCAS',10)]+[(d,10) for d in ['mpc1' if a=='A' else 'mpc2' for a in abba(16)]]+[('DUMPMCAS',10)]
y=place_strip('ERRPM',y,[(60.0,0,(2.0,True,mir_row,dict(pm_dev,DUMPMIR=('vdd','vdd','vdd')),[(0,14,'vdd')])),
                        (40.0,1,(2.0,True,cas_row,dict(pm_dev,DUMPMCAS=('nb2','nb2','nb2')),[(0,18,'nb2')]))])
# Buffer + sense/clamp/inv: Xbuf m32 W10 L0.5 (vss ga gp gp), sense m2, clamp m8, inv m8 L2
buf_dev={'xbuf':('vss','gp','ga'),'DUMBUF':('gp','gp','gp'),'_tap':'gp'}
buf_row=[('DUMBUF',10)]+rep('xbuf',32,10)+[('DUMBUF',10)]
sc_dev={'xsense':('vpre','ns','gpass'),'xclamp':('vpre','gpass','gc'),'DUMSC':('vpre','vpre','vpre'),'_tap':'vpre'}
sc_row=[('DUMSC',10)]+rep('xsense',2,10)+rep('xclamp',8,10)+[('DUMSC',10)]
inv_dev={'xinv':('vss','gc','ns'),'DUMINV':('vss','vss','vss'),'_tap':'vss'}
inv_row=[('DUMINV',10)]+rep('xinv',8,10)+[('DUMINV',10)]
y=place_strip('BUF',y,[(8.0,0,(0.5,True,buf_row,buf_dev,None)),
                       (8.0,1,(0.5,True,sc_row,sc_dev,None)),
                       (80.0,1,(2.0,False,inv_row,inv_dev,None))])
# Pass m200: 4 rows x50 fingers W10 L0.5, bulk vpre
pass_dev={'xpass':('vpre','out','gpass'),'DUMPASS':('vpre','vpre','vpre'),'_tap':'vpre'}
pass_rows=[]
for lv in range(4):
    row=[('DUMPASS',10)]+rep('xpass',50,10)+[('DUMPASS',10)]
    pass_rows.append((8.0,lv,(0.5,True,row,pass_dev,None)))
y=place_strip('PASS',y,pass_rows)
# Precharge: XpreA/B m100 each 2 rows x50, body diodes m2, rev m8, pull m32
pre_dev={'xprea':('vsw','mid','gpre'),'xpreb':('vpre','mid','gpre'),
 'xba':('vsw','body','vpre'),'xbb':('vpre','body','vsw'),
 'xrev':('body','gpre','vsw'),'xpull':('body','gpre','gdrv'),
 'DUMPRE':('body','body','body'),'_tap':'body'}
pre_rows=[]
for lv,dev in enumerate(['xprea','xprea','xpreb','xpreb']):
    row=[('DUMPRE',10)]+rep(dev,50,10)+[('DUMPRE',10)]
    pre_rows.append((8.0,lv,(0.5,True,row,pre_dev,None)))
aux_row=[('DUMPRE',10)]+rep('xba',2,10)+rep('xbb',2,10)+rep('xrev',8,10)+rep('xpull',32,10)+[('DUMPRE',10)]
pre_rows.append((8.0,4,(0.5,True,aux_row,pre_dev,None)))
y=place_strip('PRE',y,pre_rows)
# Reverse comparator: XcA/XcB W2 L2 m1, loads W10 L2 m1, tail W10 L6 m2, inv W10 L2, Xpd W1 L5
cmpn_dev={'xca':('tail','cn1','na'),'xcb':('tail','cout2','nb'),
 'xtail':('vss','tail','pb_fold'),'xinv2':('vss','gdrv','cout2'),
 'xpd':('vss','gpre','vsw'),'DUMCMPN':('vss','vss','vss'),'_tap':'vss'}
cmpn_row=[('DUMCMPN',2),('xca',2),('xcb',2),('DUMCMPN',2)]
tail2_row=[('DUMCMPN',10)]+rep('xtail',2,10)+rep('xinv2',1,10)+[('DUMCMPN',10)]
pd_row=[('DUMCMPN',1),('xpd',1),('DUMCMPN',1)]
cmpp_dev={'xla':('body','cn1','cn1'),'xlb':('body','cout2','cn1'),
 'xpu2':('body','gdrv','cout2'),'DUMCMPP':('body','body','body'),'_tap':'body'}
cmpp_row=[('DUMCMPP',10),('xla',10),('xlb',10),('xpu2',10),('DUMCMPP',10)]
y=place_strip('COMP',y,[(40.0,0,(2.0,False,cmpn_row,cmpn_dev,None)),
                        (80.0,0,(2.0,True,cmpp_row,cmpp_dev,None)),
                        (40.0,1,(6.0,False,tail2_row,cmpn_dev,None)),
                        (120.0,1,(5.0,False,pd_row,cmpn_dev,None))])
TOPY=y
strip_y={n:info['bands'][n]['y'] for n,_,_,_ in pending}
print('strips',info['bands'],'TOPY',round(TOPY,1))
