-- Shared review cards; existing item/event/receipt rows remain intact.
ALTER TABLE aether_access.collaboration_items DROP CONSTRAINT collaboration_items_collection_check;
ALTER TABLE aether_access.collaboration_items ADD CONSTRAINT collaboration_items_collection_check CHECK(collection IN ('comments','tasks','reminders','notes','cards'));
ALTER TABLE aether_access.collaboration_events DROP CONSTRAINT collaboration_events_collection_check;
ALTER TABLE aether_access.collaboration_events ADD CONSTRAINT collaboration_events_collection_check CHECK(collection IN ('comments','tasks','reminders','notes','cards'));
