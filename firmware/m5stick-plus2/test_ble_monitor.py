"""Only technical markers may leave the serial monitor."""
from monitor import pattern

for msg in ("connect failed status=531", "adv_start rc=7","adv_set_fields rc=4",
            "adv_rsp_set_fields rc=-1","notify rc=12","mtu=256 conn=0",
            "subscribe notify=1","connected conn_handle=0","RX write (24 bytes)",
            "advertising held","delayed disconnect after 300 ms","advertising stopped",
            "disconnect reason=531 mtu=23 notify=0 ram=50000 block=41000"):
    assert pattern.search("I (99) link.ble: "+msg+" private-data")[0]==msg
assert pattern.search("advertising as MuseGadget-ABCDEF")[0]=="advertising as MuseGadget"
assert not pattern.search("passkey 123456")
assert not pattern.search("SDK token: 64 chars")
print("BLE monitor OK")
