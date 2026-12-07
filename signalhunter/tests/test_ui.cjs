// Exercise the actual HTML, scripts and Leaflet against deterministic API fixtures.
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const {JSDOM,VirtualConsole}=require('jsdom');
const root=path.resolve(__dirname,'../web'),errors=[],posts=[];
const vc=new VirtualConsole();vc.on('jsdomError',e=>errors.push(e.message));
const dom=new JSDOM(fs.readFileSync(path.join(root,'index.html'),'utf8'),{url:'http://localhost:8080',runScripts:'dangerously',pretendToBeVisual:true,virtualConsole:vc});
const w=dom.window,d=w.document,$=id=>d.getElementById(id);const style=d.createElement('style');style.textContent=fs.readFileSync(path.join(root,'style.css'),'utf8');d.head.append(style);let mode='idle',marineRunning=false;
const photo={url:'/api/aircraft/photo?name='+'a'.repeat(64)+'.jpg',link:'https://commons.wikimedia.org/wiki/File:Test.jpg',credit:'Test photographer',license:'CC BY-SA 4.0',license_url:'https://creativecommons.org/licenses/by-sa/4.0/',provider:'Wikimedia Commons',match:'type',cached:true};
const record={hex:'abc123',flight:'TEST1',first_seen:'2026-01-01T10:00:00Z',last_seen:'2026-01-01T10:01:00Z',updated:null,status:'retry',next_try:1,error:'Retry scheduled',metadata:{aircraft:{registration:'G-TEST',type:'Airbus A320'},photo}};
const vessel={mmsi:'123456789',name:'TEST VESSEL',type:70,speed:12.3,heading:90,course:91,destination:'LONDON',distance:2.5,lat:50,lon:-1,seen:1,first_seen:record.first_seen,last_seen:record.last_seen};
const health={temp:40,memory:10,free_gb:100,load:0};
w.fetch=async(url,opts={})=>{
 const p=String(url).replace('/api/','').split('?')[0],data=opts.body?JSON.parse(opts.body):null;
 if(data){posts.push({p,data});if(p==='marine/start'){mode='marine';marineRunning=true}if(p==='marine/stop'||p==='receiver/stop'){mode='idle';marineRunning=false}}
 let result;
 if(p==='status')result={mode,health,total:0,hits:0,session_hits:0,sweep:0,version:'0.7.0',message:'Receiver ready',instance:'test'};
 else if(p==='marine')result={running:marineRunning,available:true,vessels:marineRunning?[vessel]:[],messages:2,channels:{A:1,B:1},invalid:0,location:{lat:50,lon:-1},decoder_alive:marineRunning,last_message:record.last_seen};
 else if(p==='marine/history')result=[vessel];
 else if(p==='aircraft')result={items:[record],total:1,offset:0};
 else if(p==='radar')result={aircraft:[{hex:'abc123',flight:'TEST1',lat:50,lon:-1,seen:1,trail:[]}],messages:1,rate:1,unique:1,running:mode==='radar',available:true,location:{lat:50,lon:-1}};
 else if(p==='radar/lookup')result=record.metadata;
 else if(p==='autonomous')result={enabled:false};
 else if(p==='update/check')result={available:false};
 else if(p==='power')result={restart:true,reboot:true,busy:false,recovery:{enabled:false,usb_present:true,message:'Ready'}};
 else if(p==='spectrum')result={points:[]};
 else result=[];
 return {ok:true,json:async()=>result};
};
w.HTMLCanvasElement.prototype.getContext=()=>({clearRect(){},fillRect(){},fillText(){}});
w.HTMLDialogElement.prototype.showModal=function(){this.open=true};w.HTMLDialogElement.prototype.close=function(){this.open=false;this.dispatchEvent(new w.Event('close'))};
w.SVGSVGElement.prototype.createSVGRect=()=>({});w.confirm=()=>true;
const append=source=>{const script=d.createElement('script');script.textContent=source;d.body.append(script)};
append(fs.readFileSync(require.resolve('leaflet/dist/leaflet.js'),'utf8'));
for(const name of ['app.js','radar.js','aircraft.js','marine.js'])append(fs.readFileSync(path.join(root,name),'utf8'));
const settle=()=>new Promise(r=>setTimeout(r,30));
(async()=>{
 await settle();assert.equal(errors.length,0,errors.join('\n'));assert.match(w.getComputedStyle(d.querySelector('#marine .radar-layout')).gridTemplateColumns,/^330px/,'Inspector column must be narrow; map column must expand');
 // Main navigation routes to both modules and preserves the existing pages.
 $('navtoggle').click();assert($('navdrawer').open);d.querySelector('[data-page="marine"]').click();await settle();assert(!$('marine').hidden);assert($('dashboard').hidden);assert(!$('navdrawer').open);assert.equal($('marine-start').disabled,false);
 $('marine-start').click();await settle();assert.equal(mode,'marine');assert.equal($('marine-start').disabled,true);assert.equal($('marine-count').textContent,'1');assert.match($('marine-rows').textContent,/TEST VESSEL/);
 $('marine-rows').rows[0].click();assert.match($('vessel-detail').textContent,/123456789/);assert.match($('vessel-detail').textContent,/LONDON/);assert.match($('vessel-detail').textContent,/12.3 kt/);
 $('marine-tiles').checked=false;$('marine-tiles').dispatchEvent(new w.Event('change'));assert.match($('marine-map-info').textContent,/disabled/);$('marine-tiles').checked=true;$('marine-tiles').dispatchEvent(new w.Event('change'));
 $('marine-reload').click();$('marine-fit').click();$('marine-stop').click();await settle();assert.equal(mode,'idle');assert.equal($('marine-stop').disabled,true);assert.match($('marine-history').textContent,/TEST VESSEL/);$('marine-history').rows[0].click();assert.match($('vessel-detail').textContent,/SAVED REPORT/);
 w.showPage('aircraft-db');await settle();assert.match($('aircraft-db-rows').textContent,/G-TEST/);$('aircraft-db-rows').querySelector('button').click();assert.match($('aircraft-db-detail').textContent,/Aircraft-type photo/);assert.match($('aircraft-db-detail').textContent,/Test photographer/);assert.match($('aircraft-db-detail').textContent,/CC BY-SA/);$('aircraft-db-detail').querySelector('button').click();await settle();assert(posts.some(x=>x.p==='aircraft/refresh'&&x.data.hex==='abc123'));
 w.showPage('radar');await settle();$('flight-online').checked=true;$('flight-online').dispatchEvent(new w.Event('change'));$('radar-rows').rows[0].click();await settle();assert.match($('aircraft-detail').textContent,/Aircraft-type photo/);
 w.showPage('settings');await settle();assert($('power-reboot').disabled===false);assert.match($('update-current').textContent,/0.7.0/);
 w.showPage('dashboard');await settle();assert(!$('dashboard').hidden);assert.equal(errors.length,0,errors.join('\n'));
 console.log('UI DOM + real Leaflet: navigation, vessel markers/inspector, history, controls, tile lifecycle, aircraft credits/type label, refresh, aircraft radar and system controls PASS');
})().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>dom.window.close());
