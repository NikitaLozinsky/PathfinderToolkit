// node timeline.cjs KM|WOTR SESSION [AFTER_SEQ] [REFERENCE_SHA256]
const fs=require('node:fs'), path=require('node:path'), save=require('./save.js');

function readRows(text,session,adapter,archived){
 const rows=[],gaps=[];
 let last=0;
 const lines=text.split('\n'),tail=lines.pop();
 for(const line of lines){
  let row;
  try{row=JSON.parse(line)}catch{gaps.push({after:last,reason:'invalid_row'});continue}
  if(row.session!==session||row.adapter!==adapter||!Number.isSafeInteger(row.seq)||row.seq<=last)
   throw Error('Wrong or non-monotonic timeline');
  if(row.seq!==last+1)gaps.push({after:last,reason:'missing_rows',next:row.seq});
  rows.push(row);last=row.seq;
 }
 if(archived&&(tail||rows.at(-1)?.kind!=='stop'))gaps.push({after:last,reason:'incomplete_session'});
 return {rows,last,gaps};
}
async function timeline(game,session,after='0',reference){
 const adapter=game==='KM'?'Kingmaker':'WotR';
 if(!['KM','WOTR'].includes(game)||!/^[a-f0-9]{32}$/.test(session)||!/^\d+$/.test(after))
  throw Error('Expected KM or WOTR, session and optional last sequence number');
 const home=path.resolve(__dirname,'../../artifacts',game==='KM'?'kingmaker':'');
 const folder=path.join(home,'bridge',session);
 function read(file,limit){
  const info=fs.lstatSync(file);
  if(!info.isFile()||info.size>limit*1048576)throw Error('Unexpected file type or size');
  return fs.readFileSync(file);
 }
 const archived=fs.existsSync(path.join(folder,'run.json'));
 const run=JSON.parse(read(path.join(archived?folder:path.dirname(folder),'run.json'),1).toString().replace(/^\uFEFF/,''));
 if(run.key!==session||run.adapter!==adapter||!run.saveId)throw Error('Unknown isolated session');
 const file=archived?path.join(folder,'timeline.jsonl'):path.join(process.env.LOCALAPPDATA,'PathfinderToolkit',adapter,session+'.timeline.jsonl');
 const {rows,last,gaps}=readRows(read(file,64).toString(),session,adapter,archived);
 if(+after>last)throw Error('Cursor exceeds the last event');
 if(run.storyLabId && !/^[a-f0-9]{32}$/.test(run.storyLabId))throw Error('Invalid lab ID');
 const lab=!!run.storyLabId||run.drive==='lab'||rows.some(r=>r.kind==='lab');
 const result={session,adapter,archived,lab,storyLabId:run.storyLabId,last,gaps,observations:rows.filter(x=>x.seq>+after)};
 if(reference){
  async function copy(hash){
   if(!/^[a-f0-9]{64}$/i.test(hash))throw Error('Expected a save SHA-256');
   const name=hash.toUpperCase()+'.zks';
   const derived=run.storyLabId&&path.join(home,'story','lab-'+run.storyLabId,'copies',name);
   const source=derived&&fs.existsSync(derived)?derived:path.join(home,'saves',name);
   return save.read(new File([read(source,256)],name),game);
  }
  const before=await copy(run.saveId),end=await copy(reference);
  if(!before.gameId||before.gameId!==end.gameId||before.campaign!==end.campaign)throw Error('Unrelated save');
  const keys={choice:'answers',flag:'flags',unlock:'flags',lock:'flags',etude:'etudes',quest:'quests',objective:'objectives'};
  const checks=new Map();
  for(const {kind,guid,value,seq} of rows){
   const group=keys[kind];
   if(!group||!guid||value==='Visible')continue;
   const observed=kind==='choice'?true:kind==='lock'?null:value;
   const actual=end[group]?.[guid]??null;
   const matches=!end[group]?null:kind==='unlock'?actual!==null:observed===actual;
   checks.set(group+guid,{group,guid,seq,observed,initial:before[group]?.[guid]??null,actual,matches});
  }
  result.comparison={source:before.hash,reference:end.hash,lineage:'unknown',checks:[...checks.values()]};
 }
 return result;
}
module.exports={readRows,timeline};
if(require.main===module)timeline(...process.argv.slice(2)).then(r=>console.log(JSON.stringify(r,null,2)))
 .catch(e=>{console.error(e.message);process.exitCode=1});
