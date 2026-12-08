import struct
d = open(r"D:\rogue-advisor\extract\en_us.payload.bin", "rb").read()
vals = [(2592, "off1"), (2744, "off2"), (152, "sz1"), (121244, "sz2"),
        (142, "type142"), (49, "type49"), (2, "type_count2"), (513, "tc513")]
for val, name in vals:
    for k, p in (("le4", struct.pack("<I", val)), ("be4", struct.pack(">I", val)),
                 ("le8", struct.pack("<Q", val)), ("be8", struct.pack(">Q", val))):
        hits = [i for i in range(len(d)) if d.startswith(p, i)]
        if hits:
            print(f"{name:10s} {val:8d} {k} {p.hex():16s} hits={hits[:8]}{'...' if len(hits) > 8 else ''}")
