// Local acceptance against the archived Bridge run and the two copy catalogues.
const fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict');
const save=require('../src/Metadata/save.js');
const root=path.resolve(__dirname,'../artifacts');
function file(game,hash){
 const dir=game==='KM'?'kingmaker/saves':'saves';
 return new File([fs.readFileSync(path.join(root,dir,hash+'.zks'))],hash+'.zks');
}
async function main(){
 const reports=fs.readdirSync(path.join(root,'story')).filter(x=>x.startsWith('live-'))
  .map(x=>path.join(root,'story',x,'report.json')).filter(x=>fs.existsSync(x));
 const run=reports.map(x=>JSON.parse(fs.readFileSync(x,'utf8').replace(/^\uFEFF/,'')))
  .find(x=>x.status==='passed' && x.targetAnswerGuid==='110f4150cd4aeba469b20663a386d581');
 assert(run,'Требуется принятый прогон Bridge по Арушалай');
 const page=fs.readFileSync(path.join(root,'companions/WOTR/Arueshalae.html'),'utf8');
 const data=JSON.parse(page.split('const data=')[1].split(/;\r?\n/)[0]);
 const group=data.records[run.targetAnswerGuid].logic.ShowConditions;
 const a=await save.read(file('WOTR',run.positiveSaveId),'WOTR');
 const b=await save.read(file('WOTR',run.negativeSaveId1),'WOTR');
 for(const [state,observed] of [[a,run.positiveColdAnswers],[b,run.negativeColdAnswers]]){
  assert.equal(save.test(group,state).yes,observed.includes(run.targetAnswerGuid));
 }
 const delta=save.compare(a,b);
 assert(delta.some(x=>x.key==='flags'&&x.before===1&&x.after===0));
 assert(delta.some(x=>x.id===data.progress.active&&x.before==='Playing'&&x.after==='Completed'));
 for(const step of data.guide)for(const [stop,fix] of Object.entries(step.alternatives||{})){
  assert(b.answers[stop]&&!a.answers[stop]&&a.answers[fix]&&!b.answers[fix]);
 }
 const km=fs.readdirSync(path.join(root,'kingmaker/saves')).find(x=>x.endsWith('.zks')).slice(0,-4);
 const k=await save.read(file('KM',km),'KM');
 assert(Object.keys(k.quests).length && Object.keys(k.objectives).length);
 assert(Object.keys(a.quests).length && Object.keys(a.objectives).length);
 const flag=Object.keys(k.flags)[0],value=k.flags[flag];
 const test={$type:'Conditions.FlagInRange, Assembly-CSharp',Flag:'Blueprint:'+flag+':Test',MinValue:value,MaxValue:value};
 assert.equal(save.test(test,k).yes,true);
 assert.equal(save.test({...test,Not:true},k).yes,false);
 const unknown={$type:'Conditions.AnswerSelected, Assembly-CSharp',CurrentDialog:true,Not:true};
 assert.equal(save.test(unknown,k).yes,null);
 assert.equal(save.test({Operation:'Or',Conditions:[unknown,test]},k).yes,true);
 assert.equal(save.test({Operation:'And',Conditions:[unknown,test]},k).yes,null);
 assert.throws(()=>save.compare(a,k));
 assert.throws(()=>save.compare(a,{...a,version:99}));
 await assert.rejects(save.read(file('KM',km),'WOTR'));
 await assert.rejects(save.read(new File(['bad'],'bad.zks')));
 const copy=file('WOTR',run.positiveSaveId);
 await assert.rejects(save.read(new File([copy],run.negativeSaveId1+'.zks')));
 const broken=new Uint8Array(await copy.arrayBuffer());
 const start=Buffer.from(broken.buffer).indexOf('player.json');
 assert(start>=30);
 const extra=new DataView(broken.buffer).getUint16(start-2,true);
 broken[start+11+extra+200]^=32;
 await assert.rejects(save.read(new File([broken],'broken.zks')));
 console.log('PASS',run.gameVersion,run.runId,'Bridge answer, flags, both games, conditions and bad inputs');
}
main().catch(e=>{console.error(e);process.exitCode=1});
