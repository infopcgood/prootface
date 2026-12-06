import {Renderer} from './renderer.mjs';
import {PerformanceStats} from './performance.mjs';
const stats=new PerformanceStats();
const $=s=>document.querySelector(s);
async function json(url){const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),5000);try{const r=await fetch(url,{cache:'no-store',signal:controller.signal});if(!r.ok)throw Error(await r.text());return await r.json();}finally{clearTimeout(timer);}}
async function post(url,data){try{const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const j=await r.json();if(!r.ok)throw Error(j.error);$('#error').textContent='';}catch(e){$('#error').textContent=e.message;}}
const [character,panel,info]=await Promise.all([json('/api/character'),json('/api/panel-layout'),json('/api/demo-info')]);
const [fw,fh]=panel.frame_size,fit=panel.fit,points=panel.positions;
const min=[Math.min(...points.map(p=>p[0])),Math.min(...points.map(p=>p[1]))],max=[Math.max(...points.map(p=>p[0])),Math.max(...points.map(p=>p[1]))];
function hull(points){
 const p=[...points].sort((a,b)=>a[0]-b[0]||a[1]-b[1]),cross=(o,a,b)=>(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0]);
 const lower=[],upper=[];for(const a of p){while(lower.length>=2&&cross(lower.at(-2),lower.at(-1),a)<=0)lower.pop();lower.push(a);}
 for(const a of p.toReversed?p.toReversed():[...p].reverse()){while(upper.length>=2&&cross(upper.at(-2),upper.at(-1),a)<=0)upper.pop();upper.push(a);}
 return lower.slice(0,-1).concat(upper.slice(0,-1));
}
const outline=hull(points),front=Object.values(Object.fromEntries([...new Set(points.map(p=>p[1]))].sort((a,b)=>a-b).map(y=>[String(y),[Math.max(...points.filter(p=>p[1]===y).map(p=>p[0])),y]])));
const renderers=['left','right'].map(side=>{const c=document.createElement('canvas');c.className='source-canvas';document.body.append(c);const r=new Renderer(c,side,character);r.renderSize=[fw,fh];return r;});
const motionLayouts=renderers.map(r=>r.displayLayout);
$('#pullback').disabled=!motionLayouts.some(l=>l?.regions.some(r=>r.pose_offsets));
$('#corners').disabled=!motionLayouts.some(l=>l?.regions.some(r=>r.corner_drop));
const scratch=document.createElement('canvas');scratch.width=fw;scratch.height=fh;const sx=scratch.getContext('2d',{willReadFrequently:true});
const samplePoints=points.map(([x,y])=>[(x-fit.offset_mm[0])/fit.mm_per_pixel,(y-fit.offset_mm[1])/fit.mm_per_pixel]);
let state=null,serverInstance=null,lastSequence=-1,lastGroup=-1,force=true,presentation=24;
const placement={nose:1,mouth:1};let samples=[],drawn=0,serverPerformance=null,previousRender=null;
$('#panel-info').textContent=points.length.toLocaleString()+' LED positions per complete fabrication layout · opposite layout mirrored for this visual preview';
function sample(data,x,y){
 if(x<0||y<0||x>=fw-1||y>=fh-1)return [0,0,0];
 const a=Math.floor(x),b=Math.floor(y),u=x-a,v=y-b,out=[0,0,0];
 for(const [xx,yy,w] of [[a,b,(1-u)*(1-v)],[a+1,b,u*(1-v)],[a,b+1,(1-u)*v],[a+1,b+1,u*v]])for(let k=0;k<3;k++)out[k]+=data[(yy*fw+xx)*4+k]*w;
 return out;
}
function drawPanel(side,data){
 const canvas=$('#panel-'+(side?'right':'left')),ctx=canvas.getContext('2d'),w=canvas.width,h=canvas.height;
 ctx.fillStyle='#03070c';ctx.fillRect(0,0,w,h);
 const scale=Math.min((w-52)/(max[0]-min[0]),(h-50)/(max[1]-min[1])),ox=(w-(max[0]-min[0])*scale)/2,oy=(h-(max[1]-min[1])*scale)/2;
 function p([x,y]){let xx=(x-min[0])*scale;if(side)xx=(max[0]-min[0])*scale-xx;return [xx+ox,(y-min[1])*scale+oy];}
 ctx.beginPath();outline.forEach((a,i)=>{const [x,y]=p(a);i?ctx.lineTo(x,y):ctx.moveTo(x,y);});ctx.closePath();ctx.fillStyle='#050b12';ctx.fill();ctx.strokeStyle='#283b51';ctx.lineWidth=2;ctx.stroke();
 const colors=[],radius=Math.max(1,scale*.95);
 for(let i=0;i<points.length;i++){
  const [x,y]=p(points[i]),[a,b]=samplePoints[i],rgb=sample(data,side?fw-1-a:a,b);colors.push(rgb);
  ctx.fillStyle='#0e1824';ctx.fillRect(x-radius,y-radius,2*radius,2*radius);
  const peak=Math.max(...rgb);
  if(peak>1){ctx.fillStyle='rgb('+rgb.map(Math.round).join(',')+')';ctx.fillRect(x-radius,y-radius,2*radius,2*radius);}
 }
 if($('#guides').checked){ctx.beginPath();front.forEach((a,i)=>{const [x,y]=p(a);i?ctx.lineTo(x,y):ctx.moveTo(x,y);});ctx.strokeStyle='#b5975266';ctx.lineWidth=1.5;ctx.stroke();}
 return colors;
}
function render(){
 if(!state)return;
 const pose={...state.pose,layout_nose_forward:placement.nose,layout_mouth_forward:placement.mouth};
 const started=performance.now();
 samples=renderers.map((r,i)=>{const a=performance.now();r.draw(pose,state.style);const b=performance.now();
  sx.clearRect(0,0,fw,fh);sx.drawImage(r.canvas,0,0,fw,fh);const pixels=sx.getImageData(0,0,fw,fh).data,c=performance.now();
  const colors=drawPanel(i,pixels),d=performance.now();stats.observe('scene_submit',b-a);stats.observe('copy_readback',c-b);stats.observe('panel_draw',d-c);return colors;});
 const finished=performance.now();stats.observe('both_sides',finished-started);stats.event('rendered');
 if(previousRender!==null)stats.observe('render_interval',finished-previousRender);previousRender=finished;
 drawn++;force=false;
}
function accept(next){
 if(next.server_instance!==serverInstance){serverInstance=next.server_instance;lastSequence=-1;lastGroup=-1;force=true;}
 if(!next.pose||next.sequence<=lastSequence)return;lastSequence=next.sequence;state=next;stats.event('states');
 $('#connection').textContent=next.mode==='live'?(next.tracking?'Live tracking':'Waiting for UDP'):'Connected · '+next.mode;
 const following = next.expression?.follow_face === true;
 const followButton = $('#follow-face');
 followButton.classList.toggle('selected', following);
 followButton.setAttribute('aria-pressed', String(following));
 $('#scene').textContent=(next.expression?.parts?.mouth?.selected??'neutral')+' · '+next.label;
 $('#pause').textContent=next.replay?.paused?'Resume':'Pause';$('#pause').disabled=next.mode!=='replay';
 document.querySelectorAll('[data-mode]').forEach(b=>b.classList.toggle('selected',b.dataset.mode===next.mode));
 document.querySelectorAll('[data-expression]').forEach(b=>b.classList.toggle('selected',!following&&b.dataset.expression===next.expression?.parts?.[$('#part').value==='eyes'?'eyes':'mouth']?.selected));
}
let polling=false,inFlight=0,maxInFlight=0;
async function poll(){
 const started=performance.now();polling=true;inFlight++;maxInFlight=Math.max(maxInFlight,inFlight);
 try{const next=await json('/api/animation');stats.observe('state_request',performance.now()-started);accept(next);}
 catch(e){$('#connection').textContent='Reconnecting';$('#error').textContent=e.message;}
 finally{inFlight--;polling=false;setTimeout(poll,Math.max(0,1000/24-(performance.now()-started)));}
}
poll();
function diagnostics(){return {client:stats.snapshot(),server:serverPerformance,source_size:[fw,fh],presentation_fps:presentation,max_in_flight:maxInFlight,
 graphics:renderers.map(r=>{const gl=r.gl,e=gl.getExtension('WEBGL_debug_renderer_info');return gl.getParameter(e?e.UNMASKED_RENDERER_WEBGL:gl.RENDERER);})};}
