// Derive the lab input from the same static dossier used by the player, never from its scripts.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'../artifacts');
const save=require('../src/Metadata/save.js');
const groups={
 KM1:'Valerie:deadc5 Tristian:1dd521 Octavia:0d1e17 Kalikke:f8f36c Kanerah:852ca7 Nyrissa:5abfa0',
 KM2:'Valerie:2703a8 Tristian:d8f999 Octavia:c023b0 Kalikke:97be26 Nyrissa:307cfc',
 KM3:'Octavia:82a085 Kalikke:0dc32f Nyrissa:d58287',
 KM4:'Octavia:4b0dbd',
 DLC1:'MaegarVarn:097ce9',
 DLC2:'MaegarVarn:3af16e',
 DLC3:'MaegarVarn:ef3ad5',
 W1:'Arueshalae:2acade Daeran:f9f87a Galfrey:4ace2f Ulbrig:67d848 Lann:e09be0',
 W2:'Camelia:c2b7a4 SosielVaenic:00c031 Wenduag:77a57c',
 W3:'Daeran:4fe717 Galfrey:3783ce Ulbrig:f116c7 Lann:716fef',
 W4:'Camelia:6fa4a3 SosielVaenic:0cedf0 Wenduag:854833',
 W5:'Arueshalae:9e4781 Daeran:ac94a9 Galfrey:c33e94 Camelia:f34f96 Lann:3fc022 SosielVaenic:3e4d6e Wenduag:6faa38',
 W6:'Arueshalae:855a1f Daeran:ebb75b Galfrey:253572 Camelia:78bbb4 Lann:2fa0b4 SosielVaenic:a57f33 Wenduag:1ebfe7',
 W7:'Arueshalae:1de496 Daeran:f01268 Galfrey:951bcb Camelia:57e1f8 Lann:514460 SosielVaenic:513c40 Wenduag:03f481',
 W8:'Arueshalae:fd5df8 Daeran:c662e9 Galfrey:72f9dd Camelia:340a7d Lann:65c05f SosielVaenic:d45268 Wenduag:45eb1b',
 W9:'Arueshalae:f78d89 Galfrey:2773f1 Camelia:63ce13 Lann:d47023 SosielVaenic:da3dbd Wenduag:b8f568',
 W10:'Arueshalae:4898d3 Galfrey:eb85ef Camelia:2ced3f Lann:93f9cb SosielVaenic:489398 Wenduag:e84b74',
 W11:'Arueshalae:aad84a Galfrey:68913d Camelia:023c82 Lann:3378b0 SosielVaenic:d89e4e Wenduag:d64116',
 W12:'Arueshalae:8bfa8e Galfrey:861d0e Camelia:9235b5 Lann:ba42da SosielVaenic:2cd9e8 Wenduag:7ac25b',
 W13:'Arueshalae:39c78b Camelia:ddcbc4 Lann:3f4827 SosielVaenic:3077eb Wenduag:0e6aa5',
 W14:'Arueshalae:3dadfd Camelia:6e5c53 Lann:f4b834 SosielVaenic:b7fab9',
 W15:'Arueshalae:90ef4c Camelia:60dac2 SosielVaenic:c1c0ff',
 W16:'Arueshalae:86c0dd Camelia:e08bc3 SosielVaenic:c13b6a',
 W17:'Arueshalae:9e4781:first Camelia:af71b1',
 W18:'Arueshalae:855a1f:first Camelia:9b271d',
 W19:'Arueshalae:f78d89:first',
 W20:'Arueshalae:aad84a:first',
 W21:'Arueshalae:90ef4c:first'
};
function dossier(game,token){
 const file=path.join(root,'companions',game,token+'.html');
 const page=fs.readFileSync(file,'utf8');
 const data=JSON.parse(page.split('const data=')[1].split(/;\r?\n/)[0]);
 assert(data.game===game&&data.token===token);
 return data;
}
function ancestor(r,id,kind){
 const seen=new Set();
 let layer=[id];
 while(layer.length){
  const found=layer.find(i=>r[i].kind===kind);
  if(found)return found;
  layer.forEach(i=>seen.add(i));
  layer=[...new Set(layer.flatMap(i=>r[i].before||[]).filter(i=>r[i]&&!seen.has(i)))].sort();
 }
 throw Error('No '+kind+' for '+id);
}
function plan(batch){
 assert(Object.hasOwn(groups,batch),'Unknown batch');
 const game=batch.startsWith('W')?'WOTR':'KM',read=t=>dossier(game,t);
 const cases=groups[batch].split(' ').map(key=>{
  const [token,short,stage]=key.split(':');
  const {records:r,progress:m,decisions}=read(token);
  const pairs=decisions.filter(p=>p.bad.startsWith(short));
  assert.equal(pairs.length,1,key);
  const {bad,good,warningCue,stopCue}=pairs[0];
  const first=stage==='first';
  if(first)assert(warningCue&&m.warning,key);
  const parents=r[bad].before.filter(id=>r[good].before.includes(id)&&['AnswersList','Cue'].includes(r[id].kind));
  assert.equal(parents.length,1,key);
  const parent=parents[0],cue=ancestor(r,parent,'Cue'),dialog=ancestor(r,cue,'Dialog');
  const next=id=>(r[id].after||[]).filter(i=>r[i]?.kind==='Cue');
  const common=token==='Octavia'&&short!=='82a085';
  const markers=[m],routes=[token];
  if(common){
   const other=read('Regongar');
   assert(other.decisions.some(p=>p.bad===bad&&p.good===good));
   markers.push(other.progress);routes.push('Regongar');
  }
  const seed=game==='KM'?markers.map(x=>x.counterId):[m.start];
  if(short==='4b0dbd'){
   const rival=read('Tristian').progress;
   seed.push(rival.counterId);
   markers.push(rival);
  }
  const atStart=['f116c7','854833','ac94a9','ebb75b'].includes(short);
  if(game==='WOTR'&&!atStart)seed.push(m.active);
  const close=game==='WOTR'&&(r[stopCue||bad].links||[]).find(([id,rel,path,op])=>
   rel==='action'&&op==='CompleteEtude'&&[m.start,m.active].includes(id)&&
   /^\$\.Data\.On(Select|Show|Stop)\.Actions\[\d+\]\.\w+$/.test(path))?.[0];
  const on=game==='KM'?markers.flatMap(x=>[x.counter,x.min,x.max]):[m.start,m.active];
  if(warningCue){
   on.push(m.warning);
   if(!first)seed.push(m.warning);
  }
  if(game==='WOTR'){
   for(const i of [bad,good,...next(bad),...next(good)]){
    for(const [dst,rel,,op] of r[i].links||[]){
     if(rel==='action'&&['CompleteEtude','StartEtude'].includes(op)&&!on.includes(dst))on.push(dst);
    }
   }
  }
  for(const id of [dialog,cue,parent,bad,good,...seed,...on])assert.match(id,/^[0-9a-f]{32}$/);
  return {key,routes,dialog,cue,parent,bad,good,seed,on,first,warningCue,stopCue,close,atStart,badCues:next(bad),goodCues:next(good)};
 });
 return {game,batch,campaign:batch.startsWith('DLC')?'Varnhold':'None',cases};
}
function checkCoverage(){
 const expected=new Set(),actual=new Set();
 for(const f of ['KM','WOTR1','WOTR2']){
  const routes=JSON.parse(fs.readFileSync(path.resolve(__dirname,'../src/Metadata/decisions_'+f+'.json'),'utf8'));
  for(const [token,pairs] of Object.entries(routes))for(const p of pairs){
   if(token==='Kanerah'&&/^(884e35|b06473|300a2b)/.test(p.bad))continue; // KingmakerStory.ps1
   expected.add(token+':'+p.bad);
   if(p.warningCue)expected.add(token+':'+p.bad+':first');
  }
 }
 for(const id of Object.keys(groups))for(const row of plan(id).cases){
  for(const t of row.routes){
   const key=t+':'+row.bad+(row.first?':first':'');
   assert(!actual.has(key));actual.add(key);
  }
 }
 assert.deepEqual(actual,expected);
 console.log('PASS lab cases',actual.size,'plus three natural Kanerah pairs');
}
const {timeline}=require('../src/Metadata/timeline.cjs');
const read=file=>JSON.parse(fs.readFileSync(file,'utf8').replace(/^\uFEFF/,''));
const array=x=>Array.isArray(x)?x:[x];
// Values from the selected answer and the first reply, starting from 50 / 1 / 100.
const positive={
 'Valerie:2703a8':[55,1,100],'Tristian:1dd521':[75,70,100],'Octavia:82a085':[55,1,100],
 'Octavia:c023b0':[30,30,59],'Kalikke:97be26':[100,100,100],'Kanerah:852ca7':[100,100,100],
 'Nyrissa:d58287':[60,1,90],'MaegarVarn:3af16e':[90,90,100],'MaegarVarn:ef3ad5':[60,1,100]
};
function verifyValues(test,row,side,state){
 const before=row.before.values,after=row.after.values;
 for(const id of test.on){
  const stored=state.game==='KM'?state.flags[id]:state.etudes[id]||'NotStarted';
  // EtudesSystem.EtudeIsCompleted combines both states. The archive retains the distinction.
  const observed=stored==='PreCompleted'?'Completed':stored==='PreStarted'?'Started':stored;
  assert.equal(after[id],observed,test.key+' '+id+' '+after[id]+' vs saved '+stored);
 }
 if(state.game==='KM'){
  for(let i=0;i<test.on.length;i+=3){
   const ids=test.on.slice(i,i+3),v=ids.map(k=>after[k]);
   assert.deepEqual(ids.map(k=>before[k]),[50,1,100],test.key);
   const lock=side==='bad'&&test.key!=='Valerie:2703a8'&&!(test.key==='Octavia:4b0dbd'&&i===6);
   assert.deepEqual(v,lock?[-1,-1,-1]:positive[test.key]||[50,1,100],test.key+' '+i/3);
  }
 }else{
  const [start,active]=test.on;
  const closed=s=>['Completed','PreCompleted'].includes(s);
  const stage=test.close||start;
  if(test.warningCue){
   const mark=test.on[2];
   assert.equal(before[mark],test.first?'NotStarted':'Playing',test.key+' warning before');
   if(test.first||side==='good')assert.equal(after[mark],test.first&&side==='good'?'NotStarted':'Playing',test.key+' warning after');
   if(side==='bad')assert.equal(row.reply,test.first?test.warningCue:test.stopCue,test.key+' risk path');
  }
  if(!test.first&&!/^W[34]$/.test(state.batch)){
   if(test.atStart)assert.equal(before[stage],'NotStarted',test.key+' already started');
   else assert(['Playing','Started'].includes(before[stage]),'Not open before '+test.key);
   if(side==='good')assert(['Playing','Started'].includes(after[stage]),'Not open after '+test.key);
   assert.equal(closed(after[stage]),side==='bad','Wrong stage after '+test.key);
  }else{
   // These are content forks, not necessarily breakups. Two of them activate the romance.
   assert(['Playing','Started'].includes(before[start])&&['Playing','Started'].includes(after[start]),test.key+' route');
  }
  if(test.key==='Arueshalae:2acade'){
   assert.equal(before[test.on[2]],'NotStarted');
   assert.equal(['Playing','Started','Completed'].includes(after[test.on[2]]),side==='bad',test.key+' bark');
  }
  const marker={'Ulbrig:f116c7':active,'Wenduag:854833':active,'Daeran:4fe717':test.on[2],
   'Galfrey:4ace2f':test.on[2],'SosielVaenic:0cedf0':test.on[2],'Lann:716fef':test.on[2]}[test.key];
  if(marker){
   assert.equal(before[marker],'NotStarted',test.key+' marker previously set');
   // A parent completion may pre-complete unstarted children.
   assert.equal(['Started','Playing','Completed'].includes(after[marker]),side==='good',test.key+' marker');
  }
 }
}
async function verify(spec,run){
 assert.match(run,/^[a-f0-9]{32}$/);
 const {game,batch,cases}=spec;
 const home=game==='KM'?path.join(root,'kingmaker'):root,dir=path.join(home,'story','lab-'+run);
 const input=read(path.join(dir,'input.json'));
 assert(input.lab&&input.batch===batch&&input.run===run);
 async function copy(hash){
  assert.match(hash,/^[A-F0-9]{64}$/);
  const name=hash+'.zks',file=path.join(dir,'copies',name);
  assert(fs.lstatSync(file).isFile());
  return save.read(new File([fs.readFileSync(file)],name),game);
 }
 const base=await copy(input.source),sessions=new Set();
 const report={technical:true,batch,source:input.source};
 for(const side of ['bad','good']){
  const live=read(path.join(dir,side+'.json')),cold=read(path.join(dir,side+'-reload.json'));
  const result=live.output||live.outputSaveId,archive=await copy(result);
  assert.notEqual(result,input.source);
  assert.equal(base.gameId,archive.gameId);
  assert.equal(base.campaign,archive.campaign);
  archive.batch=batch;
  const choices=[];
  for(const [session,source,played] of [[live,input.source,true],[cold,result,false]]){
   assert.match(session.key,/^[a-f0-9]{32}$/);
   const folder=path.join(home,'bridge',session.key),info=read(path.join(folder,'run.json'));
   assert(!sessions.has(session.key)&&info.storyLabId===run&&info.saveId===source&&
          info.process===session.pid&&!!info.romanceLab===played,'Mixed session');
   sessions.add(session.key);
   const log=await timeline(game,session.key,'0',played?result:undefined);
   assert(log.archived&&log.lab&&!log.gaps.length,'Unconfirmed archive');
   const rows=log.observations;
   const loaded=rows.find(x=>x.kind==='load_end');
   assert(loaded&&!rows.some(x=>x.kind==='gap'&&(x.seq>loaded.seq||x.value!=='loading')),'Unexpected gap');
   assert.equal(rows.filter(x=>x.kind==='lab').length,played?cases.length:0);
   for(const kind of ['save_start','save_end'])assert.equal(rows.filter(x=>x.kind===kind).length,+played);
   if(!played){
    assert(!rows.some(x=>x.kind==='choice'||x.kind==='lab'));
    continue;
   }
   assert.equal(log.comparison.source.toUpperCase(),input.source);
   assert.equal(log.comparison.reference.toUpperCase(),result);
   const write=rows.find(x=>x.kind==='save_start');
   assert(write.seq>loaded.seq&&rows.find(x=>x.kind==='save_end').seq>write.seq);
   const liveData=array(live.observation||live.observations),coldData=array(cold.observation||cold.observations);
   assert.equal(liveData.length,cases.length);
   assert.equal(coldData.length,cases.length);
   for(const [i,test] of cases.entries()){
    const row=liveData[i],other=coldData[i],pick=test[side];
    assert(row.key===test.key&&row.pick===pick&&row.options.includes(test.bad)&&row.options.includes(test.good),test.key);
    const staged=rows.filter(x=>x.kind==='lab'&&x.guid===test.dialog&&x.value.a===test.bad&&x.value.b===test.good);
    const taken=rows.filter(x=>x.kind==='choice'&&[test.bad,test.good].includes(x.answer));
    assert.equal(staged.length,1,test.key);
    assert.equal(taken.length,1,test.key);
    const selected=taken[0];
    assert(selected.answer===pick&&selected.dialog===test.dialog&&selected.cue===test.cue&&
           selected.seq>staged[0].seq&&selected.seq<write.seq,test.key+' choice');
    assert(staged[0].seq>loaded.seq&&row.before.active===test.dialog);
    assert.equal(staged[0].value.cue,test.cue);
    assert.deepEqual(staged[0].value.skipped,row.fixture.skipped);
    assert.equal(staged[0].value.reset||null,batch==='DLC3'?test.good:null);
    const prior=staged[0].value.prior||[];
    assert.deepEqual(prior,row.fixture.prior||[]);
    for(const id of prior){
     assert(![test.bad,test.good].includes(id)&&!!(archive.cues[id]||archive.answers[id]),test.key+' prerequisite');
    }
    assert.equal(staged[0].value.parent,test.parent);
    assert.deepEqual(staged[0].value.seed,test.seed);
    if(test.parent!==test.cue)assert(selected.lists.includes(test.parent)&&archive.answerLists[test.parent]);
    if(test.stopCue&&!test.first&&side==='bad')assert.equal(row.reply,test.stopCue,test.key);
    if(test[side+'Cues'].length){
     assert(test[side+'Cues'].includes(row.reply)&&archive.cues[row.reply]&&rows.some(x=>
      x.kind==='cue'&&x.guid===row.reply&&x.dialog===test.dialog&&x.seq>selected.seq&&x.seq<write.seq),test.key+' reply');
    }
    assert.deepEqual(row.before.selected,[]);
    for(const snapshot of [row.after,other]){
     assert(!snapshot.active);
     assert.deepEqual(snapshot.selected,[pick]);
     assert.deepEqual(snapshot.values,row.after.values);
    }
    assert(!base.answers[test.bad]&&(!base.answers[test.good]||batch==='DLC3'),'Choice already in base');
    assert(archive.dialogs[test.dialog]&&archive.cues[test.cue]&&archive.answers[pick]&&!archive.answers[test[side==='good'?'bad':'good']]);
    verifyValues(test,row,side,archive);
    choices.push({key:test.key,routes:test.routes,prior,options:row.options,answer:pick,reply:row.reply,before:row.before.values,
     after:row.after.values,excluded:staged[0].value.skipped,reset:staged[0].value.reset||null});
   }
  }
  report[side]={session:live.key,cold:cold.key,result,choices};
 }
 assert.notEqual(report.bad.result,report.good.result);
 for(const [i,test] of cases.entries()){
  const a=report.bad.choices[i],b=report.good.choices[i];
  assert.deepEqual(a.options,b.options,test.key+' alternatives');
  assert.deepEqual(a.before,b.before,test.key+' before');
  assert.deepEqual(a.prior,b.prior,test.key+' prerequisites');
 }
 fs.writeFileSync(path.join(dir,'verified.json'),JSON.stringify(report,null,2));
 console.log('PASS technical comparison',batch,run,cases.map(c=>c.key).join(' '));
}
if(process.argv[3])verify(plan(process.argv[2]),process.argv[3]).catch(e=>{console.error(e);process.exitCode=1});
else if(process.argv[2])console.log(JSON.stringify(plan(process.argv[2])));else checkCoverage();
