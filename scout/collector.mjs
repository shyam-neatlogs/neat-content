// Run on a network-enabled laptop. No Slack configuration or browser credentials.
import {DatabaseSync} from 'node:sqlite';
import {mkdirSync,writeFileSync,renameSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {rank} from './score.ts';
import {hnSource} from './sources/hn.ts';

export async function collect(db, keywords, now, fetcher=fetch) {
  db.exec('CREATE TABLE IF NOT EXISTS history(id TEXT PRIMARY KEY, created INTEGER, item TEXT)');
  const day=86400000;
  const items=await hnSource(fetcher).fetch({keywords,since:new Date(now.getTime()-2*day)});
  const fresh=items.filter(i=>/^hn:[0-9]{1,20}$/.test(i.id) && typeof i.text==='string' &&
    i.text.length>=6 && i.text.length<=300 && Number.isFinite(i.metrics.score) &&
    Date.parse(i.createdAt)<=now.getTime() && Date.parse(i.createdAt)>now.getTime()-2*day);
  db.prepare('DELETE FROM history WHERE created < ?').run(now.getTime()-7*day);
  const previous=db.prepare('SELECT item FROM history').all().map(r=>JSON.parse(r.item));
  const ranked=rank(fresh,previous,now);
  const save=db.prepare('INSERT OR REPLACE INTO history VALUES(?,?,?)');
  for(const i of fresh) save.run(i.id,Date.parse(i.createdAt),JSON.stringify({...i,seenAt:now.toISOString()}));
  return ranked.slice(0,100).map(({item,heat})=>({
    id:item.id, title:item.text, created:Math.floor(Date.parse(item.createdAt)/1000),
    heat:Math.round(heat*100)/100
  }));
}

if (process.argv[1] && import.meta.url===pathToFileURL(resolve(process.argv[1])).href) {
  const keywords=process.argv.slice(2);
  if (!keywords.length || keywords.length>8) throw Error('Supply 1 to 8 public search terms');
  const dir=resolve(import.meta.dirname,'../data/scout');
  mkdirSync(dir,{recursive:true,mode:0o700});
  const db=new DatabaseSync(resolve(dir,'history.sqlite'));
  try {
    const result=await collect(db,keywords,new Date(),async (url,opts)=>{
      const res=await fetch(url,opts);
      if (!res.ok) throw Error('HN status '+res.status);
      return res;
    });
    const file=resolve(dir,'candidates.json');
    writeFileSync(file+'.tmp',JSON.stringify(result,null,2),{mode:0o600});
    renameSync(file+'.tmp',file);
    console.log(result.length+' ranked stories for local review in '+file);
  } finally { db.close(); }
}
