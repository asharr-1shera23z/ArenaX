// mongosh. Connect to a dedicated database first.
if (["admin","local","config","test"].includes(db.getName())) throw Error("Select ArenaX database");
const id = {bsonType:["int","long"],minimum:1}, count={bsonType:["int","long"],minimum:0};
const str={bsonType:"string",minLength:1}, date={bsonType:"date"};
const object=(properties,required=Object.keys(properties))=>({bsonType:"object",properties,required});
const stats=object({player_id:id,kills:count,deaths:count,assists:count,agent:str,character:str,rounds_won:count},["player_id"]);
const schemas={
 match_telemetry:object({match_id:id,game_no:id,result_revision:id,title:str,map:str,source:str,recorded_at:date,players:{bsonType:"array",minItems:1,items:stats}}),
 dispute_evidence:object({dispute_id:id,uploader_id:id,evidence_type:str,file_ref:str,checksum:str,uploaded_at:date}),
 player_activity:object({player_id:id,event_type:str,occurred_at:date,metadata:{bsonType:"object"}}),
 tournament_snapshots:object({version:str,tournament_id:id,name:str,status:str,capacity:id,title_id:id}),
 registration_snapshots:object({version:str,registration_id:id,tournament_id:id,competitor_id:id,status:str,fee_paisa:count,gross_paisa:count,players:{bsonType:"array",items:id,uniqueItems:true}})
};
for (const [name,schema] of Object.entries(schemas)) {
 const validator={$jsonSchema:schema};
 const existing=db.getCollectionInfos({name})[0];
 if(!existing) db.createCollection(name,{validator});
 else if(JSON.stringify(existing.options.validator)!==JSON.stringify(validator)
         || (existing.options.validationAction ?? "error") !== "error"
         || (existing.options.validationLevel ?? "strict") !== "strict")
   throw Error("Review existing validator before migration: "+name);
}
db.match_telemetry.createIndex({match_id:1,game_no:1,result_revision:1},{unique:true});
db.match_telemetry.createIndex({"players.player_id":1,recorded_at:-1});
db.match_telemetry.createIndex({title:1,map:1});
db.dispute_evidence.createIndex({dispute_id:1,checksum:1},{unique:true});
db.player_activity.createIndex({player_id:1,occurred_at:-1});
db.tournament_snapshots.createIndex({version:1,tournament_id:1},{unique:true});
db.registration_snapshots.createIndex({version:1,registration_id:1},{unique:true});
db.registration_snapshots.createIndex({version:1,tournament_id:1,status:1});
for (const name of Object.keys(schemas)) {
 const collection=db.getCollection(name);
 const options=db.getCollectionInfos({name})[0].options;
 print(EJSON.stringify({name,options,indexes:collection.getIndexes()}));
}
