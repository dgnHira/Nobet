"""Salt okunur motor gözlemcisi ve NÖBET arayüz verileri."""
import base64
import csv
import inspect
import json
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import sim

ROOT = Path(__file__).resolve().parent
METHODS = dict(zip(sim.METHODS, ('Sabit rota', 'Rastgele', 'Yalnızca risk', 'Aralıklı risk', 'Yalnızca gözetim yaşı', 'Ağırlıklı toplam', 'Risk ve Gözetim Yaşı', 'NÖBET – Adaptif Gözetim')))
# Başlangıç, alt ve üst sınır, artış, kullanıcı etiketi
ARCHIVE_SCHEMA = 2
FIELDS = {
    "n_drones": (3, 1, 12, 1, "İHA sayısı"),
    "wind_kmh": (30, 0, 90, 1, "Rüzgâr · km/sa"),
    "risk_sigma": (1.0, 0, 3, .1, "Gerçek senaryo risk hatası · σ"),
    "planning_sigma": (1.0, 0, 3, .1, "Planlayıcının varsaydığı risk hatası · σ"),
    "endurance_min": (40, 15, 120, 1, "Batarya · dk"),
    "charge_min": (60, 10, 120, 1, "Şarj · dk"),
    "external_rate": (.0005, 0, .005, .0001, "Dış tespit · hücre/dk"),
    "seed": (0, 0, 999999, 1, "Senaryo tohumu"),
}
DEFAULT = {k:v[0] for k,v in FIELDS.items()} | dict(left="fixed",right="adaptive_nobet")


def validate(raw):
    params = {}
    for k, (_,low,high,step,label) in FIELDS.items():
        value = float(raw[k])
        if not low <= value <= high or abs(value/step-round(value/step))>1e-7:
            raise ValueError(label+" geçerli aralıkta olmalı.")
        params[k] = int(value) if k in ("seed","n_drones") else value
    left, right = raw["left"], raw["right"]
    if left not in METHODS or right not in METHODS or left==right:
        raise ValueError("İki farklı yöntem seçin.")
    return params | dict(left=left, right=right)


def snapshot(local):
    # Çağrılan yordamın hiçbir dizisine yazılmaz. t anından sonraki bilgi alınmaz.
    stats = local["stats"]
    now = local["t"]
    fires = local["fires"]
    detected = [f for f in fires if f["t_det"] is not None]
    state = local["state"].ravel()
    ids = local["fid"].ravel()
    active = np.flatnonzero(state==1)
    count = len(fires)
    n = len(detected)
    if len({f["id"] for f in detected}) != n or any(f["by"] not in ("uav", "external") for f in detected):
        raise ValueError("Tespit kimliği veya kaynağı tutarsız")
    end = now if local["k"]+1 < local["steps"] else local["steps"]*local["dt"]
    return dict(t=int(now),pos=local["pos"].round(4).tolist(),bat=local["bat"].round(3).tolist(),
        mode=["hold" if i in local["held"] else mode for i,mode in enumerate(local["mode"])],
        target=local["target"].tolist(),age=local["age"].astype(int).tolist(),
        fire=active.tolist(),burn=np.flatnonzero(state==2).tolist(),
        known=[int(c) for c in active if fires[ids[c]]["t_det"] is not None],
        block=np.flatnonzero(local["dyn_block"]).tolist(),
        values=[count,n,sum(f["by"]=="uav" for f in detected),count-n,100*n/count if count else None,
                sum((f["t_det"] if f["t_det"] is not None else end)-f["t_ign"] for f in fires)/count if count else None,
                sum(f["area_det"] for f in detected)/n if n else None,int(np.count_nonzero(state)),
                float(stats["age_top"]/(local["k"]+1)),float(stats["energy_min"]),float(stats["flight_km"]),
                stats["airspace_violations"],stats["forced_landings"]])


