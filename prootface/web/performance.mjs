// Bounded local timings; no comparison of clocks on different computers.
export class PerformanceStats{
 constructor(clock=()=>performance.now(),limit=240){this.clock=clock;this.limit=limit;this.started=clock();this.timings={};this.events={};}
 observe(name,ms){if(!Number.isFinite(ms)||ms<0)throw Error('Invalid timing');const a=this.timings[name]??=[];a.push(ms);if(a.length>this.limit)a.shift();}
 event(name){const now=this.clock(),a=this.events[name]??=[];a.push(now);while(a.length&&(a[0]<now-5000||a.length>4096))a.shift();}
 snapshot(){const now=this.clock(),seconds=Math.min(5,(now-this.started)/1000),timings={};
  for(const [key,a] of Object.entries(this.timings)){const v=[...a].sort((a,b)=>a-b);timings[key]={samples:v.length,p50_ms:v[Math.max(0,Math.ceil(v.length*.5)-1)],p95_ms:v[Math.max(0,Math.ceil(v.length*.95)-1)],max_ms:v.at(-1)};}
  return {rates_hz:Object.fromEntries(Object.entries(this.events).map(([k,v])=>[k,seconds>0?v.filter(t=>t>=now-5000).length/seconds:0])),timings};}
}
