"""Loaded return ratio using separate voltage and current test sources."""
import json
from pathlib import Path
import subprocess
import sys

import numpy as np


def vendor_deck(circuit, vectors, operating_point=False):
    # analog.cm can fault in MIFdelete when ngspice replaces an OPAx320 deck.
    # Each child owns one circuit. Model files and results stay in the run's private directory.
    output = Path("vendor-result.npy")
    output.unlink(missing_ok=True)
    request = json.dumps({"circuit": circuit, "vectors": vectors, "op": operating_point})
    result = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve())],
                            input=request, capture_output=True, text=True, timeout=120)
    if result.returncode:
        raise RuntimeError(f"Vendor deck returned {result.returncode}: {result.stderr or result.stdout}")
    return np.load(output, allow_pickle=False)


def solve_one():
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "Tools"))
    from check_receiver_spice import Spice

    deck = json.load(sys.stdin)
    engine = Spice()
    for plugin in ["analog.cm", "xtradev.cm"]:
        if engine.lib.ngSpice_Command(f"codemodel ./{plugin}".encode()) or engine.messages:
            raise RuntimeError(str(engine.messages))
    engine.lib.ngSpice_Command(b"set ngbehavior=ps")
    analysis = ".op" if deck["op"] else ".ac dec 96 100 300meg"
    engine.run([*deck["circuit"], analysis, ".end"])
    vectors = deck["vectors"]
    if deck["op"]:
        data = np.array([engine.vector(n)[0] for n in vectors])
    else:
        Path("response.dat").unlink(missing_ok=True)
        for command in ["set wr_singlescale", "set numdgt=14", "wrdata response.dat " + " ".join(vectors)]:
            if engine.lib.ngSpice_Command(command.encode()) or engine.messages:
                raise RuntimeError(str(engine.messages))
        data = np.loadtxt("response.dat")
        assert data.shape[1] == 1 + 2 * len(vectors)
    assert np.isfinite(data).all()
    np.save("vendor-result.npy", data, allow_pickle=False)


def ac(circuit, vectors):
    data = vendor_deck(circuit, vectors)
    return data[:, 0], (data[:, 1::2] + 1j * data[:, 2::2]).T


def return_ratio(circuit, load):
    # Both solves have identical topology and DC sources. The feedback and
    # external loads remain on the load side. Both meters point away from join.
    sense = f"Vb join {load} 0"
    voltage_test = [*circuit, "Va join port dc 0 ac -1", sense, "Itest 0 join dc 0 ac 0"]
    current_test = [*circuit, "Va join port 0", sense, "Itest 0 join dc 0 ac 1"]
    freq, (left, right) = ac(voltage_test, ["v(port)", f"v({load})"])
    current_freq, (i_amp, i_load) = ac(current_test, ["i(Va)", "i(Vb)"])
    assert np.array_equal(freq, current_freq)
    # (Tv*Ti - 1)/(Tv + Ti + 2), with Tv = -left/right and Ti = i_amp/i_load.
    numerator = -left * i_amp - right * i_load
    denominator = -left * i_load + right * i_amp + 2 * right * i_load
    ratio = numerator / denominator
    assert np.isfinite(ratio).all() and abs(ratio[0]) > 1, (ratio[0], left[0], right[0], i_amp[0], i_load[0])
    return freq, ratio


def verify_method():
    circuit = ["Loaded one-pole amplifier with a known return ratio",
               "Gerr pole 0 load 0 1", "Rdom pole 0 1k", f"Cdom pole 0 {1 / (2 * np.pi * 1e6)}",
               "Edrv drv 0 pole 0 1", "Rout drv port 100", "Rload load 0 1k"]
    freq, actual = return_ratio(circuit, "load")
    exact = (1000 / 1.1) / (1 + 1j * freq / 1000)
    error = float(np.max(abs(actual / exact - 1)))
    assert error < 1e-6, error
    return error


def margin(freq, ratio):
    db = 20 * np.log10(abs(ratio))
    phase = np.rad2deg(np.unwrap(np.angle(ratio)))
    crossings = np.flatnonzero(np.diff(db >= 0))
    if len(crossings) == 0 or db[-1] >= 0:
        raise ValueError("Unity crossing outside the frequency scan")
    result = []
    for k in crossings:
        fraction = -db[k] / (db[k + 1] - db[k])
        crossover = freq[k] * (freq[k + 1] / freq[k]) ** fraction
        phase_margin = 180 + phase[k] + fraction * (phase[k + 1] - phase[k])
        result.append({"frequency_Hz": float(crossover), "phase_margin_deg": float(phase_margin),
                       "direction": "down" if db[k] > db[k + 1] else "up"})
    return result


if __name__ == "__main__":
    solve_one()
