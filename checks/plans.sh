#!/usr/bin/env bash
set -eu
neo=.cache/neo/50766201477/machbase-neo-v8.7.5-snapshot-linux-amd64/machbase-neo
explain_sql(){
    "$neo" shell -server http://127.0.0.1:16654 -user sys -password "${BEMS_DB_PASSWORD:?}" explain "$1"
}
substitute(){
    sed -e 's/:ahu_id/2000/g' -e "s/:from_ts/'2026-12-15 13:00:00'/g" -e "s/:to_ts/'2026-12-15 18:00:00'/g" -e 's/;//g' "$1"
}
explain_sql "$(substitute sql/templates/impact_join.sql)" || true
explain_sql "$(substitute sql/templates/impact.sql)"
tags=$(seq 55 115 |sed "s/.*/'CLINIC.F2.Z-VAV-&.TEMP'/" |paste -sd,)
explain_sql "SELECT name,ROLLUP('min',10,time) AS tm,SUM(value),MAX(value),COUNT(value) FROM BEMS_DATA WHERE name IN ($tags) AND time>=TO_DATE('2026-12-15 13:00:00') AND time<TO_DATE('2026-12-15 18:00:00') GROUP BY name,tm ORDER BY tm"
