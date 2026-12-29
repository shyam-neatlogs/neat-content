import {test} from 'node:test';
import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import {collect} from './collector.mjs';

test('uses the Scout HN adapter, deduplication and prior history only', async () => {
  const db = new DatabaseSync(':memory:');
  const now = new Date('2026-12-29T06:00:00Z');
  const hits = Array.from({length:21}, (_,i)=>({
    objectID:String(i+1),title:'Agent reliability',author:'any',points: i===0 ? 45 : 10,
    created_at:'2026-12-29T05:00:00Z',num_comments:2
  }));
  const fetcher=async url => {
    assert.equal(new URL(url).host,'hn.algolia.com');
    return {ok:true,json:async()=>({hits})};
  };
  const first=await collect(db,['agents','reliability'],now,fetcher);
  assert.equal(first.length,1);
  assert.equal(first[0].heat,9);
  assert.equal(first[0].id,'hn:1');
  assert.equal(db.prepare('select count(*) as n from history').get().n,21);
  const later=await collect(db,['agents'],now,fetcher);
  assert.equal(later[0].heat,4.5);
  assert.deepEqual(Object.keys(later[0]).sort(),['created','heat','id','title']);
  hits[0].points=29;
  assert.deepEqual(await collect(db,['agents'],now,fetcher),[]);
  db.close();
});
