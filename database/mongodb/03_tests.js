const check=require("assert").strict;
const activity=db.player_activity;
const draft={_id:new ObjectId(),player_id:1,event_type:"DRAFT",occurred_at:new Date(),metadata:{draft:true}};
check(activity.insertOne(draft).acknowledged);
try {
 check.equal(activity.findOne({_id:draft._id}).event_type,"DRAFT");
 check.equal(activity.updateOne({_id:draft._id},{$set:{event_type:"EDITED"}}).modifiedCount,1);
 check.equal(activity.findOne({_id:draft._id}).event_type,"EDITED");
 let codes=[];
 try {activity.updateOne({_id:draft._id},{$set:{player_id:-1}})} catch(e){codes.push(e.code)}
 try {activity.insertOne(draft)} catch(e){codes.push(e.code)}
 check.deepEqual(codes,[121,11000]);
 print(EJSON.stringify({negativePlayer:codes[0],duplicateId:codes[1]}));
} finally {
 check.equal(activity.deleteOne({_id:draft._id,"metadata.draft":true}).deletedCount,1);
}
check.equal(activity.findOne({_id:draft._id}),null);
print(EJSON.stringify({draftCrud:"passed"}));
for (const name of ["match_telemetry","dispute_evidence","player_activity",
                    "registration_snapshots","tournament_snapshots"]) {
 const collection=db.getCollection(name);
 const invalid={_id:new ObjectId(),draft:true};
 let code;
 try {
  collection.insertOne(invalid);
 } catch (error) {
  code=error.code;
 } finally {
  if (!code) collection.deleteOne(invalid);
 }
 check.equal(code,121,name+" should reject missing required fields");
 print(EJSON.stringify({collection:name,missingFields:code,count:collection.countDocuments()}));
}
const filter={"players.player_id":1};
for (const hint of [{"players.player_id":1,recorded_at:-1},{$natural:1}]) {
 const plan=db.match_telemetry.find(filter).hint(hint).explain("executionStats");
 print(EJSON.stringify({filter,hint,plan}));
}
