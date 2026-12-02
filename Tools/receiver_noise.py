"""Calculate sampled V6 detector pulse heights and selected white noise terms.

Run with NumPy. Charge is deposited at the diode. Cathode and midpoint are
treated as AC ground. The finite bandwidth model is a single pole estimate.
"""
import argparse
import math

import numpy as np


def pulse_and_noise(family, return_ohms, cj, shaper_tau, dark_currents):
    rate, osr = 32_000, 128
    modulator = rate * osr
    samples = 2**19
    f = np.fft.rfftfreq(samples, 1 / modulator)
    s = 2j * np.pi * f
    thermal = 4 * 1.380649e-23 * 298.15
    electron = 1.602176634e-19
    zf = 20e6 / (1 + s * 20e6 * 2.2e-12)
    series = 3160 + 33
    leg = 1 / (1 / 1000 + 1 / 2000)
    differential = 1 / (1 / (2 * leg) + 1 / 330e3)
    divider = (2 / 3) * differential / (2 * leg)
    adc = divider / (1 + s * differential * 1e-9)
    delay = 3 * (osr - 1) / (2 * modulator)
    sinc3 = (np.sinc(f / rate) / np.sinc(f / modulator)) ** 3 * np.exp(-s * delay)
    post = (100e3 / series) * adc * sinc3 / (1 + s * shaper_tau)

    if family == "FDS1010":
        # Current division at the anode, and the admittance seen by the amplifier.
        coupling = s * 10e-9 / (1 / return_ohms + s * (10e-9 + cj))
        input_admittance = coupling * (1 / return_ohms + s * cj)
    else:
        coupling = 1
        input_admittance = s * cj
        block = s * series * 1e-6
        post *= block / (1 + block)

    # 6 pF differential and 2 pF common mode at the OPA365 input, plus the
    # 2.2 pF injection capacitor. Board and joint pickup are uncharacterized.
    noise_gain = 1 + zf * (input_admittance + s * 10.2e-12)
    closed_loop = post / (1 + noise_gain * s / (2 * np.pi * 50e6))
    transimpedance = zf * closed_loop
    detector = coupling * transimpedance
    trace = np.fft.irfft(detector) * modulator * 0.5e-15
    peaks_mv = trace[:100 * osr].reshape(100, osr).max(axis=0) * 1000

    def rms(psd):
        return math.sqrt((psd.sum() - (psd[0] + psd[-1]) / 2) * (f[1] - f[0]))

    # All spectra below are one sided, in mV squared per Hz.
    feedback = 1e6 * abs(transimpedance)**2 * thermal / 20e6
    bleed = (1e6 * abs(detector)**2 * thermal / return_ohms
             if family == "FDS1010" else np.zeros_like(f))
    current = 1e6 * abs(transimpedance * 4e-15)**2
    voltage = 1e6 * abs(closed_loop * noise_gain * 4.5e-9)**2
    description = f"{family}, {shaper_tau*1e6:g} us, {cj*1e12:g} pF"
    if family == "FDS1010":
        description += f", return {return_ohms/1e6:g} MOhm"
    print(description)
    print(f"  Detector pulse {peaks_mv.min():.3f} to {peaks_mv.max():.3f} mV peak")
    print(f"  Feedback {rms(feedback):.3f}, return {rms(bleed):.3f}, "
          f"amplifier voltage {rms(voltage):.3f}, current {rms(current):.3f} mV RMS")
    # Each column is the same pulse at a different ADC arrival phase.
    templates = np.fft.fft(trace.reshape(-1, osr) * 1000, axis=0)
    frame_count = templates.shape[0]
    for na in dark_currents:
        shot = 1e6 * abs(detector)**2 * (2 * electron * na * 1e-9)
        psd = feedback + bleed + current + voltage + shot
        noise = rms(psd)
        # Fold the two sided noise spectrum through decimation. Remove DC so
        # the ideal matched filter cannot use knowledge of the baseline.
        folded = np.concatenate((psd, psd[-2:0:-1])).reshape(osr, frame_count).sum(axis=0) / 2
        fft_variance = rate * frame_count * folded[1:]
        snr = np.sqrt((abs(templates[1:])**2 / fft_variance[:, None]).sum(axis=0))
        print(f"  {na:g} nA: {noise:.3f} mV RMS, worst phase peak/RMS {peaks_mv.min()/noise:.2f}, "
              f"known-time matched SNR {snr.min():.2f} to {snr.max():.2f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lower-pf", type=float, default=375, help="Measured lower diode capacitance in pF")
    parser.add_argument("--lower-na", type=float, nargs="+", default=[0, 10, 600],
                        help="Lower diode dark currents in nA")
    parser.add_argument("--compare", action="store_true", help="Also compare the previous return, 10 MOhm and alternate shapers")
    args = parser.parse_args()
    if not math.isfinite(args.lower_pf) or args.lower_pf <= 0 or any(
            not math.isfinite(x) or x < 0 for x in args.lower_na):
        parser.error("Capacitance must be positive and dark currents finite and nonnegative")
    pulse_and_noise("FDS100", 0, 24e-12, 10e-6, (0, 1, 20))
    settings = [(3e6, 22e-6)]
    if args.compare:
        settings.extend([(1e6, 22e-6), (10e6, 22e-6), (3e6, 10e-6), (3e6, 47e-6)])
    for resistance, tau in settings:
        pulse_and_noise("FDS1010", resistance, args.lower_pf * 1e-12, tau, args.lower_na)
