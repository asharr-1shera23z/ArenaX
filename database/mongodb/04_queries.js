// Edit only this parameter object for the demonstration.
const p={match:11,game:1,player:1,title:"Valorant",map:"Ascent",dispute:1,from:new Date("2024-01-01"),until:new Date("2026-01-01"),source:"fixture",limit:10};
const games=db.match_telemetry;
const valorant=[{$match:{title:"Valorant"}},{$unwind:"$players"}];
const queries={
 Q49:()=>games.find({match_id:p.match,game_no:p.game}).sort({result_revision:-1}),
 Q50:()=>games.find({"players.player_id":p.player},{match_id:1,game_no:1,title:1,players:{$elemMatch:{player_id:p.player}}}).sort({recorded_at:-1}).limit(p.limit),
 Q51:()=>games.find({title:p.title,map:p.map},{match_id:1,map:1,recorded_at:1}).sort({recorded_at:-1}).limit(p.limit),
 Q52:()=>db.dispute_evidence.find({dispute_id:p.dispute},{file_ref:0}).sort({uploaded_at:1}),
 Q53:()=>db.player_activity.find({player_id:p.player,occurred_at:{$gte:p.from,$lt:p.until}},{event_type:1,occurred_at:1}).sort({occurred_at:-1}).limit(p.limit),
 Q54:()=>games.find({source:p.source},{players:0}).sort({recorded_at:-1}).limit(p.limit),
 Q55:()=>games.aggregate([...valorant,{$group:{_id:"$players.player_id",kills:{$sum:"$players.kills"}}},{$sort:{kills:-1,_id:1}}]),
 Q56:()=>games.aggregate([...valorant,{$group:{_id:"$players.player_id",k:{$sum:"$players.kills"},d:{$sum:"$players.deaths"}}},{$project:{kd:{$cond:[{$eq:["$d",0]},null,{$divide:["$k","$d"]}]}}}]),
 Q57:()=>games.aggregate([...valorant,{$group:{_id:"$players.player_id",mean:{$avg:"$players.assists"}}}]),
 Q58:()=>games.aggregate([{$group:{_id:{title:"$title",map:"$map"},games:{$sum:1}}},{$sort:{games:-1}}]),
 Q59:()=>games.aggregate([{$match:{title:"Tekken 8"}},{$unwind:"$players"},{$group:{_id:{player:"$players.player_id",character:"$players.character"},rounds:{$sum:"$players.rounds_won"}}}]),
 Q60:()=>db.dispute_evidence.aggregate([{$group:{_id:{dispute:"$dispute_id",kind:"$evidence_type"},files:{$sum:1}}}])
};
for (const [query,run] of Object.entries(queries)) {
 const start = process.hrtime.bigint();
 const rows = run().toArray();
 const elapsedMs = Number(process.hrtime.bigint() - start) / 1e6;
 print(EJSON.stringify({query,parameters:p,elapsedMs,count:rows.length,rows}));
}
