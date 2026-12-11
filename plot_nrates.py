import sqlite3
import pandas as pd
import matplotlib.pyplot as plt

# simulation name -> multiplier you applied to the paper's N rates
rates = {"01_Zero_NoCC": 0.0, "N050": 0.5, "N075": 0.75, "02_SpringN_NoCC": 1.0, "N125": 1.25}

con = sqlite3.connect("Exp3_NRates.db")
d = pd.read_sql("SELECT s.Name AS Sim, r.* FROM Report r JOIN _Simulations s ON r.SimulationID = s.ID", con)
con.close()
d["Date"] = pd.to_datetime(d["Clock.Today"])
d["HydroYear"] = d["Date"].dt.year - (d["Date"].dt.month < 9)   # 1 Sep to 31 Aug

yearly = d[d["HydroYear"] <= 2016].groupby(["Sim", "HydroYear"])[["NO3Leached", "Drainage"]].sum()
maize = d[d["Date"].dt.year.isin([2015, 2017])]   # all dates, so the Oct 2017 harvest is included
yld = maize.groupby(["Sim", maize["Date"].dt.year])["MaizeGrain"].max().groupby("Sim").mean() / 0.845 / 1000

t = yearly.groupby("Sim").mean()
t["Yield_Mg_ha"] = yld
t["N_rate"] = [rates[s] * (224 + 274) / 2 for s in t.index]   # mean of the two maize years
t = t.sort_values("N_rate")
print(t.round(1))
t.to_csv("exp3_nrates.csv")

fig, ax = plt.subplots(1, 2, figsize=(10, 4))
ax[0].plot(t["N_rate"], t["NO3Leached"], "o-")
ax[0].set(xlabel="N rate in maize years (kg/ha)", ylabel="Mean annual NO3-N leached (kg/ha)")
ax[1].plot(t["N_rate"], t["Yield_Mg_ha"], "o-")
ax[1].set(xlabel="N rate in maize years (kg/ha)", ylabel="Mean maize yield (Mg/ha)")
plt.tight_layout()
plt.savefig("exp3_nrates.png", dpi=200)
