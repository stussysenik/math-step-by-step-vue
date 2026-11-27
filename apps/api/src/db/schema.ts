import { integer, sqliteTable, text } from "drizzle-orm/sqlite-core";

// The Python learner.py table is the contract: append-only, folded at read time.
export const events = sqliteTable("events", {
  id: integer("id").primaryKey({ autoIncrement: true }),
  ts: text("ts").notNull(),
  session: text("session").notNull(),
  subject: text("subject").notNull().default("book"),
  verb: text("verb").notNull(),
  page: integer("page"),
  section: text("section"),
  object: text("object"),
  payload: text("payload").notNull().default("{}"),
});
