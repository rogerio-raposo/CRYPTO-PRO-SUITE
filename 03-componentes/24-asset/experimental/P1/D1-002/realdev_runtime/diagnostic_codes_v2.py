"""CP79 narrow diagnostic adapter: no I/O, secrets, acquisition or live entry."""
from source_contract import ContractError
from real_dev_transport_v2 import TransportFault

# Only literal messages emitted by the known contract; no arbitrary strings.
CODES = {
    "claim response": "CLAIM_RESPONSE",
    "claim deadline": "CLAIM_DEADLINE",
    "acquisition deadline": "ACQUISITION_DEADLINE",
    "transport cap": "TRANSPORT_CAP",
    "duplicate source": "DUPLICATE_SOURCE",
    "raw total cap": "RAW_TOTAL_CAP",
    "checksum/name mismatch": "ARCHIVE_CHECKSUM_NAME",
    "unexpected ZIP member identity": "ARCHIVE_MEMBER",
    "ZIP member/size/encryption": "ARCHIVE_MEMBER",
    "invalid ZIP container": "ARCHIVE_ZIP",
    "invalid ZIP/CSV": "ARCHIVE_CSV",
    "invalid kline column count": "ARCHIVE_COLUMNS",
    "invalid integer timestamp/trades": "ARCHIVE_INTEGER",
    "timestamp month/unit/boundary mismatch": "ARCHIVE_TIMESTAMP",
    "duplicate or nonchronological source row": "ARCHIVE_ORDER",
    "noncanonical source decimal": "ARCHIVE_DECIMAL",
    "invalid decimal": "ARCHIVE_DECIMAL",
    "invalid OHLC": "ARCHIVE_OHLC",
    "empty archive": "ARCHIVE_EMPTY",
    "hourly month row bound": "ARCHIVE_ROWS",
    "prefix changed": "STORAGE_PREFIX_CHANGED",
    "final inventory": "STORAGE_FINAL_INVENTORY",
    "SQL exact scope": "SQL_SCOPE",
    "inventory pagination": "STORAGE_PAGINATION",
    "inventory object": "STORAGE_OBJECT",
    "anchor not current": "ANCHOR_MOVED",
    "put scope": "STORAGE_PUT_SCOPE",
}
def safe_code(exc):
    if type(exc) is TransportFault:
        return "TRANSPORT_" + exc.code.name
    if type(exc) is ContractError and len(exc.args)==1 and type(exc.args[0]) is str:
        return CODES.get(exc.args[0], "CONTRACT_OTHER")
    return "UNCLASSIFIED_FAILURE"


class RequestProgress:
    """Retain only the public frozen plan ordinal, never URL or body in event."""
    def __init__(self, transport):
        from real_dev_contract import source_plan
        self.transport=transport
        self._ordinals={url:(i,kind) for i,p in enumerate(source_plan(),1)
                       for url,kind in ((p["url"]+".CHECKSUM","CHECKSUM"),(p["url"],"ZIP"))}
        self.last=(0,"NONE")
    def __call__(self,url,cap,*,deadline):
        self.last=self._ordinals.get(url,(0,"NONE"))
        return self.transport(url,cap,deadline=deadline)
    def event(self,exc):
        i,kind=self.last
        return {"code":safe_code(exc),"last_attempted_pair":i,"last_attempted_kind":kind}
