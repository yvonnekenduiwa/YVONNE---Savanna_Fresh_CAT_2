-- description: Offsets committed by the stream processor, used for advisory checks only.
-- materialization: rebuild
SELECT * FROM src.consumer_offsets_log
