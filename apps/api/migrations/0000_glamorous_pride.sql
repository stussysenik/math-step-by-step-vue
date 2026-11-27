CREATE TABLE `events` (
	`id` integer PRIMARY KEY AUTOINCREMENT NOT NULL,
	`ts` text NOT NULL,
	`session` text NOT NULL,
	`subject` text DEFAULT 'book' NOT NULL,
	`verb` text NOT NULL,
	`page` integer,
	`section` text,
	`object` text,
	`payload` text DEFAULT '{}' NOT NULL
);
