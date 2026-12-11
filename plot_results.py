import os, sqlite3
import pandas as pd
import matplotlib.pyplot as plt

def load(db, table):
    con = sqlite3.connect(db)
    df = pd.read_sql(f'SELECT s.Name AS Sim, r.* FROM "{table}" r JOIN _Simulations s ON r.SimulationID = s.ID', con)
    con.close()
    df["Date"] = pd.to_datetime(df["Clock.Today"])
    return df.sort_values(["Sim", "Date"])

db = "Exp1_RootShoot_Decomposition.db"
if os.path.exists(db):
    d = load(db, "Report")
    d["MineralN"] = d["NO3"] + d["NH4"]
    w = d.pivot(index="Date", columns="Sim", values="MineralN")
    added = {"02_Shoots_CN16": 2000 * 0.4 / 16, "03_Roots_CN31": 1000 * 0.4 / 31}   # kg N/ha added
    pct = pd.DataFrame({k: 100 * (w[k] - w["01_Control"]) / n for k, n in added.items()})
    pct.index = (pct.index - pct.index[0]).days
    ax = pct.plot(figsize=(8, 4.5))
    ax.scatter([120, 120], [16.3, 8.3], c=["C0", "C1"], marker="x", s=80)
    ax.set(xlabel="Days after incorporation", ylabel="Added residue N found as mineral N (%)",
           title="APSIM (lines) vs Roth et al. 2023 at day 120 (crosses)")
    plt.tight_layout(); plt.savefig("exp1_mineral_N.png", dpi=200); plt.close()
    print("\nExp 1, % of added residue N in the mineral pool at the end:\n", pct.iloc[-1].round(1))

db = "Exp2_NTiming_CoverCrop.db"
if os.path.exists(db):
    d = load(db, "Report")
    d["HydroYear"] = d["Date"].dt.year - (d["Date"].dt.month < 9)     # 1 Sep to 31 Aug
    d = d[d["HydroYear"] <= 2016]
    leach = d.groupby(["Sim", "HydroYear"])["NO3Leached"].sum().unstack()

    d["CropYear"] = d["Date"].dt.year
    full = load(db, "Report")
    full["CropYear"] = full["Date"].dt.year
    g = full.groupby(["Sim", "CropYear"])[["MaizeGrain", "SoybeanGrain"]].max()
    yld = pd.DataFrame({                      # Mg/ha at market moisture
        "Maize2015": g.xs(2015, level=1)["MaizeGrain"] / 0.845 / 1000,
        "Soybean2016": g.xs(2016, level=1)["SoybeanGrain"] / 0.870 / 1000,
        "Maize2017": g.xs(2017, level=1)["MaizeGrain"] / 0.845 / 1000})

    # Measured values from Ruffatti et al. (2019), yield and tile NO3-N load tables
    names = ["01_Zero_NoCC", "02_SpringN_NoCC", "03_FallN_NoCC", "04_SpringN_CC", "05_FallN_CC"]
    obs_y = pd.DataFrame([[4.59, 3.97, 5.32], [13.19, 4.07, 13.91], [12.76, 3.96, 13.77],
                          [12.28, 3.90, 11.41], [12.74, 3.77, 10.69]], index=names, columns=yld.columns)
    obs_l = pd.DataFrame([[44.71, 58.29, 42.32], [40.73, 63.83, 42.32], [42.45, 38.46, 36.18],
                          [36.04, 25.85, 15.12], [37.51, 19.35, 13.81]], index=names, columns=[2014, 2015, 2016])
    print("\nSimulated yield (Mg/ha):\n", yld.round(2), "\n\nMeasured:\n", obs_y)
    print("\nSimulated NO3-N leached (kg/ha):\n", leach.round(1), "\n\nMeasured tile load:\n", obs_l)
    yld.to_csv("exp2_yield.csv"); leach.to_csv("exp2_leaching.csv")

    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5), sharey=False)
    for a, x, y, t in [(ax[0], leach.mean(axis=1), yld[["Maize2015", "Maize2017"]].mean(axis=1), "APSIM"),
                       (ax[1], obs_l.mean(axis=1), obs_y[["Maize2015", "Maize2017"]].mean(axis=1), "Measured (2019 paper)")]:
        for n in names:
            a.scatter(x[n], y[n], s=70); a.annotate(n[3:], (x[n], y[n]), fontsize=8)
        a.set(title=t, xlabel="Mean annual NO3-N loss (kg/ha)", ylabel="Mean maize yield (Mg/ha)")
        a.margins(0.2)
    plt.tight_layout(); plt.savefig("exp2_tradeoff.png", dpi=200)
