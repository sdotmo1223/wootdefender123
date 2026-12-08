import sys
d = open(r"D:\rogue-advisor\extract\en_us.payload.bin", "rb").read()


def show(a, b):
    for i in range(a, b, 16):
        row = d[i:i + 16]
        asc = "".join(chr(c) if 32 <= c < 127 else "." for c in row)
        print(f"{i:6d} {row.hex(' ')}  {asc}")


show(1850, 2000)
print("...")
show(2380, 2600)
