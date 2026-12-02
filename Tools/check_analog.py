"""Check the eight-channel receiver in a KiCad XML netlist exported from Motherboard."""
from pathlib import Path
from sys import argv
from xml.etree import ElementTree


def check(path):
    root = ElementTree.parse(path)
    nets = {net.get("name"): {(n.get("ref"), n.get("pin")) for n in net.findall("node")}
            for net in root.findall("nets/net")}
    pin_nets = {pin: name for name, pins in nets.items() for pin in pins}
    components = {c.get("ref"): c for c in root.findall("components/comp")}
    values = {ref: c.findtext("value") for ref, c in components.items()}

    def voltage(pin):
        try:
            ref, number = pin.rsplit(".", 1)
            return pin_nets[ref, number]
        except KeyError as exc:
            raise ValueError(f"{pin} missing from motherboard netlist") from exc

    def pins(net, *names):
        for name in names:
            observed = voltage(name)
            if observed != net:
                raise ValueError(f"{name} is on {observed}, expected {net}")

    def part(ref, value, first, second):
        if values.get(ref) != value:
            raise ValueError(f"{ref} is {values.get(ref)}, expected {value}")
        connected = {voltage(f"{ref}.1"), voltage(f"{ref}.2")}
        if first == second or connected != {first, second}:
            raise ValueError(f"{ref} connects {connected}, expected {first} and {second}")

    def exclusive(net, *names):
        expected = {tuple(name.rsplit(".", 1)) for name in names}
        if nets[net] != expected:
            raise ValueError(f"{net} has unexpected endpoints: {nets[net] ^ expected}")

    adc_pins = [(29, 30), (32, 31), (1, 2), (4, 3), (5, 6), (8, 7), (9, 10), (12, 11)]
    for channel, (p, n) in enumerate(adc_pins):
        station = channel // 2 + 1
        family = "AB"[channel % 2]
        positive, negative = f"AIN{channel}P", f"AIN{channel}N"
        output = f"OUT{station}{family}"
        op = f"U{station}"
        minus, plus, out = ("2", "3", "1") if family == "A" else ("6", "5", "7")
        summing, shaped = voltage(f"{op}.{minus}"), voltage(f"{op}.{out}")
        pins("VMID", f"{op}.{plus}")
        pins(positive, f"U6.{p}")
        pins(negative, f"U6.{n}")
        base_r, base_c = channel * 10, channel * 5
        shaper_input = output
        if family == "A":
            cap = f"C{69+station}"
            shaper_input = voltage(f"{cap}.2")
            part(cap, "1u", output, shaper_input)
            exclusive(output, f"J2.{2*station-1}", f"{cap}.1")
            exclusive(shaper_input, f"{cap}.2", f"R{base_r+1}.1")
            item = components[cap]
            expected = {"MPN": "CL10B105KA8NNNC", "Source": "C29936", "Assembly": "JLCPCB"}
            if (any(item.findtext(f"fields/field[@name='{k}']") != v for k, v in expected.items())
                    or item.findtext("footprint") != "Capacitor_SMD:C_0603_1608Metric"
                    or any(item.find(f"property[@name='{k}']") is not None
                           for k in ("dnp", "exclude_from_bom", "exclude_from_board"))):
                raise ValueError(f"{cap} must be fitted with the approved 1 µF motherboard coupling part")
        for index, (value, src, dst) in enumerate([
                ("3.16k", shaper_input, summing), ("100k", summing, shaped),
                ("1k", shaped, positive), ("1k", "ADC_MID", negative),
                ("2k", positive, "GND"), ("2k", negative, "GND")], 1):
            part(f"R{base_r + index}", value, src, dst)
        part(f"C{base_c + 1}", "100p" if family == "A" else "220p", summing, shaped)
        part(f"C{base_c + 2}", "1n", positive, negative)
        exclusive(summing, f"{op}.{minus}", f"R{base_r+1}.2", f"R{base_r+2}.1", f"C{base_c+1}.1")
        exclusive(shaped, f"{op}.{out}", f"R{base_r+2}.2", f"C{base_c+1}.2", f"R{base_r+3}.1")
    for station in range(1, 5):
        detector, amp = f"D{10+station}", f"U{10+station}"
        base = 600 + 10 * (station - 1)
        bias, bleed, feedback, series = [f"R{base+i}" for i in range(1, 5)]
        filter_c, coupling, feedback_c, injection, bypass = [f"C{base+i}" for i in range(1, 6)]
        landing = components[detector]
        if (values[detector] != "FDS1010" or values[amp] != "OPA365AIDBVR" or
                landing.findtext("footprint") != f"MotherboardV6:FDS1010_Path{station}" or
                landing.findtext("fields/field[@name='Assembly']") != "Hand"):
            raise ValueError(f"Station {station} has the wrong lower detector, landing or amplifier")
        anode, cathode = voltage(f"{detector}.1"), voltage(f"{detector}.2")
        summing, drive = voltage(f"{amp}.4"), voltage(f"{amp}.1")
        out = f"OUT{station}B"
        pins("AVDD", f"{amp}.5")
        pins("VMID", f"{amp}.3")
        pins("GND", f"{amp}.2")
        part(bias, "10k", "BIAS", cathode)
        part(filter_c, "1u", cathode, "GND")
        part(bleed, "3M", anode, "GND")
        fields = components[bleed]
        for field, expected in (("MPN", "0603WAF3004T5E"), ("Source", "C23156")):
            if fields.findtext(f"fields/field[@name='{field}']") != expected:
                raise ValueError(f"{bleed}: verify the factory 3 MΩ return resistor")
        part(coupling, "10n C0G", anode, summing)
        part(feedback, "20M", summing, drive)
        part(feedback_c, "2.2p C0G", summing, drive)
        part(injection, "2.2p C0G", "CAL", summing)
        part(series, "33R", drive, out)
        part(bypass, "100n", "AVDD", "GND")
        exclusive(anode, f"{detector}.1", f"{bleed}.1", f"{coupling}.1")
        exclusive(cathode, f"{detector}.2", f"{bias}.2", f"{filter_c}.1")
        exclusive(summing, f"{amp}.4", f"{coupling}.2", f"{feedback}.1",
                  f"{feedback_c}.1", f"{injection}.2")
        exclusive(drive, f"{amp}.1", f"{feedback}.2", f"{feedback_c}.2", f"{series}.1")
        exclusive(out, f"{series}.2", f"R{station*20-9}.1")
    for station in range(1, 6):
        pins("AVDD", f"U{station}.8")
        pins("GND", f"U{station}.4", f"U{station}.9")
        part(f"C{53+station}", "100n", "AVDD", "GND")
    for pin, net in {13:"GND", 15:"AVDD", 16:"ADC_RESET_N", 17:"ADC_CS_N",
                     18:"ADC_DRDY_N", 19:"ADC_SCLK", 20:"ADC_DOUT", 21:"ADC_DIN",
                     23:"MCLK", 25:"GND", 26:"AVDD", 27:"GND", 28:"GND"}.items():
        pins(net, f"U6.{pin}")
    exclusive(voltage("U6.22"), "U6.22")
    part("C50", "100n", voltage("U6.14"), "GND")
    exclusive(voltage("U6.14"), "U6.14", "C50.1")
    part("C51", "220n", voltage("U6.24"), "GND")
    exclusive(voltage("U6.24"), "U6.24", "C51.1")
    for ref, value in [("C59", "1u"), ("C60", "1u"), ("C61", "100n")]:
        part(ref, value, "AVDD", "GND")
    pins("AVDD", "Y1.1", "Y1.4")
    pins("GND", "Y1.2")
    part("R81", "33R", voltage("Y1.3"), "MCLK")
    part("R82", "100k", "CAL_CTL", "CAL")
    part("R83", "100R", "CAL", "GND")
    center = voltage("U5.3")
    part("R84", "2k", "AVDD", center)
    part("R85", "2k", center, "GND")
    part("C52", "1u", center, "GND")
    pins(voltage("U5.1"), "U5.2")
    part("R86", "33R", voltage("U5.1"), "VMID")
    part("C53", "1u", "VMID", "GND")
    pins("VMID", "U5.5")
    pins("ADC_MID", "U5.6", "U5.7")
    print("Verified four FDS100 coupling capacitors, four FDS1010 amplifiers, eight shapers, ADC inputs, midpoint drivers, calibration, supplies and clock.")


if __name__ == "__main__":
    if len(argv) != 2:
        raise SystemExit("Usage: python3 Tools/check_analog.py Motherboard.xml")
    check(Path(argv[1]))
