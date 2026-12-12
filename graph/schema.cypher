// AION entities are namespaced by repository so refreshes remain isolated.
CREATE CONSTRAINT aion_entity_repo_id IF NOT EXISTS FOR (n:AIONEntity) REQUIRE (n.repository_id,n.id) IS UNIQUE;
CREATE INDEX aion_entity_kind IF NOT EXISTS FOR (n:AIONEntity) ON (n.kind);
CREATE INDEX aion_entity_name IF NOT EXISTS FOR (n:AIONEntity) ON (n.name);
