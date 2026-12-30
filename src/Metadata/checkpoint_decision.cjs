// Read the same offline dossier and snapshots as the browser, without executing generated HTML.
const fs=require('node:fs'),path=require('node:path'),save=require('./save.js');
async function main(game,token,bad,current,folder){
 if(!['KM','WOTR'].includes(game)||!/^[A-Za-z0-9_]+$/.test(token)||!/^[0-9a-f]{32}$/.test(bad)||
   !/^[0-9a-f]{64}$/i.test(current))throw Error('Invalid game, dossier, answer GUID or current SHA-256');
 const page=path.resolve(__dirname,'../../artifacts/companions',game,token+'.html');
 if(!fs.existsSync(page))throw Error('Generate the dossier with companion.py first');
 const data=JSON.parse(fs.readFileSync(page,'utf8').split('const data=')[1].split(/;\r?\n/)[0]);
 const matches=save.branches(data).filter(p=>p.bad===bad);
 if(matches.length>1)throw Error('Ambiguous answer. Open the dossier and select a specific scene.');
 const [pair]=matches;
 if(data.game!==game||data.token!==token||!pair)throw Error('Unknown dossier or choice');
 const names=fs.readdirSync(folder).filter(name=>/^[0-9a-f]{64}\.zks$/i.test(name)).sort();
 async function read(name){
  const filename=path.join(folder,name),stat=fs.lstatSync(filename);
  if(!stat.isFile()||stat.size>256*1048576)throw Error('Not a regular copy or too large');
  return save.read(new File([fs.readFileSync(filename)],name),game);
 }
 const source=names.find(n=>n.slice(0,64).toUpperCase()===current.toUpperCase());
 if(!source)throw Error('Current copy not found');
 const state=await read(source),rows=[];
 for(const name of names){
  if(name===source)continue;
  try{
   const s=await read(name);
   rows.push({hash:s.hash,gameTime:s.gameTime,chapter:s.chapter,area:s.area,
    ...save.decision(pair,data.records,state,s,data.progress)});
  }catch(e){rows.push({hash:name.slice(0,64),candidate:false,reason:e.code||e.message})}
 }
 const result=save.rank(rows);
 console.log(JSON.stringify({game,token,bad,current,gameTime:state.gameTime,...result},null,2));
 if(!result.nearest.length)process.exitCode=1;
}
main(...process.argv.slice(2)).catch(e=>{console.error(e.message);process.exitCode=2});
