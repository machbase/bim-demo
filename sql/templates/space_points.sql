-- A·C·D의 실별 사용량·재실·구역 온도 조회용 설계 SQL.
-- 층 대표 계량기와 설치 설비는 별도 조회한다.
WITH RECURSIVE scope_ids(node_id, depth) AS (
    SELECT node_id, 0
    FROM ONT_NODE
    WHERE node_id = :root_id
      AND node_class IN ('bot:Building', 'bot:Storey', 'bot:Space')
    UNION ALL
    SELECT E.target_id, S.depth + 1
    FROM scope_ids S, ONT_EDGE E, ONT_NODE N, ONT_NODE T
    WHERE S.node_id = N.node_id AND E.source_id = S.node_id
      AND E.target_id = T.node_id AND S.depth < 2
      AND ((N.node_class = 'bot:Building' AND E.predicate = 'bot:hasStorey'
            AND T.node_class = 'bot:Storey')
        OR (N.node_class = 'bot:Storey' AND E.predicate = 'bot:hasSpace'
            AND T.node_class = 'bot:Space'))
),
rooms AS (
    SELECT DISTINCT N.node_id AS room_id
    FROM scope_ids S, ONT_NODE N
    WHERE S.node_id = N.node_id AND N.node_class = 'bot:Space'
),
-- 선택하지 않은 이웃 실도 포함해 전체 계량 대상 수를 센다.
exclusive_meters AS (
    SELECT source_id AS meter_id
    FROM ONT_EDGE
    WHERE predicate = 'brick:meters'
    GROUP BY source_id
    HAVING COUNT(*) = 1
),
room_points AS (
    SELECT R.room_id, P.tag_name
    FROM rooms R, ONT_EDGE M, exclusive_meters X, ONT_NODE N,
         ONT_EDGE H, ONT_NODE P
    WHERE M.predicate = 'brick:meters' AND M.target_id = R.room_id
      AND M.source_id = X.meter_id AND X.meter_id = N.node_id
      AND H.source_id = N.node_id AND H.predicate = 'brick:hasPoint'
      AND H.target_id = P.node_id
      AND ((N.node_class = 'brick:Electrical_Meter'
            AND P.node_class = 'brick:Electric_Energy_Sensor')
        OR (N.node_class = 'brick:Water_Meter'
            AND P.node_class = 'brick:Water_Flow_Sensor'))
    UNION ALL
    SELECT R.room_id, P.tag_name
    FROM rooms R, ONT_EDGE M, ONT_NODE Z, ONT_EDGE H, ONT_NODE P
    WHERE M.target_id = R.room_id AND M.predicate = 'brick:hasPart'
      AND M.source_id = Z.node_id AND Z.node_class = 'brick:HVAC_Zone'
      AND H.source_id = Z.node_id AND H.predicate = 'brick:hasPoint'
      AND H.target_id = P.node_id
      AND P.node_class = 'brick:Zone_Air_Temperature_Sensor'
    UNION ALL
    SELECT R.room_id, P.tag_name
    FROM rooms R, ONT_EDGE H, ONT_NODE P
    WHERE H.source_id = R.room_id AND H.predicate = 'brick:hasPoint'
      AND H.target_id = P.node_id AND P.node_class = 'brick:Occupancy_Sensor'
)
SELECT DISTINCT room_id, tag_name
FROM room_points
WHERE tag_name IS NOT NULL
ORDER BY room_id, tag_name;
