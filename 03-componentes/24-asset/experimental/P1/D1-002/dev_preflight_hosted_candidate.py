"""Composition boundary for future explicitly authorized read-only runner.

No hosted entrypoint activated; caller must retrieve the owner approval from
the fixed canonical governance location (not workflow input), verify the
authenticated GitHub run, measure the checkout, and bind only verifier RO.
"""
from dev_preflight_candidate import authorize_preflight, verified_readonly_candidate
from dev_preflight_storage_port import bind_readonly
from dev_runtime_identity import measure
from dev_runtime_candidate import real_input_inventory
from dev_analytical_candidate import decode, RECEIPT, PROVENANCE

def execute_candidate(*,scope,owner_record,owner_record_pin,now,api_run,
                      inventory,inventory_pin,checkout,runner_sha,
                      decision,receipt,provenance,credential_reader,aws_binary,
                      version_reader=None,invoke=None):
    opts={} if version_reader is None else {'version_reader':version_reader}
    identity=measure(inventory,inventory_pin,checkout,runner_sha,**opts)
    authorize_preflight(scope,owner_record,owner_record_pin,now,api_run,actual_identity=identity)
    # Fail before reading the RO secret even if the public metadata is invalid.
    decode(receipt,RECEIPT);decode(provenance,PROVENANCE);real_input_inventory(decision)
    opts={} if invoke is None else {'invoke':invoke}
    aws=bind_readonly(decision,credential_reader(),aws_binary,**opts)
    return verified_readonly_candidate(scope,owner_record,owner_record_pin,now,api_run,
         actual_identity=identity,decision=decision,receipt=receipt,provenance=provenance,aws=aws)
