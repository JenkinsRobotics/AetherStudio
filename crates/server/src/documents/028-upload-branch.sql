-- An upload replacement may target a branch head instead of Main (NULL = Main).
ALTER TABLE aether_access.uploads ADD COLUMN branch TEXT;
