-- How deep a chapter is in the table of contents. NULL means nobody has looked yet: books added
-- before this file are read again once, in the background.
ALTER TABLE chapters ADD COLUMN level INTEGER;

-- The blocks a note is about when it covers a whole chapter. NULL means what the session read.
ALTER TABLE notes ADD COLUMN first_block INTEGER;
ALTER TABLE notes ADD COLUMN last_block INTEGER;
