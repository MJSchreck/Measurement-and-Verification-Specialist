"""Expected solar PV production with pvlib (PVWatts model), to test a reported PV savings figure.

Weather must come from a file you provide (hourly ghi, dni, dhi, temp_air, wind_speed), for example an
NSRDB TMY or on-site data. With no weather file, clear_sky=True gives an UPPER BOUND only: real output is
lower because of clouds, so a reported value above the clear-sky bound is a red flag, and one below it
proves nothing by itself.
"""
import pandas as pd
import pvlib


def expected_ac_kwh(lat, lon, tz, kw_dc, tilt, azimuth, year=2025, weather=None, clear_sky=False,
                    gamma_pdc=-0.004, dc_ac_ratio=1.2, losses_pct=14.0, albedo=0.2):
    """Annual and monthly AC kWh. weather: DataFrame indexed by local timestamps with ghi, dni, dhi, temp_air."""
    loc = pvlib.location.Location(lat, lon, tz=tz)
    if weather is None:
        if not clear_sky:
            raise ValueError("provide a weather file, or set clear_sky=True for an upper bound")
        idx = pd.date_range(f"{year}-01-01", f"{year}-12-31 23:00", freq="h", tz=tz)
        w = loc.get_clearsky(idx)
        w["temp_air"], w["wind_speed"] = 20.0, 1.0
    else:
        w = weather.copy()
        w.setdefault("wind_speed", 1.0)
    sp = loc.get_solarposition(w.index)
    poa = pvlib.irradiance.get_total_irradiance(tilt, azimuth, sp["apparent_zenith"], sp["azimuth"],
                                                w["dni"], w["ghi"], w["dhi"], albedo=albedo)
    tc = pvlib.temperature.pvsyst_cell(poa["poa_global"], w["temp_air"], w["wind_speed"])
    dc = pvlib.pvsystem.pvwatts_dc(poa["poa_global"], tc, kw_dc * 1000, gamma_pdc) * (1 - losses_pct / 100)
    ac = pvlib.inverter.pvwatts(dc, kw_dc * 1000 / dc_ac_ratio).clip(lower=0) / 1000
    monthly = ac.groupby(ac.index.month).sum()
    return {"annual_kwh": float(ac.sum()), "monthly_kwh": {int(k): float(v) for k, v in monthly.items()},
            "basis": "clear-sky upper bound" if weather is None else "weather file",
            "assumptions": dict(kw_dc=kw_dc, tilt=tilt, azimuth=azimuth, losses_pct=losses_pct, dc_ac_ratio=dc_ac_ratio,
                                gamma_pdc=gamma_pdc)}