const number=x=>Number.isFinite(x)?x.toFixed(1):'—';
async function updatePerformance(){
 try{serverPerformance=await json('/api/performance');const c=stats.snapshot(),s=serverPerformance.application;
  $('#performance-status').textContent='Controller '+number(s?.rates_hz?.ticks)+' Hz · received '+number(c.rates_hz.states)+' Hz · displayed '+number(c.rates_hz.rendered)+' fps · both-side render p95 '+number(c.timings.both_sides?.p95_ms)+' ms · state request p95 '+number(c.timings.state_request?.p95_ms)+' ms · source '+fw+' × '+fh+' per side';
 }catch(e){$('#performance-status').textContent='Performance request failed: '+e.message;}
 setTimeout(updatePerformance,2000);
}
$('#download-performance').onclick=()=>{const blob=new Blob([JSON.stringify(diagnostics(),null,2)],{type:'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='prootface-performance.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
updatePerformance();
for(const b of document.querySelectorAll('[data-mode]'))b.onclick=()=>post('/api/control',{mode:b.dataset.mode});
$('#pause').onclick=()=>post('/api/replay',{paused:!state?.replay?.paused});
$('#follow-face').disabled = !info.expressions.some(name => ['happy', 'sad', 'angry'].includes(name));
$('#follow-face').onclick = () => post('/api/expression', {expression:'auto'});
for(const name of info.expressions){const b=document.createElement('button');b.textContent=name;b.dataset.expression=name;b.onclick=()=>post('/api/expression',{expression:name,part:$('#part').value});$('#expressions').append(b);}
function setPlacement(nose,mouth){placement.nose=nose;placement.mouth=mouth;for(const k of ['nose','mouth']){$('#'+k).value=placement[k];$('#'+k+'-value').textContent=Math.round(placement[k]*100)+'%';}$('#before').classList.toggle('selected',nose===0&&mouth===0);$('#after').classList.toggle('selected',nose===1&&mouth===1);force=true;}
for(const k of ['nose','mouth'])$('#'+k).oninput=e=>setPlacement(k==='nose'?+e.target.value:placement.nose,k==='mouth'?+e.target.value:placement.mouth);
$('#before').onclick=()=>setPlacement(0,0);$('#after').onclick=()=>setPlacement(1,1);
$('#fps').onchange=e=>{presentation=+e.target.value;force=true;};$('#guides').onchange=()=>force=true;
function updateCorrections(){renderers.forEach((r,i)=>{r.displayLayout=motionLayouts[i]&&{...motionLayouts[i],regions:motionLayouts[i].regions.map(original=>{const region={...original};if(!$('#pullback').checked)delete region.pose_offsets;if(!$('#corners').checked)delete region.corner_drop;return region;})};});force=true;}
$('#pullback').onchange=updateCorrections;$('#corners').onchange=updateCorrections;
const poses={rest:{opening:0,seal:1,rounding:0,spread:0},open:{opening:1,seal:0,rounding:0,spread:0},wide:{opening:1,seal:0,spread:1,rounding:0},round:{opening:1,seal:0,rounding:1,spread:0}};
for(const b of document.querySelectorAll('[data-pose]'))b.onclick=()=>post('/api/control',{mode:'manual',controls:poses[b.dataset.pose]});
function animate(){
 const group=state?Math.floor(state.sequence/(24/presentation)):-1;
 if(state&&(force||group!==lastGroup)){lastGroup=group;render();}
 requestAnimationFrame(animate);
}
window.prootfaceDemo={get state(){return state;},get samples(){return samples;},get ready(){return renderers.every(r=>r.textureReady)&&drawn>1;},get drawn(){return drawn;},renderers,panel,setPlacement,render,diagnostics,get polling(){return polling;}};
requestAnimationFrame(animate);