def observe(cfg,sc,method,seed,planning_sigma=None):
    """Mevcut 10 dk kaydı yanında her 2 dk sonunda salt okunur telemetri."""
    frames=[]
    src,start=inspect.getsourcelines(sim.run)
    anchors=[start+i for i,s in enumerate(src) if s.strip().startswith("if record and k %")]
    if len(anchors)!=1:
        raise RuntimeError("Motor kayıt noktası değişmiş. Arayüz gözlemcisini denetleyin.")
    anchor=anchors[0]
    def step(frame,event,arg):
        if event=="line" and frame.f_lineno==anchor:
            frames.append(snapshot(frame.f_locals))
        return step
    def watch(frame,event,arg):
        if frame.f_code is sim.run.__code__:
            return step
        return None
    previous=sys.gettrace()
    try:
        sys.settrace(watch)
        output=sim.run(cfg,sc,method,seed,record=True,planning_sigma=planning_sigma)
    finally:
        sys.settrace(previous)
    if len(frames)!=int(cfg.sim_hours*60/cfg.dt):
        raise RuntimeError("Eksik telemetri kaydı.")
    r=output["res"]
    # Son gözlemde tam ufuk kullanılır. Alan birimi sabit 1 km² ızgara içindir.
    expected=[r["n_fires"],r["n_det_ext"]+r["n_det_uav"],r["n_det_uav"],r["n_undetected"],
              100*(1-r["n_undetected"]/r["n_fires"]) if r["n_fires"] else np.nan,
              r["mean_delay_censored_min"],r["mean_area_at_detection"],r["burned_cells"],
              r["mean_age_top20_min"],r["energy_min"],r["flight_km"],r["airspace_violations"],r["forced_landings"]]
    np.testing.assert_allclose(np.array(frames[-1]["values"],float),expected,equal_nan=True)
    entries=[]
    assumed=cfg.risk_sigma if planning_sigma is None else planning_sigma
    adjusted=sim.adjusted_risk(sc["lam_hat"],assumed) if method=="adaptive_nobet" else sc["lam_hat"]
    visits={}
    for e in output["audit"]:
        k=e["kind"]
        t=int(e["t"])
        i=int(e["drone"])
        c=int(e.get("cell",-1))
        if k=="visit":
            visits[c]=t
        if k=="dispatch":
            age=t-visits.get(c,0)
            travel=float(np.linalg.norm(sc["centers"][e["start"]]-sc["centers"][c]))/cfg.speed_kmh*60
            entries.append(dict(t=t,kind=k,i=i,c=c,age=age,risk=float(sc["lam_hat"][c]),
                          travel=travel,need=float(e["need"]),bat=float(e["battery"]),
                          effective_risk=float(adjusted[c]),planning_sigma=float(assumed)))
        elif k in ("visit","hold","energy_error","return"):
            if k in ("hold","return") and t>=cfg.dt and frames[int(t/cfg.dt)-1]["mode"][i]==k:
                continue
            entries.append(dict(t=t,kind=k,c=c,i=i))
    for fire in output["fires"]:
        entries.append(dict(t=int(fire["t_ign"]),kind="ign",c=fire["cell"],id=fire["id"]))
        if fire["t_det"] is not None:
            entries.append(dict(t=int(fire["t_det"]),kind=fire["by"],id=fire["id"],area=fire["area_det"]))
    for t,msg in output["log"]:
        if "YANLIS ALARM" in msg:
            entries.append(dict(t=int(t),kind="alarm",i=int(msg[4:6])-1))
    for event in output["events"]:
        if event["status"]!="ignited":
            entries.append(dict(t=int(event["t"]),kind=event["status"],c=event["cell"]))
    return dict(method=method,frames=frames,entries=sorted(entries,key=lambda e:e["t"]),
                scenario=r["scenario_hash"],candidates=r["candidate_hash"])


def simulate(raw):
    p=validate(raw)
    opts={k:p[k] for k in FIELDS if k not in ("seed","planning_sigma")}
    cfg=sim.Config(**opts)
    sc=sim.make_scenario(cfg,p["seed"])
    runs=[observe(cfg,sc,p[k],p["seed"],p["planning_sigma"]) for k in ("left","right")]
    if any(runs[0][k]!=runs[1][k] for k in ("scenario","candidates")):
        raise RuntimeError("Ortak senaryo doğrulanamadı.")
    return dict(params=p,runs=runs,risk=sc["lam_hat"].tolist(),fuel=sc["fuel"].ravel().tolist(),
                restricted=np.flatnonzero(sc["restricted"]).tolist(),station=cfg.station[0]*cfg.n+cfg.station[1],
                dt=cfg.dt,hour=cfg.start_hour,scan=cfg.scan_min,reserve=cfg.reserve_min)


@lru_cache(maxsize=1)
def library():
    data={}
    for key in ["main","statistics","paired","effects","configurations","counts","all_runs"]:
        with (ROOT/"results"/(key+".csv")).open(encoding="utf-8-sig",newline="") as f:
            rows=list(csv.DictReader(f))
        if key in ("statistics","paired","effects"):
            rows=[r for r in rows if key=="paired" and r["metric"]=="total_share" or
                  key=="statistics" and r["experiment"]=="main" or
                  key=="effects" and r["method"]=="hazard_age" and r["metric"]=="total_share"]
        data[key]=rows
    charts=ROOT/"ui"/"charts"
    data["figures"]={p.name:base64.b64encode(p.read_bytes()).decode("ascii")
                     for p in sorted(charts.glob("[0-9]*.png"))}
    data.update(fields=FIELDS,methods=METHODS,defaults=DEFAULT)
    adaptive=ROOT/"results"/"adaptive"
    for key in ("statistics","paired"):
        path=adaptive/(key+".csv")
        data["adaptive_"+key]=list(csv.DictReader(path.open(encoding="utf-8",newline=""))) if path.exists() else []
    with (adaptive/"runs.csv").open(encoding="utf-8-sig",newline="") as file:
        data["adaptive_count"]=sum(1 for _ in csv.DictReader(file))
    fig=charts/"tespit_sigma.png"
    data["adaptive_figure"]=base64.b64encode(fig.read_bytes()).decode("ascii") if fig.exists() else None
    return data


def encode(obj):
    return json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(",",":"))

