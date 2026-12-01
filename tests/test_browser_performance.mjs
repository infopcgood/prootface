import test from 'node:test';
import assert from 'node:assert/strict';
import {PerformanceStats} from '../prootface/web/performance.mjs';
import {composeDisplayLayout} from '../prootface/web/display-layout.mjs';

test('client timings stay bounded and rates expire',()=>{
 let now=0;const stats=new PerformanceStats(()=>now,3);
 for(const ms of [100,1,2,3])stats.observe('draw',ms);
 stats.event('frames');now=1000;stats.event('frames');
 assert.equal(stats.snapshot().rates_hz.frames,2);
 assert.equal(stats.snapshot().timings.draw.p95_ms,3);
 now=7000;assert.equal(stats.snapshot().rates_hz.frames,0);
});
test('identical integer shifts copy whole runs of columns',()=>{
 const copies=[],ctx={fillRect(){},drawImage(...args){copies.push(args);}};
 const source={},canvas={width:100,height:40,getContext(){return ctx;}};
 const layout={regions:[{rect:[0,0,1,1],offset:[0,0],control:'layout_mouth_forward',
  corner_drop:{x_range:[0,.6],amount:.1,pose_weights:{expression_mouth_neutral:1},default:1}}]};
 composeDisplayLayout(source,canvas,layout,{},'left');
 assert.ok(copies.length<12,'one Canvas copy per column was not eliminated');
 assert.equal(copies.slice(1).reduce((sum,a)=>sum+a[3],0),100);
});
