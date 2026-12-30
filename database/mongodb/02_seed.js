// Synthetic observations for actual seed keys. Snapshots only come from migrate.py.
const gamesToSeed = [], casesToSeed = [], activityToSeed = [];
for(let e=1;e<=54;e++){
 const base=(e-1)%18, solo=e%2===0;
 const recorded_at=new Date(Date.UTC(2024,0,10+7*e,0,40));
 const players=[];
 for(let j=0;j<2;j++){
   const t=(base+j)%18;
   if(solo) players.push({player_id:t+1,character:j?"Raven":"King",rounds_won:j?1:3});
   else for(let k=1;k<=5;k++) players.push({player_id:t*5+k,agent:["Sage","Sova","Omen","Jett","Cypher"][k-1],kills:(k*e+j)%20,deaths:(k+e+j)%12,assists:k});
 }
 gamesToSeed.push({_id:"game-"+e,match_id:e*10+1,game_no:1,result_revision:1,title:solo?"Tekken 8":"Valorant",map:solo?"Arena":e%3?"Ascent":"Bind",source:"fixture",players,recorded_at});
 const secondCaptain=players[solo ? 1 : 5].player_id;
 casesToSeed.push({_id:"case-"+e,dispute_id:e,uploader_id:secondCaptain,evidence_type:e%3?"image":"clip",file_ref:"demo-only/"+e,checksum:"synthetic-"+e,uploaded_at:new Date(+recorded_at+6*60000)});
 activityToSeed.push({_id:"activity-"+e,player_id:players[0].player_id,event_type:"GAME_PLAYED",occurred_at:recorded_at,metadata:{match_id:e*10+1}});
}
const fixtures = {
 match_telemetry: gamesToSeed,
 dispute_evidence: casesToSeed,
 player_activity: activityToSeed
};
for (const [name, documents] of Object.entries(fixtures)) {
 const operations = documents.map(doc => ({
  updateOne: {filter: {_id:doc._id}, update: {$setOnInsert:doc}, upsert:true}
 }));
 const result = db.getCollection(name).bulkWrite(operations);
 print(EJSON.stringify({name, inserted:result.upsertedCount, existing:result.matchedCount}));
}
