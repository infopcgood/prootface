// Move complete rendered features; facial geometry and articulation stay intact.
export function validateDisplayLayout(value){
 if(value==null)return null;
 if(![1,2].includes(value.schema)||!Array.isArray(value.regions)||value.regions.length<1||value.regions.length>16)throw Error('Invalid display layout');
 return {schema:value.schema,regions:value.regions.map(r=>{
  const a=r.rect,b=r.offset;
  if(!Array.isArray(a)||a.length!==4||!Array.isArray(b)||b.length!==2||
   ![...a,...b].every(v=>typeof v==='number'&&Number.isFinite(v))||
   !(0<=a[0]&&a[0]<a[2]&&a[2]<=1&&0<=a[1]&&a[1]<a[3]&&a[3]<=1)||
   b.some(v=>Math.abs(v)>1)||typeof r.control!=='string'||!/^layout_[a-z][a-z0-9_]*$/.test(r.control))throw Error('Invalid display region');
  const motions=r.pose_offsets===undefined?{}:r.pose_offsets;
  if(motions===null||typeof motions!=='object'||Array.isArray(motions)||Object.keys(motions).length>16)throw Error('Invalid display motions');
  if(Object.keys(motions).length&&value.schema!==2)throw Error('Pose-dependent placement requires display layout schema 2');
  for(const [channel,vector] of Object.entries(motions)){
   if(!/^[a-z][a-z0-9_]*$/.test(channel)||!Array.isArray(vector)||vector.length!==2||
    !vector.every(v=>typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1))throw Error('Invalid display motion');
  }
  if(b.some((v,k)=>Math.abs(v)+Object.values(motions).reduce((n,a)=>n+Math.abs(a[k]),0)>1))throw Error('Combined display offsets exceed one frame');
  const item={rect:[...a],offset:[...b],control:r.control};
  if(Object.keys(motions).length)item.pose_offsets=Object.fromEntries(Object.entries(motions).map(([k,v])=>[k,[...v]]));
  return item;
 })};
}
export function regionPixels(region,width,height,mirrored=false,amount=1,pose={}){
 if(!Number.isFinite(amount))throw Error('Non-finite display placement');
 amount=Math.max(0,Math.min(1,amount));
 let [x0,y0,x1,y1]=region.rect,[dx,dy]=region.offset;
 for(const [channel,vector] of Object.entries(region.pose_offsets??{})){
  let value=Object.hasOwn(pose,channel)?pose[channel]:0;
  if(typeof value!=='number'||!Number.isFinite(value))throw Error('Non-finite display motion');
  value=Math.max(0,Math.min(1,value));dx+=value*vector[0];dy+=value*vector[1];
 }
 if(mirrored)[x0,x1,dx]=[1-x1,1-x0,-dx];
 const p=(v,n)=>Math.floor(v*n+.5);
 return [p(x0,width),p(y0,height),p(x1,width),p(y1,height),p(dx*amount,width),p(dy*amount,height)];
}
export function composeDisplayLayout(source,canvas,layout,pose,side){
 const w=canvas.width,h=canvas.height,ctx=canvas.getContext('2d',{alpha:false});
 ctx.globalCompositeOperation='source-over';ctx.imageSmoothingEnabled=false;
 ctx.fillStyle='#000';ctx.fillRect(0,0,w,h);ctx.drawImage(source,0,0);
 const regions=layout.regions.map(r=>regionPixels(r,w,h,side==='right',pose[r.control]??1,pose));
 for(const [x0,y0,x1,y1] of regions)ctx.fillRect(x0,y0,x1-x0,y1-y0);
 ctx.globalCompositeOperation='lighten';
 for(const [x0,y0,x1,y1,dx,dy] of regions)ctx.drawImage(source,x0,y0,x1-x0,y1-y0,x0+dx,y0+dy,x1-x0,y1-y0);
 ctx.globalCompositeOperation='source-over';
}

