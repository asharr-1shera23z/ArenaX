const check=require("assert").strict;
const activity=db.player_activity;
const draft={_id:new ObjectId(),player_id:1,event_type:"DRAFT",occurred_at:new Date(),metadata:{draft:true}};
check(activity.insertOne(draft).acknowledged);
try {
 check.equal(activity.findOne({_id:draft._id}).event_type,"DRAFT");
 check.equal(activity.updateOne({_id:draft._id},{$set:{event_type:"EDITED"}}).modifiedCount,1);
 let codes=[];
 try {activity.updateOne({_id:draft._id},{$set:{player_id:-1}})} catch(e){codes.push(e.code)}
 try {activity.insertOne(draft)} catch(e){codes.push(e.code)}
 try {db.match_telemetry.insertOne({players:[]})} catch(e){codes.push(e.code)}
 check.deepEqual(codes,[121,11000,121]);
} finally {
 check.equal(activity.deleteOne({_id:draft._id,"metadata.draft":true}).deletedCount,1);
}
printjson(db.match_telemetry.find({"players.player_id":1}).hint({"players.player_id":1,recorded_at:-1}).explain("executionStats"));
