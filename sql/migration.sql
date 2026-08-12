ALTER TABLE energy_readings DROP COLUMN IF EXISTS hvac_energy_kwh;
ALTER TABLE energy_readings DROP COLUMN IF EXISTS supply_temp_c;
ALTER TABLE energy_readings DROP COLUMN IF EXISTS return_temp_c;
ALTER TABLE energy_readings ALTER COLUMN energy_kwh TYPE NUMERIC(12, 4) USING energy_kwh::NUMERIC(12, 4);
DELETE FROM energy_readings WHERE building_id IN ('B-01', 'B-02', 'B-03');
