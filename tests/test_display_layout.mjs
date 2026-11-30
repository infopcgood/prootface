import test from 'node:test';
import assert from 'node:assert/strict';
import {validateDisplayLayout,regionPixels,cornerColumnShifts} from '../prootface/web/display-layout.mjs';
const d={schema:1,regions:[{rect:[.1,.2,.3,.6],offset:[.4,0],control:'layout_nose_forward'}]};
test('display placement reflects exactly once and preserves reference coordinates',()=>{
 const c=validateDisplayLayout(d),r=c.regions[0];
 assert.deepEqual(regionPixels(r,10,10),[1,2,3,6,4,0]);
 assert.deepEqual(regionPixels(r,10,10,true),[7,2,9,6,-4,0]);
 assert.deepEqual(regionPixels(r,10,10,false,0),[1,2,3,6,0,0]);
 assert.deepEqual(r.rect,d.regions[0].rect);
});
test('malformed display placement and nonfinite controls are rejected',()=>{
 for(const value of [{},{schema:1,regions:[]},{schema:1,regions:[{rect:[0,0,2,1],offset:[0,0],control:'layout_a'}]}])assert.throws(()=>validateDisplayLayout(value));
 assert.throws(()=>regionPixels(d.regions[0],10,10,false,NaN));
});
test('mouth retraction opens a gap without moving the nose or snapping on contact',()=>{
 const source=d.regions[0],mouth={...source,control:'layout_mouth_forward',pose_offsets:{opening:[-.15,0],spread:[-.05,0]}};
 const r=validateDisplayLayout({schema:2,regions:[source,mouth]}).regions;
 const pose={opening:.8,spread:.4,seal:0};
 assert.equal(regionPixels(r[0],100,100,false,1,pose)[4],40);
 assert.equal(regionPixels(r[1],100,100,false,1,pose)[4],26);
 assert.equal(regionPixels(r[1],100,100,true,1,pose)[4],-26);
 assert.equal(regionPixels(r[1],100,100,false,1,{...pose,seal:1})[4],26);
 assert.equal(regionPixels(r[1],100,100,false,1,{})[4],40);
 assert.equal(regionPixels(r[1],100,100,false,0,pose)[4],0);
 assert.throws(()=>regionPixels(r[1],100,100,false,1,{opening:NaN}));
 assert.throws(()=>validateDisplayLayout({schema:1,regions:[mouth]}),/schema 2/);
});
test('posterior clearance is mirrored, keeps the front fixed and follows mouth emotion',()=>{
 const region={rect:[0,.4,1,1],offset:[0,0],control:'layout_mouth_forward',corner_drop:{x_range:[0,.8],amount:.2,pose_weights:{expression_mouth_neutral:1,expression_mouth_happy:1},default:1}};
 const r=validateDisplayLayout({schema:3,regions:[region]}).regions[0];
 const a=cornerColumnShifts(r,20,10),b=cornerColumnShifts(r,20,10,true);
 assert.equal(a[0],2);assert.equal(a[19],0);assert.deepEqual(a,[...b].reverse());
 assert.equal(cornerColumnShifts(r,20,10,false,1,{expression_mouth_neutral:0,expression_mouth_happy:0}),null);
 assert.equal(cornerColumnShifts(r,20,10,false,0),null);
 assert.throws(()=>validateDisplayLayout({schema:2,regions:[region]}));
});

