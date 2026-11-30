import test from 'node:test';
import assert from 'node:assert/strict';
import {validateDisplayLayout,regionPixels} from '../prootface/web/display-layout.mjs';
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

