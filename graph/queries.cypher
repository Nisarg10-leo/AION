// PROFILE-ready repository-scoped projection queries
PROFILE MATCH (s:AIONEntity {repository_id:$repository_id,kind:'Service'})-[:AION_REL {kind:'USES'}]->(p:AIONEntity {repository_id:$repository_id,kind:'Package'}) RETURN s.name,p.name;
PROFILE MATCH (p:AIONEntity {repository_id:$repository_id,kind:'Package'})-[:AION_REL {kind:'HAS_VULNERABILITY'}]->(v:AIONEntity {repository_id:$repository_id,kind:'Vulnerability'}) RETURN p.name,p.version,v.name;
PROFILE MATCH (a:AIONEntity {repository_id:$repository_id,kind:'Service'})-[:AION_REL {kind:'CAN_REACH'}]->(b:AIONEntity {repository_id:$repository_id}) RETURN a.name,b.name,b.kind;
