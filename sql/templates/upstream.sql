WITH RECURSIVE upstream(node_id, depth) AS (
    SELECT Z.node_id, 0
    FROM ONT_NODE R, ONT_EDGE E, ONT_NODE Z
    WHERE R.code = ? AND R.node_class = 'bot:Space'
      AND E.target_id = R.node_id AND E.predicate = 'brick:hasPart'
      AND E.source_id = Z.node_id AND Z.node_class = 'brick:HVAC_Zone'
    UNION ALL
    SELECT E.source_id, U.depth + 1
    FROM upstream U, ONT_EDGE E
    WHERE E.target_id = U.node_id
      AND E.predicate = 'brick:feeds' AND U.depth < 2
)
SELECT DISTINCT U.depth, N.node_id, N.code
FROM upstream U, ONT_NODE N
WHERE N.node_id = U.node_id
ORDER BY U.depth, N.node_id;
