-- description: Storage-room dimension with SCD2 history (target range, capacity, name, branch).
-- materialization: scd2
-- natural_key: storage_room_id
-- tracked: branch_id, room_name, target_min_c, target_max_c, capacity_litres
-- surrogate_key: storage_room_key
SELECT
    storage_room_id,
    branch_id,
    room_name,
    target_min_c,
    target_max_c,
    capacity_litres
FROM brz_storage_rooms
