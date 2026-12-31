-- OFFLINE CANDIDATE: catalog-only acceptance query for the CP94 Control schema.
-- Run only after separately authorized migration, with authorized read-only
-- catalog access; no seed, claims, mutations, login, or grant changes.
-- Every row must be PASS. Missing roles/objects are an error (fail closed).
-- Capability-role check only: actual login memberships and hosted secret
-- isolation require a separate check against the concrete provisioned identities.
BEGIN TRANSACTION READ ONLY;
WITH caps(role_name, may_claim, may_complete, may_read) AS (
  VALUES ('cps_asset_analytics_claim_cap',true,false,false),
         ('cps_asset_analytics_finalize_cap',false,true,false),
         ('cps_asset_analytics_verify_cap',false,false,true)
), functions(sig,expected_cap) AS (
  VALUES
    ('cps_asset_analytics.claim(text,cps_asset_analytics.hex64,cps_asset_analytics.hex64,bigint,integer)',
     'cps_asset_analytics_claim_cap'),
    ('cps_asset_analytics.complete(text,cps_asset_analytics.hex64,cps_asset_analytics.hex64,bigint,integer,cps_asset_analytics.hex64,cps_asset_analytics.hex64)',
     'cps_asset_analytics_finalize_cap')
), tables(rel) AS (
  VALUES ('cps_asset_analytics.authorization'),('cps_asset_analytics.state')
), checks(label,ok) AS (
  SELECT 'cap_flags:' || c.role_name,
    NOT (r.rolcanlogin OR r.rolsuper OR r.rolcreaterole OR r.rolcreatedb
         OR r.rolreplication OR r.rolbypassrls)
  FROM caps c LEFT JOIN pg_catalog.pg_roles r ON r.rolname=c.role_name
  UNION ALL
  SELECT 'schema_usage:' || c.role_name,
    pg_catalog.has_schema_privilege(c.role_name,'cps_asset_analytics','USAGE')
    AND NOT pg_catalog.has_schema_privilege(c.role_name,'cps_asset_analytics','CREATE')
    AND NOT pg_catalog.pg_has_role(c.role_name,'cps_asset_analytics_owner','MEMBER')
  FROM caps c
  UNION ALL
  SELECT 'cross_cap_membership:' || a.role_name || ':' || b.role_name,
    NOT pg_catalog.pg_has_role(a.role_name,b.role_name,'MEMBER')
  FROM caps a CROSS JOIN caps b WHERE a.role_name<>b.role_name
  UNION ALL
  SELECT 'function_acl:' || c.role_name || ':' || f.sig,
    pg_catalog.has_function_privilege(c.role_name,f.sig,'EXECUTE') =
    (c.role_name=f.expected_cap)
    AND NOT pg_catalog.has_function_privilege(c.role_name,f.sig,'EXECUTE WITH GRANT OPTION')
  FROM caps c CROSS JOIN functions f
  UNION ALL
  SELECT 'table_acl:' || c.role_name || ':' || t.rel,
    pg_catalog.has_table_privilege(c.role_name,t.rel,'SELECT')=c.may_read
    AND NOT pg_catalog.has_table_privilege(c.role_name,t.rel,'INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
    AND NOT pg_catalog.has_table_privilege(c.role_name,t.rel,'SELECT WITH GRANT OPTION')
  FROM caps c CROSS JOIN tables t
  UNION ALL
  SELECT 'column_acl:' || c.role_name || ':' || t.rel || ':' || a.attname,
    pg_catalog.has_column_privilege(c.role_name,t.rel,a.attname,'SELECT')=c.may_read
    AND NOT pg_catalog.has_column_privilege(c.role_name,t.rel,a.attname,'INSERT,UPDATE,REFERENCES')
    AND NOT pg_catalog.has_column_privilege(c.role_name,t.rel,a.attname,'SELECT WITH GRANT OPTION')
  FROM caps c CROSS JOIN tables t JOIN pg_catalog.pg_attribute a
    ON a.attrelid=t.rel::regclass AND a.attnum>0 AND NOT a.attisdropped
  UNION ALL
  SELECT 'function_owner_path_public:' || f.sig,
    p.prosecdef AND o.rolname='cps_asset_analytics_owner'
    AND p.proconfig=ARRAY['search_path=pg_catalog']::text[]
    AND NOT EXISTS (SELECT 1 FROM pg_catalog.aclexplode(
      coalesce(p.proacl,pg_catalog.acldefault('f',p.proowner))) x
      WHERE x.grantee=0 AND x.privilege_type='EXECUTE')
  FROM functions f LEFT JOIN pg_catalog.pg_proc p ON p.oid=f.sig::regprocedure
    LEFT JOIN pg_catalog.pg_roles o ON o.oid=p.proowner
  UNION ALL
  SELECT 'table_owner_public:' || t.rel,
    o.rolname='cps_asset_analytics_owner' AND NOT EXISTS (
      SELECT 1 FROM pg_catalog.aclexplode(coalesce(r.relacl,pg_catalog.acldefault('r',r.relowner))) x
      WHERE x.grantee=0)
  FROM tables t LEFT JOIN pg_catalog.pg_class r ON r.oid=t.rel::regclass
    LEFT JOIN pg_catalog.pg_roles o ON o.oid=r.relowner
  UNION ALL
  SELECT 'schema_owner_public',o.rolname='cps_asset_analytics_owner'
    AND NOT EXISTS (SELECT 1 FROM pg_catalog.aclexplode(
      coalesce(n.nspacl,pg_catalog.acldefault('n',n.nspowner))) x WHERE x.grantee=0)
  FROM pg_catalog.pg_namespace n JOIN pg_catalog.pg_roles o ON o.oid=n.nspowner
  WHERE n.oid='cps_asset_analytics'::regnamespace
)
SELECT label, CASE WHEN ok IS TRUE THEN 'PASS' ELSE 'FAIL' END AS status
FROM checks ORDER BY label;
ROLLBACK;
