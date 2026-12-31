"""Candidate direct TLS PostgreSQL factory. No environment secret lookup,
default connector, or import of psycopg. Tests inject fake connect functions.
Future authorized runner imports the hash-locked driver after identity checks.
"""
from pathlib import Path
import re
from dev_formal_ports_candidate import Binding, FixedRoleSql
from dev_runtime_candidate import require, pin_nonzero, sha

def bind_tls_candidate(binding,expected_host,secret,ca_path,ca_pin,*,connect,environment):
    require(type(binding) is Binding and type(expected_host) is str
            and re.fullmatch(r'[a-z0-9-]+(?:\.[a-z0-9-]+)*\.neon\.tech',expected_host)
            and '-pooler' not in expected_host,'direct pinned host')
    require(type(secret) is dict and set(secret)=={'host','database','user','password'}
            and secret['host']==expected_host and secret['database']==binding.database
            and secret['user']==binding.login and type(secret['password']) is str
            and 0<len(secret['password'])<=4096,'credential identity')
    require(not any(k.upper().startswith('PG') for k in environment),'libpq environment override')
    ca=Path(ca_path)
    require(ca.is_absolute() and ca.resolve()==ca and ca.is_file() and pin_nonzero(ca_pin)
            and sha(ca.read_bytes())==ca_pin,'CA bundle pin')
    def factory():
        require(not any(k.upper().startswith('PG') for k in environment)
                and sha(ca.read_bytes())==ca_pin,'connection environment drift')
        # No DSN parsing; fixed direct TLS and connection/statement bounds.
        # The supplied connect callable is the measured psycopg.connect later.
        return connect(host=expected_host,port=5432,dbname=binding.database,user=binding.login,
            password=secret['password'],sslmode='verify-full',sslrootcert=str(ca),
            gssencmode='disable',connect_timeout=10,options='-c statement_timeout=60000 -c lock_timeout=10000',
            autocommit=False,prepare_threshold=None)
    return FixedRoleSql(binding,factory)
