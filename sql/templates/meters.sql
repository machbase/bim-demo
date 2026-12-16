WITH RECURSIVE subtree(node_id, depth) AS (
    SELECT node_id, 0 FROM ET_NODE WHERE node_id = :root_id
    UNION ALL
    SELECT N.node_id, S.depth + 1
    FROM ET_NODE N, subtree S
    WHERE N.parent_id = S.node_id AND S.depth < 4
),
meters AS (
    SELECT DISTINCT N.tag_name
    FROM subtree S, ET_NODE N
    WHERE S.node_id = N.node_id AND N.kind = 'METER'
      AND N.meter_kind = :meter_kind
)
SELECT tag_name FROM meters ORDER BY tag_name;
