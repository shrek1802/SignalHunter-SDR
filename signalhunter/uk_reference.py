"""Selected public UK allocation references, checked 2026-12-07.
Not a complete allocation table, licence database, or proof of station identity.
"""
FAT='https://www.ofcom.org.uk/spectrum/frequencies/uk-fat'
MOBILE='https://www.ofcom.org.uk/spectrum/frequencies/technical-information'
RSGB='https://rsgb.org/main/operating/band-plans/'
BROADCAST='https://www.ofcom.org.uk/tv-radio-and-on-demand/coverage-and-transmitters/radio-tech-parameters'
# Broad service context, not private operator/channel listings.
RANGES=[
 (137,138,'Satellite / space services (shared)','Satellite & space',FAT),
 (138,144,'Land mobile / shared services','Shared radio services',FAT),
 (146,174,'Fixed / mobile / satellite services (shared)','Shared radio services',FAT),
 (230,328.6,'Fixed / mobile and shared spectrum','Shared radio services',FAT),
 (328.6,335.4,'Aeronautical navigation','Aviation & navigation',FAT),
 (335.4,399.9,'Fixed / mobile and shared spectrum','Shared radio services',FAT),
 (399.9,401,'Satellite / space services (shared)','Satellite & space',FAT),
 (401,406,'Meteorology / fixed / mobile (shared)','Weather & science',FAT),
 (406.1,430,'Fixed / mobile / shared services','Shared radio services',FAT),
 (440,470,'Fixed / mobile / shared services','Shared radio services',FAT),
 (694,790,'Broadcast / mobile shared allocation','Shared radio services',FAT),
 (790,862,'Broadcast / fixed / mobile allocation','Shared radio services',FAT),
 (703,733,'700 MHz mobile broadband','Mobile broadband',MOBILE),
 (738,788,'700 MHz mobile broadband','Mobile broadband',MOBILE),
 (791,821,'800 MHz mobile broadband','Mobile broadband',MOBILE),
 (832,862,'800 MHz mobile broadband','Mobile broadband',MOBILE),
 (862,870,'Mobile / short-range shared spectrum','Wireless / IoT shared',FAT),
 (870,880,'Mobile shared spectrum','Shared radio services',FAT),
 (880,915,'900 MHz mobile broadband','Mobile broadband',MOBILE),
 (915,925,'Mobile shared spectrum','Shared radio services',FAT),
 (925,960,'900 MHz mobile broadband','Mobile broadband',MOBILE),
 (960,1164,'Aeronautical mobile / navigation','Aviation & navigation',FAT),
 (1164,1215,'Satellite / aeronautical navigation','Satellite & space',FAT),
 (1215,1240,'Satellite navigation / Earth observation (shared)','Satellite & space',FAT),
 (1240,1325,'Amateur / navigation / shared spectrum','Amateur radio',RSGB),
 (1325,1350,'Navigation / shared spectrum','Aviation & navigation',FAT),
 (1350,1400,'Fixed / mobile shared spectrum','Shared radio services',FAT),
 (1400,1427,'Passive Earth observation / radio astronomy','Weather & science',FAT),
 (1427,1452,'Fixed / mobile shared spectrum','Shared radio services',FAT),
 (1452,1492,'1400 MHz mobile broadband','Mobile broadband',MOBILE),
 (1492,1525,'Fixed / mobile / satellite shared spectrum','Shared radio services',FAT),
 (1525,1559,'Mobile satellite / space shared spectrum','Satellite & space',FAT),
 (1559,1610,'Satellite / aeronautical navigation','Satellite & space',FAT),
 (1710,1750,'1800 MHz mobile broadband (receiver portion)','Mobile broadband',MOBILE),
]
CALLING=[
 (51.510,'Amateur 6 m FM calling frequency',RSGB+'vhf-uhf/50mhz-band/'),
 (70.260,'Amateur 4 m AM calling frequency',RSGB+'vhf-uhf/70mhz-band/'),
 (145.500,'Amateur 2 m FM calling frequency',RSGB+'vhf-uhf/144mhz-band/'),
 (433.500,'Amateur 70 cm FM calling frequency (shared band)',RSGB+'vhf-uhf/432mhz-band/'),
]
def reference_matches(hz):
    return [{'start_mhz':a,'end_mhz':b,'service':s,'group':g,'source':u} for a,b,s,g,u in sorted(RANGES,key=lambda x:x[1]-x[0]) if a*1e6<=hz<b*1e6]
def calling_matches(hz):
    return [{'mhz':f,'service':s,'source':u} for f,s,u in CALLING if abs(hz-f*1e6)<=2500]
def library():
    return {'checked':'2026-12-07','ranges':[{'start_mhz':a,'end_mhz':b,'service':s,'group':g,'source':u} for a,b,s,g,u in RANGES],'calling':[{'mhz':f,'service':s,'source':u} for f,s,u in CALLING],'sources':[FAT,MOBILE,RSGB,BROADCAST]}
