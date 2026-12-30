const assert=require('node:assert/strict');
const {timeline,readRows}=require('../src/Metadata/timeline.cjs');

function parse(seq,session='s'){
 return JSON.stringify({session,adapter:'Kingmaker',seq,kind:'choice'})+'\n';
}
const interrupted=readRows(parse(1)+parse(3)+'{','s','Kingmaker',true);
assert.deepEqual(interrupted.gaps.map(x=>x.reason),['missing_rows','incomplete_session']);
assert.equal(interrupted.last,3);
assert.equal(readRows(parse(1)+'{','s','Kingmaker',false).last,1);
assert.throws(()=>readRows(parse(1)+parse(1),'s','Kingmaker',false));
assert.throws(()=>readRows(parse(1,'other'),'s','Kingmaker',false));

async function verify(game,session,hash,list){
 const t=await timeline(game,session,'0',hash);
 assert(t.archived);
 assert.deepEqual(t.gaps,[]);
 const rows=t.observations;
 assert.equal(rows.at(-1).kind,'stop');
 assert(rows.some(x=>x.kind==='load_end'));
 assert(rows.some(x=>x.kind==='gap'&&x.value==='loading'));
 const km=game==='KM';
 assert.equal(t.lab,km);
 const answer=km?'884e35b725dcce947abf0874b6489cbe':'7cdc65d66f8eea045a6021406739f10d';
 const hits=rows.filter(x=>x.kind==='choice'&&x.guid===answer);
 assert.equal(hits.length,1);
 const hit=hits[0];
 assert(hit.area&&hit.gameTime&&hit.cue&&hit.dialog&&hit.answer===answer);
 assert(rows.some(x=>x.kind==='attempt'&&x.seq===hit.during&&x.cue===hit.cue));
 const next=await timeline(game,session,String(hit.seq));
 assert.deepEqual(next.observations,rows.slice(hit.seq));
 const checks=t.comparison.checks;
 assert(checks.some(x=>x.guid===answer&&x.matches));
 if(km){
  assert(rows.some(x=>x.kind==='gap'&&x.value==='transport_lost'));
  assert.deepEqual(hit.lists,[list]);
  const stats=checks.filter(x=>x.group==='flags'&&x.observed===-1);
  assert.deepEqual(stats.map(x=>x.initial).sort((a,b)=>a-b),[1,21,60]);
  assert(stats.every(x=>x.matches&&rows.some(y=>y.seq===x.seq&&y.during===hit.during)));
 }else{
  assert.deepEqual(hit.lists,['eb4323ddeed5ede4095f7edf0181313e']);
  assert(checks.some(x=>x.group==='flags'&&x.initial===1&&x.observed===0&&x.matches));
  for(const guid of ['d6a90c0f6536331498cafa1f3195d886','6a3fdd0758fe78d4aa2c3b26d7614fbc']){
   assert(rows.some(x=>x.guid===guid&&x.during===hit.during&&x.value==='CompletionInProgress'),guid);
   assert(checks.some(x=>x.guid===guid&&x.initial==='Playing'&&x.observed==='Completed'&&x.matches),guid);
  }
 }
 return hit.cue;
}
async function main([game,hash,first,second]){
 if(game==='KM'){
  const a=await verify(game,first,hash,'15148135ec1d38e4bb5343407fb199e7');
  const b=await verify(game,second,hash,'b0e974f5d5aa13a469162e3aa75a82e7');
  assert.notEqual(a,b);
 }else if(game==='WOTR')await verify(game,first,hash);
 else assert(!game);
 console.log('PASS timeline gaps, session identity, resume',game||'synthetic');
}
main(process.argv.slice(2)).catch(e=>{console.error(e);process.exitCode=1});
