let radarMap=null,radarTiles=null,radarMarker=null,radarLayers=new Map(),radarTracks=new Map(),radarSelected=null,radarData=null,radarBusy=false,radarLocationLoaded=false,postcodeBusy=false,radarLocKey='',radarResizeObserver=null;
const position=a=>Number.isFinite(a.lat)&&Number.isFinite(a.lon);
const altitudeColor=a=>Number.isFinite(a.alt_baro)?a.alt_baro<10000?'#60a5fa':a.alt_baro<30000?'#2dd4bf':'#fbbf24':'#a3a3a3';
const value=(v,s='')=>v===null||v===undefined||v===''?'—':String(v)+s;
let mapTileTimer=null;
function mapStatus(message,error=false){text('map-info',message);$('map-info').classList.toggle('map-error',error);$('map-diagnostics').hidden=!error}
function updateMapTestLink(){if(!radarMap)return;const z=radarMap.getZoom(),p=radarMap.project(radarMap.getCenter(),z).divideBy(256).floor();$('map-test-tile').href=`https://tile.openstreetmap.org/${z}/${p.x}/${p.y}.png`}
// Keep one tile layer for the lifetime of this map. Do not call layer.off():
// Leaflet registers its own remove listener to detach map events.
function loadMapTiles(reload=false){if(!radarMap)return;if(!$('radar-tiles').checked){clearTimeout(mapTileTimer);if(radarTiles&&radarMap.hasLayer(radarTiles))radarMap.removeLayer(radarTiles);mapStatus('Online map disabled; receiver and aircraft markers remain visible.');return}
 if(!radarTiles){const layer=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,opacity:1,keepBuffer:2,updateWhenIdle:true,pane:'tilePane',attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'});radarTiles=layer;let loaded=0,failed=0;function report(){if(!radarMap.hasLayer(layer))return;const visible=$('aircraft-map').querySelectorAll('.leaflet-tile-loaded');if(loaded||(!failed&&visible.length))mapStatus(`Map tiles loaded${failed?' · some tiles failed':''}. Aircraft data is local.`);else{updateMapTestLink();mapStatus('Map tiles did not load. Use Reload map or open a tile directly to check the map connection.',true)}}layer.on('loading',()=>{loaded=failed=0;clearTimeout(mapTileTimer);mapStatus('Loading map tiles…');mapTileTimer=setTimeout(report,12000)});layer.on('tileload',()=>{loaded++;if(radarMap.hasLayer(layer))mapStatus('Map tiles loaded. Aircraft data is local.')});layer.on('tileerror',()=>{failed++});layer.on('load',()=>{clearTimeout(mapTileTimer);report()});}
 if(!radarMap.hasLayer(radarTiles)){mapStatus('Loading map tiles…');radarTiles.addTo(radarMap)}else if(reload){mapStatus('Reloading map tiles…');radarTiles.redraw()}updateMapTestLink();}
function centreRadar(loc,zoom=7){if(!radarMap)return;radarMap.invalidateSize({pan:false,animate:false});radarMap.setView(loc?[loc.lat,loc.lon]:[53,-1.5],zoom,{animate:false});loadMapTiles();}
function openRadar(){if(!radarMap&&typeof L!=='undefined'){radarMap=L.map('aircraft-map',{preferCanvas:false,zoomAnimation:false,fadeAnimation:false,markerZoomAnimation:false}).setView([53,-1.5],7,{animate:false});radarMap.on('moveend',updateMapTestLink);loadMapTiles()}else if(!radarMap){mapStatus('Map library unavailable; aircraft table still works.')}if(radarMap){if(!radarResizeObserver&&typeof ResizeObserver!=='undefined'){radarResizeObserver=new ResizeObserver(()=>{if(current==='radar')radarMap.invalidateSize({pan:false,animate:false})});radarResizeObserver.observe($('aircraft-map'))}requestAnimationFrame(()=>{if(current==='radar')radarMap.invalidateSize({pan:false,animate:false})})}loadRadar();loadRadarHistory();loadRadarDaily()}
function aircraftIcon(a){const heading=Number.isFinite(a.track)?a.track:0;return L.divIcon({className:'aircraft-icon'+(radarSelected===a.hex?' selected':''),html:`<svg width="30" height="30" viewBox="0 0 30 30"><g transform="rotate(${heading} 15 15)"><path d="M15 2c2 0 2 2 2 4v6l11 7v3l-11-4v6l4 3v2l-6-2-6 2v-2l4-3v-6L2 22v-3l11-7V6c0-2 0-4 2-4z" fill="${altitudeColor(a)}" stroke="#14212d" stroke-width="1.4"/></g></svg>`,iconSize:[30,30],iconAnchor:[15,15]})}
function updateRadarMap(d){if(!radarMap||current!=='radar')return;renderDistanceRings(d.location);const loc=d.location,key=loc?`${loc.lat},${loc.lon}`:'';if(key!==radarLocKey||(!radarMarker&&loc)){if(radarMarker)radarMarker.remove();radarMarker=null;if(loc){radarMarker=L.marker([loc.lat,loc.lon],{icon:L.divIcon({className:'receiver-map-marker',iconSize:[14,14],iconAnchor:[7,7]}),interactive:true}).addTo(radarMap).bindTooltip('Your receiver');centreRadar(loc,7)}else centreRadar(null,7);radarLocKey=key}if(!radarTiles&&$('radar-tiles').checked)loadMapTiles();const active=new Set();for(const a of d.aircraft){if(!position(a))continue;active.add(a.hex);let m=radarLayers.get(a.hex);if(!m){m=L.marker([a.lat,a.lon],{icon:aircraftIcon(a)}).addTo(radarMap);m.on('click',()=>selectAircraft(a.hex));radarLayers.set(a.hex,m)}else m.setLatLng([a.lat,a.lon]).setIcon(aircraftIcon(a));const label=document.createElement('span');label.textContent=a.flight||a.hex;if(m.getTooltip())m.setTooltipContent(label);else m.bindTooltip(label,{direction:'top',className:'aircraft-tooltip'});let line=radarTracks.get(a.hex);const pts=(a.trail||[]).map(p=>[p[0],p[1]]);if(!line){line=L.polyline(pts,{color:altitudeColor(a),weight:2,opacity:.75}).addTo(radarMap);radarTracks.set(a.hex,line)}else line.setLatLngs(pts).setStyle({color:altitudeColor(a),weight:radarSelected===a.hex?4:1,opacity:radarSelected===a.hex?.95:.25})}if(radarSelected&&active.has(radarSelected)){const chosen=radarTracks.get(radarSelected);chosen?.setStyle({color:'#35d6b2',weight:4,opacity:.95});chosen?.bringToFront();}for(const [k,m] of radarLayers)if(!active.has(k)){m.remove();radarLayers.delete(k);radarTracks.get(k)?.remove();radarTracks.delete(k)}}
function selectAircraft(hex){radarSelected=hex;renderRadar();const a=radarData?.aircraft.find(x=>x.hex===hex);if(a&&position(a)&&radarMap)radarMap.panTo([a.lat,a.lon])}
function renderRadar(){const d=radarData;if(!d)return;const list=$('radar-rows');list.replaceChildren();const term=$('radar-search').value.toLowerCase();for(const a of d.aircraft){if(!`${a.flight} ${a.hex}`.toLowerCase().includes(term))continue;const tr=list.insertRow();tr.dataset.aircraft=a.hex;tr.classList.toggle('active',a.hex===radarSelected);cell(tr,a.flight||'—');cell(tr,a.hex.toUpperCase());cell(tr,value(a.alt_baro,typeof a.alt_baro==='number'?' ft':''));cell(tr,value(a.gs,' kt'));cell(tr,value(a.track,'°'));cell(tr,value(a.distance,' mi'));cell(tr,value(a.seen,' s'));cell(tr,position(a)?'Available':'—');tr.onclick=()=>selectAircraft(a.hex)}if(!list.rows.length)empty(list,8,d.running?'Waiting for aircraft matching the filter…':'Start aircraft radar to receive signals.');renderFlightDetail(d);updateRadarMap(d)}
async function loadRadar(){if(current!=='radar'||radarBusy)return;radarBusy=true;try{const d=await api('radar');radarData=d;const s=await api('status');text('radar-count',d.aircraft.length);text('radar-positions',d.aircraft.filter(position).length);text('radar-rate',d.rate);text('radar-range',d.range==null?'—':d.range+' mi');text('radar-unique',d.unique+' this session');renderReception(d);text('radar-state',d.running?'RADAR':s.mode.toUpperCase());text('radar-message',d.running?s.message:!d.available?'Decoder not installed':d.error||'Ready to receive');$('radar-start').disabled=s.mode!=='idle'||!d.available;$('radar-stop').disabled=!d.running;$('radar-gain').disabled=d.running;for(const id of ['radar-lat','radar-lon','radar-clear','radar-postcode'])$(id).disabled=d.running;$('radar-postcode-save').disabled=d.running||postcodeBusy;text('radar-location-status',d.running?'Stop radar to change receiver location.':d.location?'Saved location: '+(d.location.postcode||`${d.location.lat.toFixed(4)}, ${d.location.lon.toFixed(4)}`):'No receiver location saved.');if(!radarLocationLoaded){$('radar-postcode').value=d.location?.postcode??'';$('radar-lat').value=d.location?.lat??'';$('radar-lon').value=d.location?.lon??'';radarLocationLoaded=true}renderRadar()}catch(e){text('radar-message',e.message)}finally{radarBusy=false}}
let historyBusy=false;async function loadRadarHistory(){if(historyBusy)return;historyBusy=true;try{const records=await api('radar/history');text('history-saved-count',records.length+(records.length===500?'+':'')+' saved');const t=$('radar-history');t.replaceChildren();for(const a of records){const r=t.insertRow();cell(r,a.flight||'—');cell(r,a.hex.toUpperCase());cell(r,date(a.first_seen));cell(r,date(a.last_seen));cell(r,value(a.distance,' mi'));r.style.cursor='pointer';r.onclick=()=>loadSavedTrail(a.hex)}if(!t.rows.length)empty(t,5,'No locally decoded aircraft saved yet.')}catch(e){text('history-saved-count','History unavailable');notice(e.message,true)}finally{historyBusy=false}}
$('radar-start').onclick=async()=>{try{await api('radar/start',{gain:$('radar-gain').value});await loadRadar();notice('Aircraft radar started. You can close the browser.')}catch(e){notice(e.message,true)}};$('radar-stop').onclick=async()=>{try{await api('radar/stop',{});await loadRadar();await loadRadarHistory()}catch(e){notice(e.message,true)}};$('radar-center').onclick=()=>centreRadar(radarData?.location,7);$('radar-reload-map').onclick=()=>{if(radarMap){radarMap.invalidateSize({pan:false,animate:false});loadMapTiles(true)}};$('radar-fit').onclick=()=>{if(!radarMap)return;const pts=(radarData?.aircraft||[]).filter(position).map(a=>[a.lat,a.lon]);const l=radarData?.location;if(l)pts.push([l.lat,l.lon]);if(pts.length)radarMap.fitBounds(pts,{padding:[30,30],maxZoom:10})};$('radar-tiles').onchange=()=>loadMapTiles();$('radar-location').onsubmit=async e=>{e.preventDefault();try{await api('radar/location',{lat:$('radar-lat').value,lon:$('radar-lon').value});radarLocationLoaded=false;radarLocKey='';await loadRadar();notice('Receiver location saved.')}catch(e){notice(e.message,true)}};$('radar-clear').onclick=async()=>{try{await api('radar/location',{lat:null,lon:null});radarLocationLoaded=false;await loadRadar()}catch(e){notice(e.message,true)}};$('radar-search').oninput=renderRadar;$('radar-history-refresh').onclick=loadRadarHistory;setInterval(loadRadar,2000);

$('radar-postcode-form').onsubmit=async e=>{e.preventDefault();if(postcodeBusy)return;postcodeBusy=true;$('radar-postcode-save').disabled=true;$('radar-postcode-save').textContent='Finding location…';try{const r=await api('radar/postcode',{postcode:$('radar-postcode').value});const loc=r.location;radarLocationLoaded=false;radarLocKey='';if(radarData){radarData.location=loc;updateRadarMap(radarData)}await loadRadar();notice('Receiver location saved: '+loc.postcode)}catch(e){notice(e.message,true)}finally{postcodeBusy=false;$('radar-postcode-save').disabled=!!radarData?.running;$('radar-postcode-save').textContent='Find & save location'}};

function renderReception(d){
 const r=d.reception||{},running=d.running,finite=Number.isFinite;
 const fmt=(x,u='')=>finite(x)?x.toLocaleString(undefined,{maximumFractionDigits:1})+u:'—';
 const db=x=>fmt(x,' dBFS');
 const meter=$('rf-meter'),has=running&&finite(d.live_rssi);
 meter.hidden=!has;meter.value=has?Math.max(-60,Math.min(0,d.live_rssi)):-60;
 text('rf-rssi',has?db(d.live_rssi):'—');
 text('rf-meter-note',has?'Strongest aircraft heard in the last 5 seconds.':'No recent decoded aircraft signal.');
 text('rf-signal',db(r.signal)+' / '+db(r.peak));
 text('rf-window',r.window||'Recent decoder interval');
 text('rf-noise',db(r.noise));text('rf-gain','Gain: '+fmt(r.gain,' dB'));
 text('rf-pulses',fmt(r.preambles)+' / '+fmt(r.accepted));
 text('rf-total','Total valid: '+fmt(r.accepted_total));
 const count=finite(r.samples)?r.samples:r.blocks,unit=finite(r.samples)?' samples':' blocks';
 text('rf-input',finite(count)?fmt(count)+unit:'—');
 const drops=finite(r.dropped_samples)?r.dropped_samples:r.dropped_blocks;
 text('rf-dropped','Dropped: '+fmt(drops)+(finite(r.lost_samples)?' · lost: '+fmt(r.lost_samples):''));
 text('rf-strong',fmt(r.strong_percent,'%'));
 text('rf-overload',finite(r.strong_percent)&&r.strong_percent>5?'Many strong messages: try lower gain. Not proof of clipping.':'Above −3 dBFS, not ADC clipping');
 let status='RADAR OFF',hint='Start radar to see actual receiver measurements.';
 if(running){
  if(d.error||r.bad_tuner){status='CHECK RECEIVER';hint=d.error||'Decoder reports a tuner problem; check the dongle and radar log.'}
  else if(d.rate>0||has){status='DECODING';hint='Valid aircraft reception detected. Aircraft without a decoded position will not appear on the map.'}
  else if(!d.reception){status='WAITING FOR STATS';hint='Decoder statistics not available yet or stale. Aircraft message rate is updated independently.'}
  else if(count>0){status='INPUT ACTIVE';hint=r.preambles>0?'SDR samples and candidate Mode-S pulses received, but no current decoded messages. Pulses can be interference.':'SDR samples are being processed; no current valid aircraft messages. Try lower gain with an external LNA or check the antenna.'}
  else if(count===0){status='NO SAMPLES REPORTED';hint='Decoder reported zero processed samples. Check USB connection and radar log. In System health, try Reconnect SDR before restarting radar.'}
  else {status='STATS AVAILABLE';hint='Decoder did not report an input sample count.'}
  if(finite(d.reception_age)&&d.reception)hint+=' Statistics updated '+Math.round(d.reception_age)+' seconds ago.';
 }
 text('rf-status',status);text('rf-hint',hint);
}

const flightCache=new Map();let flightPending=new Set(),flightRetry=new Map(),flightFollow=false,flightLast=null,flightDetailKey='',flightLastMeta=null;
function flightNode(tag,content,cls){const n=document.createElement(tag);if(content!=null)n.textContent=content;if(cls)n.className=cls;return n}
function flightKey(a){return a.hex+'|'+a.flight}
function flightOnline(){return $('flight-online').checked}
function onlineEntry(a){return flightCache.get(flightKey(a))||null}
async function lookupFlight(a){
 if(!flightOnline()||!a||! /^[0-9a-f]{6}$/.test(a.hex))return;
 const key=flightKey(a);if(onlineEntry(a)||flightPending.size||(flightRetry.get(key)||0)>Date.now())return;
 flightPending.add(key);
 try{const data=await api('radar/lookup?hex='+encodeURIComponent(a.hex));if(flightCache.size>=100)flightCache.delete(flightCache.keys().next().value);flightCache.set(key,{data})}
 catch(e){if(flightRetry.size>=100)flightRetry.delete(flightRetry.keys().next().value);flightRetry.set(key,Date.now()+30000)}
 finally{flightPending.delete(key);if(current==='radar'&&radarSelected===a.hex&&radarData)renderFlightDetail(radarData)}
}
function flightMetric(parent,k,v){const b=flightNode('div');b.append(flightNode('small',k),flightNode('strong',v));parent.append(b)}
function flightChart(parent,trail){
 parent.append(flightNode('h3','Observed altitude & speed'));
 const pts=trail.filter(p=>Number.isFinite(p[3])&&(Number.isFinite(p[2])||Number.isFinite(p[4])));
 if(pts.length<2){parent.append(flightNode('p','Waiting for more locally received positions.','muted'));return}
 const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 300 96');svg.setAttribute('role','img');svg.setAttribute('aria-label','Altitude and speed history, separate scales');
 const line=(k,color)=>{const vals=pts.filter(p=>Number.isFinite(p[k]));if(vals.length<2)return;const lo=Math.min(...vals.map(p=>p[k])),hi=Math.max(lo+1,...vals.map(p=>p[k]));const x=p=>8+(p[3]-pts[0][3])/Math.max(1,pts[pts.length-1][3]-pts[0][3])*284,y=p=>82-(p[k]-lo)/(hi-lo)*66;const path=document.createElementNS(ns,'polyline');path.setAttribute('points',vals.map(p=>x(p)+','+y(p)).join(' '));path.setAttribute('fill','none');path.setAttribute('stroke',color);path.setAttribute('stroke-width','2');svg.append(path)};
 line(2,'#35d6b2');line(4,'#78baff');parent.append(svg,flightNode('p','Altitude (green) · Speed (blue) · separate scales · local observations','muted'));
}
function renderFlightDetail(d){
 const detail=$('aircraft-detail'),a=d.aircraft.find(a=>a.hex===radarSelected);
 $('aircraft-clear').hidden=!radarSelected;
 if(!radarSelected){flightLast=null;flightFollow=false;flightDetailKey='';flightLastMeta=null;detail.replaceChildren(flightNode('p','Select an aircraft on the map or in the list.','muted'));return}
 if(a)flightLast=a;
 const ac=a||((flightLast&&flightLast.hex===radarSelected)?flightLast:null);
 if(!ac){detail.replaceChildren(flightNode('p','Aircraft no longer in reception.','muted'));return}
 const entry=flightOnline()?onlineEntry(ac):null,meta=entry?.data||{},info=meta.aircraft||{},route=meta.route,photo=meta.photo;
 const key=flightKey(ac)+'|'+flightOnline()+'|'+!!a;
 if(key!==flightDetailKey||entry!==flightLastMeta){
  detail.replaceChildren();flightDetailKey=key;flightLastMeta=entry;
  const title=flightNode('div',null,'flight-title');title.append(flightNode('h2',ac.flight||ac.hex.toUpperCase()),flightNode('p',route?.airline||'Locally received aircraft','muted'));detail.append(title);
  if(photo){const link=flightNode('a');link.href=photo.link;link.target='_blank';link.rel='noopener noreferrer';link.className='flight-photo';const img=flightNode('img');img.src=photo.url;img.alt='Photo of aircraft '+(info.registration||ac.hex.toUpperCase());img.referrerPolicy='no-referrer';img.onerror=()=>{img.hidden=true;link.querySelector('.flight-photo-credit').textContent='Photo unavailable · © '+photo.credit};link.append(img,flightNode('small','© '+photo.credit+' · Planespotters.net','flight-photo-credit'));detail.append(link)}
  else detail.append(flightNode('div',!flightOnline()?'Enable online details for aircraft photos':entry?'No credited photo available':'Aircraft photo lookup pending','flight-photo-empty'));
  if(route){const rt=flightNode('div',null,'flight-route');for(const [i,p] of [route.origin,route.destination].entries()){if(i)rt.append(flightNode('span','→','flight-arrow'));const col=flightNode('div');col.append(flightNode('strong',p.iata_code||p.icao_code),flightNode('small',p.municipality||p.name));rt.append(col)}detail.append(rt,flightNode('p','Flight '+(route.flight_number||ac.flight)+' · Callsign route lookup, not verified live schedule.','muted'),flightNode('p','Route: adsbdb · David Taylor and Jim Mason','muted'))}
  else detail.append(flightNode('p',flightOnline()?(entry?'Route not available':'Route lookup pending'):'Online route lookup is disabled.','muted'));
  const identity=flightNode('div',null,'radar-detail-grid');for(const [k,v] of [['Aircraft type',info.type||ac.t||'—'],['Registration',info.registration||ac.r||'—'],['Manufacturer',info.manufacturer||'—'],['ICAO address',ac.hex.toUpperCase()],['Type code',info.icao_type||ac.t||'—'],['Registered country',info.registered_owner_country_name||'—']])flightMetric(identity,k,v);detail.append(identity);
  if(meta.aircraft)detail.append(flightNode('p','Aircraft reference data: adsbdb.','muted'));
  const controls=flightNode('div',null,'actions flight-actions');const follow=flightNode('button',flightFollow?'Stop following':'Follow aircraft');follow.type='button';follow.onclick=()=>{flightFollow=!flightFollow;follow.textContent=flightFollow?'Stop following':'Follow aircraft';const latest=radarData?.aircraft.find(x=>x.hex===radarSelected);if(flightFollow&&latest&&position(latest)&&radarMap)radarMap.panTo([latest.lat,latest.lon],{animate:false})};const fit=flightNode('button','Fit local trail');fit.type='button';fit.onclick=()=>{const latest=radarData?.aircraft.find(x=>x.hex===radarSelected)||flightLast;const pts=(latest?.trail||[]).map(p=>[p[0],p[1]]);if(pts.length&&radarMap)radarMap.fitBounds(pts,{padding:[25,25],maxZoom:11})};controls.append(follow,fit);detail.append(controls,flightNode('div',null,'flight-live-values'));
 }
 const live=detail.querySelector('.flight-live-values');live.replaceChildren(flightNode('p',a?'LIVE · YOUR RECEIVER':'LAST RECEIVED · CONTACT LOST','flight-local-label'));
 const g=flightNode('div',null,'radar-detail-grid');for(const [k,v] of [['Barometric altitude',value(ac.alt_baro,typeof ac.alt_baro==='number'?' ft':'')],['GPS altitude',value(ac.alt_geom,' ft')],['Ground speed',value(ac.gs,' kt')],['Heading',value(ac.track,'°')],['Vertical rate',value(ac.baro_rate??ac.geom_rate,' ft/min')],['Range',value(ac.distance,' mi')],['Signal',value(ac.rssi,' dBFS')],['Squawk',value(ac.squawk)],['Messages',value(ac.messages)],['Position',position(ac)?ac.lat.toFixed(3)+', '+ac.lon.toFixed(3):'—']])flightMetric(g,k,v);live.append(g);flightChart(live,ac.trail||[]);live.append(flightNode('p',(ac.trail||[]).length+' locally received trail points · no predicted path.','muted'));
 if(flightFollow&&a&&position(a)&&radarMap)radarMap.panTo([a.lat,a.lon],{animate:false});
 if(a)lookupFlight(a);
}
$('aircraft-clear').onclick=()=>{radarSelected=null;flightFollow=false;flightLast=null;renderRadar()};
try{$('flight-online').checked=localStorage.getItem('signalhunter-flight-online')==='true'}catch(e){}
$('flight-online').onchange=()=>{try{localStorage.setItem('signalhunter-flight-online',String(flightOnline()))}catch(e){}flightDetailKey='';if(radarData)renderFlightDetail(radarData)};
setInterval(()=>{if(current==='radar')loadRadarHistory()},5000);

let savedTrailLayers=[],savedTrailPoints=[],trailMarker=null,trailTimer=null,trailRequest=0,ringLayers=[],ringsKey='';
function clearSavedTrail(){++trailRequest;clearInterval(trailTimer);trailTimer=null;for(const l of savedTrailLayers)l.remove();savedTrailLayers=[];trailMarker?.remove();trailMarker=null;savedTrailPoints=[];$('trail-play').disabled=true;$('trail-play').textContent='Play saved trail';text('trail-info','')}
async function loadSavedTrail(hex){
 clearSavedTrail();const seq=trailRequest;try{const r=await api('radar/trail?hex='+encodeURIComponent(hex));if(seq!==trailRequest)return;savedTrailPoints=r.points;
 if(!savedTrailPoints.length||!radarMap){text('trail-info',savedTrailPoints.length?'Map unavailable.':'No saved positions for this aircraft yet.');return}
 let segment=[];const drawSegment=()=>{if(segment.length)savedTrailLayers.push(L.polyline(segment,{color:'#fbbf24',weight:3,dashArray:'7 5'}).addTo(radarMap));segment=[]};
 for(let i=0;i<savedTrailPoints.length;i++){const p=savedTrailPoints[i];if(i&&p[3]-savedTrailPoints[i-1][3]>120)drawSegment();segment.push([p[0],p[1]])}drawSegment();
 radarMap.fitBounds(savedTrailPoints.map(p=>[p[0],p[1]]),{padding:[30,30],maxZoom:10});
 text('trail-info',hex.toUpperCase()+' · '+savedTrailPoints.length+' saved positions · latest receiver session · gaps over 2 minutes are not joined.');$('trail-play').disabled=savedTrailPoints.length<2;
 }catch(e){if(seq===trailRequest)text('trail-info',e.message)}
}
function renderDistanceRings(loc){const key=loc&&$('radar-rings').checked?loc.lat+','+loc.lon:'';if(key===ringsKey)return;ringsKey=key;for(const l of ringLayers)l.remove();ringLayers=[];if(!key||!radarMap||typeof L.circle!=='function')return;for(const mi of [25,50,100,150]){const l=L.circle([loc.lat,loc.lon],{radius:mi*1609.344,color:'#35d6b2',weight:1,fill:false,dashArray:'4 5',interactive:false}).addTo(radarMap);ringLayers.push(l)}}
$('trail-clear').onclick=clearSavedTrail;
$('trail-play').onclick=()=>{if(trailTimer){clearInterval(trailTimer);trailTimer=null;$('trail-play').textContent='Play saved trail';return}if(!savedTrailPoints.length||!radarMap)return;let i=0;trailMarker?.remove();trailMarker=L.circleMarker([savedTrailPoints[0][0],savedTrailPoints[0][1]],{radius:6,color:'#fbbf24',fillOpacity:1}).addTo(radarMap);$('trail-play').textContent='Stop playback';trailTimer=setInterval(()=>{const p=savedTrailPoints[i++];if(!p){clearInterval(trailTimer);trailTimer=null;$('trail-play').textContent='Play saved trail';return}trailMarker.setLatLng([p[0],p[1]]);text('trail-info','Saved position '+i+'/'+savedTrailPoints.length+' · '+new Date(p[3]*1000).toLocaleString()+' · accelerated replay (one point per step).')},250)};
$('radar-rings').onchange=()=>renderDistanceRings(radarData?.location);
async function loadRadarDaily(){if(current!=='radar')return;try{const d=await api('radar/daily'),t=$('radar-daily');t.replaceChildren();for(const a of d){const r=t.insertRow();cell(r,a.day);cell(r,a.aircraft);cell(r,a.points);cell(r,value(a.range,' mi'))}if(!t.rows.length)empty(t,4,'No saved positions yet.')}catch(e){}}
setInterval(loadRadarDaily,15000);

let coverageLayers=[],coverageSeq=0;
async function loadCoverage(){
 const seq=++coverageSeq;for(const l of coverageLayers)l.remove();coverageLayers=[];
 if(!$('radar-coverage').checked||!radarMap){text('coverage-info','');return}
 try{const data=await api('radar/coverage');if(seq!==coverageSeq||!$('radar-coverage').checked||!radarMap)return;
 const max=Math.max(1,...data.map(r=>r.points));for(const r of data){const opacity=.15+.55*Math.log1p(r.points)/Math.log1p(max);const l=L.rectangle([[r.lat,r.lon],[r.lat+.25,r.lon+.25]],{stroke:false,fillColor:'#35d6b2',fillOpacity:opacity}).addTo(radarMap);l.bindTooltip(r.points+' received positions · '+r.aircraft+' aircraft');coverageLayers.push(l)}
 text('coverage-info',data.length+' observed 0.25° cells in the past seven days. Density depends on aircraft traffic and listening time; blank areas are not proof of no reception.');
 }catch(e){if(seq===coverageSeq)text('coverage-info',e.message)}
}
$('radar-coverage').onchange=loadCoverage;
