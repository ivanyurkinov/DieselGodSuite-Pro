import sqlite3, os
FORD_EEC4_CODES = {
 "11":"System Pass","12":"ISC fault","13":"ISC RPM low","14":"PIP fault",
 "15":"KAM/ROM fail","18":"SPOUT open","21":"ECT range","22":"MAP range",
 "23":"TPS range","24":"IAT range","31":"EVP low","32":"EVP closed",
 "33":"EGR no open","34":"EVP high","41":"O2 lean","42":"O2 rich",
 "51":"ECT open","53":"TPS high","54":"IAT open","63":"TPS low",
 "67":"NDS open","111":"Pass 3-digit","112":"IAT low","113":"IAT high",
 "114":"IAT range","116":"ECT range","117":"ECT low","118":"ECT high",
 "121":"TPS closed","122":"TPS low","123":"TPS high","157":"MAF low",
 "158":"MAF high","172":"O2 lean B1","173":"O2 rich B1","211":"PIP fault",
 "212":"SPOUT gnd","213":"SPOUT open","327":"DPFE low","332":"EGR low",
 "511":"ROM fail","512":"KAM fail","542":"Pump sec","543":"Pump open"
}
CHRYSLER_SCI_CODES = {
 "11":"No crank ref","12":"Batt disc","13":"MAP pneu","14":"MAP volt",
 "15":"No VSS","17":"Engine cold","21":"O2 center","22":"ECT volt",
 "23":"IAT volt","24":"TPS volt","25":"AIS motor","27":"Injector",
 "31":"EVAP sol","32":"EGR sol","33":"AC relay","34":"Cruise sol",
 "35":"Fan relay","37":"TCC sol","41":"Alt field","42":"ASD relay",
 "43":"Ign coil","44":"Batt temp","46":"Chg high","47":"Chg low",
 "51":"O2 lean","52":"O2 rich","53":"PCM fail","54":"No cam sync","55":"End"
}
def lookup_legacy_code(make, code):
 c, m = str(code).strip(), make.lower()
 if "ford" in m: return FORD_EEC4_CODES.get(c, f"Unknown Ford: {c}")
 if any(k in m for k in ["chrysler","dodge","jeep"]): return CHRYSLER_SCI_CODES.get(c, f"Unknown Chrysler: {c}")
 return f"Unsupported: {make}"
