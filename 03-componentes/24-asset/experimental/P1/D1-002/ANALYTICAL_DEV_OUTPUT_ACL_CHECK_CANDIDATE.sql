-- Candidate read-only catalog query after separately approved DEV migration.
-- No login, no seed, no claim, no rows read from preparation or output tables.
-- All rows must PASS; missing schema/role/function fails closed. Actual login
-- checks are performed after binding concrete identities, not invented here.
BEGIN TRANSACTION READ ONLY;
WITH caps(role_name, routine) AS (
  VALUES ('cps_asset_output_publish_cap','publish_result_review'),
         ('cps_asset_output_verify_cap','read_package'),
         ('cps_asset_output_delivery_cap','read_packet'),
         ('cps_asset_output_answer_cap','publish_answers')
), funcs(routine,sig) AS (
  VALUES
    ('publish_impl','cps_asset_output.publish_impl(text,cps_asset_output.hex64,text,cps_asset_output.hex64,cps_asset_output.hex64,bytea,bytea,bytea)'),
    ('publish_result_review','cps_asset_output.publish_result_review(text,cps_asset_output.hex64,text,cps_asset_output.hex64,cps_asset_output.hex64,bytea,bytea,bytea)'),
    ('publish_answers','cps_asset_output.publish_answers(text,cps_asset_output.hex64,cps_asset_output.hex64,cps_asset_output.hex64,bytea,bytea)'),
    ('read_package','cps_asset_output.read_package(text,cps_asset_output.hex64,text)'),
    ('read_packet','cps_asset_output.read_packet(text,cps_asset_output.hex64,cps_asset_output.hex64)')
), tables(rel) AS (
  VALUES ('cps_asset_output.scope'),('cps_asset_output.package')
), checks(label,ok) AS (
  SELECT 'cap_flags:'||c.role_name,
    NOT (r.rolcanlogin OR r.rolsuper OR r.rolcreaterole OR r.rolcreatedb OR r.rolreplication OR r.rolbypassrls)
  FROM caps c LEFT JOIN pg_catalog.pg_roles r ON r.rolname=c.role_name
  UNION ALL
  SELECT 'schema:'||c.role_name,
    pg_catalog.has_schema_privilege(c.role_name,'cps_asset_output','USAGE')
    AND NOT pg_catalog.has_schema_privilege(c.role_name,'cps_asset_output','CREATE')
    AND NOT pg_catalog.pg_has_role(c.role_name,'cps_asset_output_owner','MEMBER')
  FROM caps c
  UNION ALL
  SELECT 'cross_cap:'||a.role_name||':'||b.role_name,
    NOT pg_catalog.pg_has_role(a.role_name,b.role_name,'MEMBER')
  FROM caps a CROSS JOIN caps b WHERE a.role_name<>b.role_name
  UNION ALL
  SELECT 'function_acl:'||c.role_name||':'||f.routine,
    pg_catalog.has_function_privilege(c.role_name,f.sig,'EXECUTE')=(c.routine=f.routine)
    AND NOT pg_catalog.has_function_privilege(c.role_name,f.sig,'EXECUTE WITH GRANT OPTION')
  FROM caps c CROSS JOIN funcs f
  UNION ALL
  SELECT 'table_acl:'||c.role_name||':'||t.rel,
    NOT pg_catalog.has_table_privilege(c.role_name,t.rel,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
  FROM caps c CROSS JOIN tables t
  UNION ALL
  SELECT 'column_acl:'||c.role_name||':'||t.rel||':'||a.attname,
    NOT pg_catalog.has_column_privilege(c.role_name,t.rel,a.attname,'SELECT,INSERT,UPDATE,REFERENCES')
  FROM caps c CROSS JOIN tables t JOIN pg_catalog.pg_attribute a
    ON a.attrelid=t.rel::regclass AND a.attnum>0 AND NOT a.attisdropped
  UNION ALL
  SELECT 'function_owner_path_public:'||f.routine,
    p.prosecdef AND o.rolname='cps_asset_output_owner' AND p.proconfig=ARRAY['search_path=pg_catalog']::text[]
    AND NOT EXISTS (SELECT 1 FROM pg_catalog.aclexplode(coalesce(p.proacl,pg_catalog.acldefault('f',p.proowner))) x
      WHERE x.grantee=0 AND x.privilege_type='EXECUTE')
  FROM funcs f LEFT JOIN pg_catalog.pg_proc p ON p.oid=f.sig::regprocedure
    LEFT JOIN pg_catalog.pg_roles o ON o.oid=p.proowner
  UNION ALL
  SELECT 'table_owner_public:'||t.rel,
    o.rolname='cps_asset_output_owner' AND NOT EXISTS (
      SELECT 1 FROM pg_catalog.aclexplode(coalesce(r.relacl,pg_catalog.acldefault('r',r.relowner))) x WHERE x.grantee=0)
  FROM tables t LEFT JOIN pg_catalog.pg_class r ON r.oid=t.rel::regclass
    LEFT JOIN pg_catalog.pg_roles o ON o.oid=r.relowner
  UNION ALL
  SELECT 'schema_owner_public',o.rolname='cps_asset_output_owner'
    AND NOT EXISTS (SELECT 1 FROM pg_catalog.aclexplode(coalesce(n.nspacl,pg_catalog.acldefault('n',n.nspowner))) x WHERE x.grantee=0)
  FROM pg_catalog.pg_namespace n JOIN pg_catalog.pg_roles o ON o.oid=n.nspowner
  WHERE n.oid='cps_asset_output'::regnamespace
)
SELECT label, CASE WHEN ok IS TRUE THEN 'PASS' ELSE 'FAIL' END AS status
FROM checks ORDER BY label;
ROLLBACK;
