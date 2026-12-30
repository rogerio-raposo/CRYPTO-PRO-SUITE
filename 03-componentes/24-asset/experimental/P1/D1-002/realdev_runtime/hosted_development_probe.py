"""Bounded hosted proof: actual GitHub GET and run identity, synthetic denial.
No operation credentials, no real approval, no SQL/S3/market requests.
"""
import os,time
from pathlib import Path
import stage_cli_development as cli
import stage_cli as legacy
import production_ports as ports
import development_activation as dev
import activation_contract as ac
from source_contract import canonical,sha,ContractError
from real_dev_contract import require

MARKER=canonical({"kind":"CP77_SYNTHETIC_NONAUTHORIZING","is_authorization":False,"market_access":False,"formal_execution_authorized":False})
def main():
    env=os.environ
    require(not any(k.startswith("REALDEV_") for k in env),"no real secrets")
    ctx=legacy.identity("offline",env,cli.code_digest())
    require(ctx.runner_sha==env["EXPECTED_RUNNER_SHA"],"exact runner")
    def request(method,path,body):
        require(method=="GET" and body is None,"readonly")
        return ports.github_request(method,path,body,env["GH_TOKEN"])
    reader,run_reader=cli.readers(request)
    run=run_reader(ctx);dev.run_identity(run,ctx)
    raw=reader(ctx.runner_sha,dev.PATH)
    require(raw==MARKER,"non-authorizing marker")
    try:dev.record(reader,ac.Pin(ctx.runner_sha,sha(raw)),ctx,int(time.time()))
    except ContractError:pass
    else:raise ContractError("synthetic marker became approval")
    try:cli.main("offline","precheck")
    except ContractError:pass
    else:raise ContractError("unexpected live entry")
    print("CP77_ACTUAL_RUN_AND_FIXED_GET_PASS_NONAUTHORIZING",ctx.github_run_id,sha(raw))
    print("CP77_LIVE_ENTRY_DISABLED")
if __name__=="__main__":main()
