"""CP171 prospective raw-first staging, no live entry or workflow.
Caller must separately establish one-shot authority and private artifact egress.
No semantic admission or analytic execution implied by capture.
"""
import os,time,pathlib
import expanded_real_preparation as rp
import expanded_transport as tr
PLAN_PIN="dfc6303cdbca3f0812a6e86c1f6a003293afa2b1a557620be5766162a344eeff"

def write_exclusive(path,body):
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as f:f.write(body)

def capture(out,*,run_id,github_sha,github_run_id,deadline,fetch=tr.bounded_get_candidate,emit=print):
    """Preserve exact received bytes and hashes before any archive validation.
    A partial capture is an explicit non-admissible evidence package, never
    a completed preparation. No retry/redirect/fallback or extraction.
    Unexpected disk/receipt errors raise and do not certify a package.
    """
    plan=rp.source_plan()
    rp.require(len(plan)==132 and rp.sha(rp.canonical(plan))==PLAN_PIN,"exact plan")
    out=pathlib.Path(out);out.mkdir(mode=0o700)
    raw=out/"raw";raw.mkdir(mode=0o700)
    inventory={};total=0;calls=0;complete_pairs=0;failure=None
    for ordinal,r in enumerate(plan,1):
        z,c=rp.names(r)
        for kind,n,u,cap in (("CHECKSUM",c,r["url"]+".CHECKSUM",rp.CHECKSUM_LIMIT),("ZIP",z,r["url"],rp.ZIP_LIMIT)):
            if deadline<=time.monotonic():
                failure={"ordinal":ordinal,"kind":kind,"stage":"DEADLINE"};break
            limit=min(cap,rp.RAW_CAP-total)
            if limit<=0:
                failure={"ordinal":ordinal,"kind":kind,"stage":"BODY_LENGTH_OR_CAP"};break
            calls+=1
            try:
                data=fetch(u,limit,deadline=deadline)
                if type(data) is not bytes or not 0<len(data)<=limit:
                    raise tr.TransportFault(tr.Failure.BODY_LENGTH_OR_CAP)
            except Exception as exc:
                failure={"ordinal":ordinal,"kind":kind,"stage":tr.failure_code(exc).name};break
            # No parsing, decryption, extraction, data-dependent logging or
            # unchecked filename. Exact source roster and byte cap already bound.
            write_exclusive(raw/n,data)
            inventory["raw/"+n]={"sha256":rp.sha(data),"size":len(data)}
            total+=len(data)
        if failure:break
        complete_pairs+=1
        if ordinal%12==0:emit(f"Raw pairs captured: {ordinal}/132 (not parsed)")
    status="FULL_RAW_RECEIVED_UNVALIDATED" if failure is None else "PARTIAL_RAW_RECEIVED_UNVALIDATED"
    rp.require((complete_pairs==132 and len(inventory)==264 and calls==264) if failure is None else complete_pairs<132,"capture conservation")
    receipt=dict(experiment=rp.FORMAL_CANDIDATE,mode="RAW_CAPTURE_ONLY",phase="DEV",run_id=run_id,
                 github_sha=github_sha,github_run_id=str(github_run_id),plan_sha256=PLAN_PIN,status=status,
                 formal_execution_authorized=False,semantic_validation_performed=False,checksum_validation_performed=False,
                 raw_count=len(inventory),raw_bytes=total,calls_started=calls,pairs_captured=complete_pairs,
                 failure=failure,inventory=inventory)
    write_exclusive(out/"capture-receipt.json",rp.canonical(receipt))
    if failure:emit(f"CAPTURE_INCOMPLETE pair={failure['ordinal']}/132 kind={failure['kind']} stage={failure['stage']} captured_pairs={complete_pairs}")
    else:emit("Full raw capture received; independent checksum and semantic validation pending.")
    return receipt
