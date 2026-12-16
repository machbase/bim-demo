WITH RECURSIVE downstream(node_id, depth) AS (
    SELECT node_id, 0 FROM ONT_NODE
    WHERE node_id = :ahu_id AND node_class = 'brick:AHU'
    UNION ALL
    SELECT E.target_id, D.depth + 1
    FROM downstream D, ONT_EDGE E
    WHERE E.source_id = D.node_id
      AND E.predicate = 'brick:feeds' AND D.depth < 2
),
points AS (
    SELECT DISTINCT Z.node_id AS zone_id, P.tag_name
    FROM downstream D, ONT_NODE Z, ONT_EDGE E, ONT_NODE P
    WHERE D.node_id = Z.node_id AND Z.node_class = 'brick:HVAC_Zone'
      AND E.source_id = Z.node_id AND E.predicate = 'brick:hasPoint'
      AND E.target_id = P.node_id
      AND P.node_class = 'brick:Zone_Air_Temperature_Sensor'
      AND P.tag_name IS NOT NULL
)
SELECT zone_id, tag_name FROM points;
