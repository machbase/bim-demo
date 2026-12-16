SELECT R.rollup_name, T.name AS source_name,
       S.table_end_rid AS source_end, R.end_rid AS processed_end,
       S.table_end_rid - R.end_rid AS rid_gap
FROM V$ROLLUP R, M$SYS_TABLES T, V$STORAGE_TAG_TABLES S
WHERE R.root_table = ? AND R.owner_name = 'SYS'
  AND R.source_table = T.name AND R.user_id = T.user_id
  AND R.database_id = T.database_id AND T.id = S.id
ORDER BY R.interval_time;
