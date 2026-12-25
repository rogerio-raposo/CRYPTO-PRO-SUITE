-- Connected Neon homologation 01. SYNTHETIC ONLY; never run on OES, formal phases or arbitrary DB.
-- Executed in one transaction on the dedicated new cps_asset database, as migration administrator.
-- Role groups NOLOGIN, no actual runtime credentials. Not an operational migration. Do not replay on an existing schema.
CREATE SCHEMA cps_hom;

REVOKE ALL ON SCHEMA cps_hom FROM PUBLIC;

CREATE ROLE cps_hom_dev_writer NOLOGIN NOINHERIT;

CREATE ROLE cps_hom_dev_reader NOLOGIN NOINHERIT;

GRANT cps_hom_dev_writer,cps_hom_dev_reader TO cps_admin;

GRANT USAGE ON SCHEMA cps_hom TO cps_hom_dev_writer,cps_hom_dev_reader;

CREATE TABLE cps_hom.candles (phase text NOT NULL CHECK(phase='DEV'), mode text NOT NULL CHECK(mode='SYNTHETIC_ONLY'), asset text NOT NULL CHECK(asset='FIXTURE_NOT_MARKET'), open_time timestamptz NOT NULL CHECK(date_trunc('hour',open_time)=open_time), open numeric NOT NULL CHECK(open>0), high numeric NOT NULL, low numeric NOT NULL CHECK(low>0), close numeric NOT NULL CHECK(close>0), volume numeric NOT NULL CHECK(volume>=0), PRIMARY KEY(phase,asset,open_time), CHECK(high>=greatest(open,close) AND low<=least(open,close) AND high>=low));

GRANT INSERT ON cps_hom.candles TO cps_hom_dev_writer;

GRANT SELECT ON cps_hom.candles TO cps_hom_dev_reader;

CREATE VIEW cps_hom.candles_4h WITH (security_invoker=true) AS SELECT phase,mode,asset,date_bin(interval '4 hours',open_time,timestamptz '2000-01-01 00:00+00') AS bucket,(array_agg(open ORDER BY open_time))[1] AS open,max(high) AS high,min(low) AS low,(array_agg(close ORDER BY open_time DESC))[1] AS close,sum(volume) AS volume,count(*) AS native_count FROM cps_hom.candles GROUP BY phase,mode,asset,bucket HAVING count(*)=4;

GRANT SELECT ON cps_hom.candles_4h TO cps_hom_dev_reader;

-- Separate test transaction under synthetic writer role (fixture):
BEGIN;
SET LOCAL ROLE cps_hom_dev_writer;
INSERT INTO cps_hom.candles VALUES ('DEV','SYNTHETIC_ONLY','FIXTURE_NOT_MARKET','2000-01-01 00:00+00',100,102,99,101,1.2),('DEV','SYNTHETIC_ONLY','FIXTURE_NOT_MARKET','2000-01-01 01:00+00',101,104,100,103,2.3),('DEV','SYNTHETIC_ONLY','FIXTURE_NOT_MARKET','2000-01-01 02:00+00',103,105,102,104,3.4),('DEV','SYNTHETIC_ONLY','FIXTURE_NOT_MARKET','2000-01-01 03:00+00',104,106,103,105,4.5),('DEV','SYNTHETIC_ONLY','FIXTURE_NOT_MARKET','2000-01-01 04:00+00',105,107,104,106,5.6);
COMMIT;
