"""
NÖBET AI - simulation engine
=================================
Zaman adimli (dt dakika), ajan tabanli orman yangini gozetim simulasyonu.

Kisaca:
  * Orman n x n hucre (varsayilan 10x10, hucre = 1 km2 -> 100 km2).
  * Yangin ciksa da cikmasa da planlayici yangini onceden bilmez. Ateslemeler
    "gercek tehlike" haritasindan, planlayici ise bozulmus (gurultulu) bir
    "tahmini risk" haritasindan beslenir -> risk modeli hatali olabilir.
  * Yayilim: hucresel otomat (ruzgar, egim, yakit, kuruluk).
  * Ajanlar: bataryasi, sarj istasyonu, guvenli donus rezervi olan IHA'lar.
  * Politikalar (7): fixed, random, risk_only, risk_interval, age_only, weighted_sum, hazard_age.
  * Ayni seed -> ayni orman, ayni hava, ayni ates zarlari (ortak rastgele sayilar).

Tum sayisal degerler ORNEK senaryo parametreleridir, dogrulanmis bir IHA
modelinin ozellikleri degildir.
"""
from dataclasses import dataclass, replace
import numpy as np
from functools import lru_cache
from hashlib import sha256


@lru_cache(maxsize=65536)
def route_mask(n, start, end):
    # Supercover: include both side cells even at an exact corner.
    r, c = divmod(int(start), n)
    y, x = divmod(int(end), n)
    dr, dc = abs(y-r), abs(x-c)
    sr, sc = (1 if y > r else -1), (1 if x > c else -1)
    mask = 1 << (r*n+c)
    i = j = 0
    while i < dr or j < dc:
        a, b = (2*i+1)*dc, (2*j+1)*dr
        if a == b:
            mask |= (1 << ((r+sr)*n+c)) | (1 << (r*n+c+sc))
        if a <= b:
            r += sr
            i += 1
        if b <= a:
            c += sc
            j += 1
        mask |= 1 << (r*n+c)
    return mask


def segment_blocked(a, b, n, forbidden):
    """Independent closed-box intersection check in cell coordinates."""
    r0, c0 = a
    r1, c1 = b
    for r in range(max(0, int(np.ceil(min(r0,r1)))-1), min(n, int(max(r0,r1))+1)):
        for c in range(max(0, int(np.ceil(min(c0,c1)))-1), min(n, int(max(c0,c1))+1)):
            if not (forbidden & (1 << (r*n+c))):
                continue
            lo, hi = 0., 1.
            for start, end, edge in ((r0,r1,r), (c0,c1,c)):
                if start == end:
                    continue
                x, y = (edge-start)/(end-start), (edge+1-start)/(end-start)
                lo, hi = max(lo,min(x,y)), min(hi,max(x,y))
            if lo <= hi + 1e-12:
                return True
    return False


def bits(block):
    return sum(1 << int(c) for c in np.flatnonzero(block))


def select_target(method, feasible, risk, age, cost, snake, cursor, rng):
    # Only public planning inputs, never the scenario or fire state.
    if not feasible.any():
        return None, cursor
    if method == "fixed":
        for j in range(len(snake)):
            c = snake[(cursor+j) % len(snake)]
            if feasible[c]:
                return c, (cursor+j+1) % len(snake)
    if method == "random":
        return int(rng.choice(np.flatnonzero(feasible))), cursor
    if method in ("risk_only", "risk_interval"):
        value = risk * 1000
    elif method == "age_only":
        value = age
    elif method == "weighted_sum":
        value = 0.65*risk/risk.max() + 0.35*np.minimum(age, 360)/360
    elif method in ("hazard_age", "adaptive_nobet"):
        value = risk * age * 1000
    else:
        raise ValueError(method)
    return int(np.argmax(np.where(feasible, value/cost, -1))), cursor


def spread_sources(burning, fid, probabilities, draw, source_draw):
    # Independent edge hazards. Conditional on ignition, the first
    # exponential clock wins with probability h_i / sum(h).
    total = np.zeros(burning.shape)
    sources = []
    for h, (dr, dc) in zip(probabilities, OFFS):
        total += h * shift(burning, dr, dc)
        sources.append(total.copy())
    newly = draw < -np.expm1(-total)
    owner = np.full_like(fid, -1)
    if newly.any():
        r, c = np.nonzero(newly)
        threshold = source_draw[r, c] * total[r, c]
        idx = (np.array(sources)[:, r, c] <= threshold).sum(axis=0)
        dy, dx = np.array(OFFS)[idx].T
        owner[r, c] = fid[r-dy, c-dx]
    return newly, owner


OFFS = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
LEGACY_METHODS = ["fixed", "random", "risk_only", "risk_interval", "age_only", "weighted_sum", "hazard_age"]
METHODS = LEGACY_METHODS + ["adaptive_nobet"]
METHOD_LABEL = {
    "fixed": "Sabit rota (geleneksel)",
    "random": "Rastgele",
    "risk_only": "Yalnizca risk",
    "risk_interval": "Risk (minimum ziyaret aralığı)",
    "age_only": "Yalnizca gozetim yasi",
    "weighted_sum": "Agirlikli toplam (0.65/0.35)",
    "hazard_age": "NÖBET (tehlike x yas)",
    "adaptive_nobet": "NÖBET 2.0 (belirsizliğe uyarlanmış)",
}


@dataclass(frozen=True)
class Config:
    n: int = 10                  # n x n hucre
    cell_km: float = 1.0
    n_drones: int = 3
    speed_kmh: float = 45.0
    endurance_min: float = 40.0
    charge_min: float = 60.0
    reserve_min: float = 5.0     # guvenli donus rezervi
    scan_min: float = 3.0
    verify_min: float = 8.0      # yanlis alarm dogrulama suresi
    p_detect: float = 0.90       # yanan hucreyi tararken tespit olasiligi
    p_false: float = 0.03        # bos hucrede yanlis alarm olasiligi
    sim_hours: float = 24.0
    start_hour: float = 6.0
    dt: float = 2.0
    ign_per_day: float = 10.0    # beklenen toplam atesleme / gun (tum alan)
    wind_kmh: float = 30.0
    p_spread: float = 0.004       # komsu hucreye adim basina temel yayilim olasiligi
    burn_min: float = 120.0       # bir hucrenin yanma suresi
    external_rate: float = 0.0005  # kule/ihbar gibi diger tespitler (yanan hucre basina /dk)
    min_revisit_min: float = 60.0
    response_min: float = 20.0   # tespitten sonra mudahale suresi
    risk_sigma: float = 1.0      # tahmini riskteki log-normal hata
    airspace: bool = True        # yasak bolge + insanli ucak guvenlik alani
    station: tuple = (5, 0)      # (satir, sutun) sarj istasyonu hucresi


def shift(a, dr, dc, fill=0):
    """out[i, j] = a[i-dr, j-dc]"""
    n = a.shape[0]
    out = np.full_like(a, fill)
    r_o = slice(max(dr, 0), n + min(dr, 0))
    r_i = slice(max(-dr, 0), n + min(-dr, 0))
    c_o = slice(max(dc, 0), n + min(dc, 0))
    c_i = slice(max(-dc, 0), n + min(-dc, 0))
    out[r_o, c_o] = a[r_i, c_i]
    return out


def smooth(rng, n, passes=3):
    a = rng.random((n, n))
    for _ in range(passes):
        p = np.pad(a, 1, mode="edge")
        a = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] + 2 * p[1:-1, 1:-1]) / 6
    return (a - a.min()) / (a.max() - a.min() + 1e-9)


def diurnal(h):
    h = np.asarray(h, dtype=float) % 24
    return 0.15 + 0.85 * np.maximum(0.0, np.sin(np.pi * (h - 9) / 12))


MEAN_D = float(diurnal(np.arange(0, 24, 0.05)).mean())


def make_scenario(cfg: Config, seed: int):
    """Orman, hava, gercek tehlike, tahmini risk ve ortak rastgele sayilar."""
    n = cfg.n
    N = n * n
    rng = np.random.default_rng(10_000 + seed)
    fuel = 0.4 + 0.6 * smooth(rng, n, 3)
    dry = 0.4 + 0.6 * smooth(rng, n, 3)
    elev = 600.0 * smooth(rng, n, 4)

    rr, cc = np.mgrid[0:n, 0:n]
    pts = np.stack([rr.ravel() + 0.5, cc.ravel() + 0.5], 1)
    # yol (rastgele dogrusal) + yerlesim noktasi -> insan kaynakli atesleme
    r0, r1 = rng.uniform(1, n - 1, 2)
    t = np.linspace(0, 1, 60)
    road = np.stack([r0 + (r1 - r0) * t, t * n], 1)
    d_road = np.min(np.hypot(pts[:, None, 0] - road[None, :, 0], pts[:, None, 1] - road[None, :, 1]), 1)
    sett = rng.uniform(1, n - 1, 2)
    d_sett = np.hypot(pts[:, 0] - sett[0], pts[:, 1] - sett[1])
    human = (1 + 3 * np.exp(-d_road / 1.2) + 4 * np.exp(-d_sett / 1.5)).reshape(n, n)

    lam = fuel * dry * human
    share = lam / lam.sum()                       # gercek atesleme payi
    hz_base = share * cfg.ign_per_day / 1440.0 * cfg.dt / MEAN_D  # adim basina, diurnal = 1

    # planlayicinin gordugu tahmini risk (log-normal hatali)
    rng_n = np.random.default_rng(20_000 + seed)
    eps = rng_n.normal(size=(n, n))
    lam_hat = share * np.exp(cfg.risk_sigma * eps)
    lam_hat = lam_hat / lam_hat.sum()

    # ruzgar yonu ve yayilim olasiliklari (hedef hucre bazinda, 8 yon)
    wdir = rng.uniform(0, 2 * np.pi)
    wvec = np.array([np.cos(wdir), np.sin(wdir)])
    P = []
    for dr, dc in OFFS:
        dist = np.hypot(dr, dc)
        u = np.array([dr, dc]) / dist
        wf = np.exp(1.2 * (cfg.wind_kmh / 30.0) * float(u @ wvec))
        dz = np.clip(elev - shift(elev, dr, dc, fill=0.0), -300, 300)
        sf = np.exp(0.008 * dz / (dist * cfg.cell_km))
        p = cfg.p_spread * fuel * dry * (0.7 if dr and dc else 1.0) * wf * sf
        P.append(1 - (1 - np.clip(p, 0, 0.6)) ** (cfg.dt / 2.0))

    # yasak hava sahasi (havalimani benzeri 2x2 blok)
    restricted = np.zeros((n, n), bool)
    if cfg.airspace:
        st = cfg.station
        for _ in range(50):
            r, c = rng.integers(0, n - 1, 2)
            blk = np.zeros((n, n), bool)
            blk[r:r + 2, c:c + 2] = True
            if not blk[st[0], st[1]] and abs(r - st[0]) + abs(c - st[1]) > 3:
                restricted = blk
                break

    steps = int(cfg.sim_hours * 60 / cfg.dt)
    rngu = np.random.default_rng(30_000 + seed)
    rnd = dict(
        spread=rngu.random((steps, n, n)),
        ign=rngu.random((steps, n, n)),
        ext=rngu.random((steps, 400)),
    )
    # Preserve the original environmental draws. Independent source lottery.
    rnd["source"] = np.random.default_rng(60_000 + seed).random((steps, n, n))
    hours = cfg.start_hour + np.arange(steps)*cfg.dt/60
    candidates = tuple((int(k), int(r*n+c)) for k,r,c in
                       np.argwhere(rnd.pop("ign") < diurnal(hours)[:,None,None]*hz_base))
    if len(candidates) > rnd["ext"].shape[1]:
        rnd["ext"] = np.random.default_rng(70_000+seed).random((steps,len(candidates)))
    centers = (pts * cfg.cell_km)
    snake = []
    for r in range(n):
        cols = range(n) if r % 2 == 0 else range(n - 1, -1, -1)
        snake += [r * n + c for c in cols]
    return dict(candidates=candidates, fuel=fuel, dry=dry, elev=elev, human=human, share=share, hz_base=hz_base,
                lam_hat=lam_hat.ravel(), P=P, restricted=restricted, rnd=rnd, centers=centers,
                snake=snake, wdir=wdir, top20=(share.ravel() >= np.quantile(share, 0.8)))


def dilate(mask):
    p = np.pad(mask, 1)
    out = np.zeros_like(mask)
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            out |= p[1 + dr:1 + dr + mask.shape[0], 1 + dc:1 + dc + mask.shape[1]]
    return out


def adjusted_risk(risk, planning_sigma):
    """Blend normalized public risk with a uniform prior as uncertainty grows.
    The uncertainty is supplied externally; never inferred from hidden fires.
    1/(1+sigma**2) is an uncalibrated monotone reliability assumption.
    """
    sigma = float(planning_sigma)
    if not np.isfinite(sigma) or sigma < 0:
        raise ValueError("planning_sigma must be finite and nonnegative")
    risk = np.asarray(risk, dtype=float)
    weight = 1 / (1 + sigma ** 2)
    return weight * risk + (1 - weight) / risk.size


def run(cfg: Config, scen, method: str, seed: int, record: bool = False,
        planning_sigma=None):
    n = cfg.n
    N = n * n
    D = cfg.n_drones
    dt = cfg.dt
    steps = int(cfg.sim_hours * 60 / dt)
    vel = cfg.speed_kmh / 60.0 * 1.0               # km / dk
    k_e = 1.0 + 0.004 * cfg.wind_kmh               # ruzgarda enerji carpani
    centers = scen["centers"]
    st_cell = cfg.station[0] * n + cfg.station[1]
    st_pos = centers[st_cell].copy()
    d_st = np.hypot(centers[:, 0] - st_pos[0], centers[:, 1] - st_pos[1])
    static_block = scen["restricted"].ravel()
    lam_hat = scen["lam_hat"]
    # Default uses scenario-provided uncertainty metadata, an explicit assumption;
    # controlled mismatch experiments may override it without changing the environment.
    planning_sigma = cfg.risk_sigma if planning_sigma is None else planning_sigma
    planning_risk = adjusted_risk(lam_hat, planning_sigma) if method == "adaptive_nobet" else lam_hat
    snake = scen["snake"]
    rnd = scen["rnd"]
    P = scen["P"]
    hazards = [-np.log1p(-p) for p in P]
    candidates = scen["candidates"]
    schedule = {}
    for event, (step, cell) in enumerate(candidates):
        schedule.setdefault(step, []).append((event, cell))
    events = []
    audit = []
    static_bits = bits(static_block)
    origin = [st_cell]*D
    home = [route_mask(n, c, st_cell) for c in range(N)]
    env = sha256(repr((cfg, scen["wdir"], candidates)).encode())
    for arr in (scen["fuel"], scen["dry"], scen["elev"], scen["human"],
                scen["share"], lam_hat, static_block, *P, *rnd.values()):
        env.update(arr.tobytes())
    top20 = scen["top20"]
    rng_det = np.random.default_rng(40_000 + seed)
    rng_pol = np.random.default_rng(50_000 + seed)

    state = np.zeros((n, n), np.int8)               # 0 normal, 1 yaniyor, 2 yandi
    fid = np.full((n, n), -1, np.int16)
    ign_t = np.zeros((n, n))
    fire_sup = np.full(N, np.inf)
    fires = []
    last_visit = np.zeros(N)

    pos = np.tile(st_pos, (D, 1))
    bat = np.full(D, cfg.endurance_min, dtype=float)
    mode = ["idle"] * D
    timer = np.zeros(D)
    arrival_offset = np.zeros(D)
    target = np.full(D, -1)
    ptr = [int(i * N / D) for i in range(D)]

    stats = dict(energy_errors=0, airspace_violations=0, hold_steps=0,
                 scan_energy=0.0, verify_energy=0.0, flight_km=0.0, energy_min=0.0, scans=0, false_alarms=0, missed_scans=0,
                 forced_landings=0, age_top=0.0, age_all=0.0, max_age=0.0, min_batt=cfg.endurance_min)
    log = []
    frames = []
    dyn_block = np.zeros(N, bool)

    def ground_error(i, t, required):
        stats["energy_errors"] += 1
        stats["forced_landings"] += 1
        mode[i] = "grounded"
        target[i] = -1
        audit.append(dict(kind="energy_error", t=t, drone=i, battery=bat[i],
                          required=required))

    def detect(f, t, by, drone=None):
        fr = fires[f]
        fr["t_det"] = t
        fr["by"] = by
        fr["area_det"] = int(((fid == f) & (state == 1)).sum())
        fire_sup[f] = t + cfg.response_min
        if record:
            who = f"IHA-{drone + 1:02d}" if drone is not None else "dis kaynak (kule/ihbar)"
            log.append((t, f"YANGIN TESPIT: yangin #{f} {who} tarafindan, "
                           f"ateslemeden {t - fr['t_ign']:.0f} dk sonra (alan {fr['area_det']} hucre)."))

    def choose(i, t):
        blocked = static_block | dyn_block
        taken = np.zeros(N, bool)
        for j in range(D):
            if j != i and target[j] >= 0 and mode[j] in ("fly", "scan", "verify"):
                taken[target[j]] = True
        d = np.hypot(centers[:, 0] - pos[i, 0], centers[:, 1] - pos[i, 1])
        tt = d / vel
        need = (tt + cfg.scan_min + d_st / vel) * k_e + cfg.reserve_min
        feas = (~blocked) & (~taken) & (need <= bat[i]) & (d > 1e-9)
        if method == "risk_interval":
            feas &= (last_visit == 0) | (t - last_visit >= cfg.min_revisit_min)
        for cell in np.flatnonzero(feas):
            c = int(cell)
            if (home[c] | route_mask(n, origin[i], c)) & forbidden:
                feas[c] = False
        age = t - last_visit
        c, ptr[i] = select_target(method, feas, planning_risk, age, tt + cfg.scan_min,
                                  snake, ptr[i], rng_pol)
        if c is None:
            return None, None
        if record:
            audit.append(dict(kind="dispatch", t=t, drone=i, start=origin[i], cell=c,
                              battery=bat[i], need=need[c], forbidden=forbidden))
        why = None
        if record:
            why = (f"hucre {c // n},{c % n}: risk(tahmini)={lam_hat[c] * 100:.2f}%, "
                   f"son kontrol {age[c]:.0f} dk once, yol {tt[c]:.1f} dk, "
                   f"batarya yeterli (kalan {bat[i]:.0f} dk, donus rezervi dahil)")
            if method == "adaptive_nobet":
                why += f", uyarlanmis risk={planning_risk[c]*100:.3f}%, belirsizlik={planning_sigma:.2f}"
        return c, why

    for k in range(steps):
        held = set()
        t = k * dt

        # ---------------- yangin dinamigi ----------------
        burning = state == 1
        if burning.any():
            done = burning & ((t - ign_t) >= cfg.burn_min)
            fsafe = np.where(fid >= 0, fid, 0)
            sup = burning & (fid >= 0) & (fire_sup[fsafe] <= t)
            state[done | sup] = 2
            burning = state == 1
        if burning.any():
            newly, fsrc = spread_sources(burning, fid, hazards, rnd["spread"][k], rnd["source"][k])
            newly &= state == 0
            if newly.any():
                state[newly] = 1
                fid[newly] = fsrc[newly]
                ign_t[newly] = t
        for event, cell in schedule.get(k, ()):
            r, c = divmod(cell, n)
            status = ("ignited", "burning", "spent")[state[r, c]]
            events.append(dict(candidate=event, t=t, cell=cell, status=status))
            if state[r, c] != 0:
                continue
            f = len(fires)
            fires.append(dict(id=f, candidate=event, t_ign=t, cell=cell, t_det=None,
                              by=None, area_det=None, out=False))
            state[r, c] = 1
            fid[r, c] = f
            ign_t[r, c] = t
            if record:
                log.append((t, f"Atesleme: yangin #{f} hucre {r},{c} (planlayici bilmiyor)."))

        # dis kaynakli tespit (kule/ihbar) - tum yontemlerde ayni
        undet = [fr for fr in fires if fr["t_det"] is None and not fr["out"]]
        if undet:
            cnt = np.bincount(fid[state == 1], minlength=len(fires) + 1)
            for fr in undet:
                nb = cnt[fr["id"]]
                if nb == 0:
                    fr["out"] = True
                    continue
                if rnd["ext"][k, fr["candidate"]] < 1 - np.exp(-cfg.external_rate * nb * dt):
                    detect(fr["id"], t, "external")

        # insanli ucak guvenlik alani (tespit edilmis aktif yanginlarin 1 hucre cevresi)
        dyn_block = np.zeros(N, bool)
        if cfg.airspace:
            act = [fr["id"] for fr in fires if fr["t_det"] is not None and fire_sup[fr["id"]] > t]
            if act:
                m = np.isin(fid, act) & (state > 0)
                dyn_block = dilate(m).ravel()

        forbidden = static_bits | bits(dyn_block)
        # ---------------- IHA'lar ----------------
        for i in range(D):
            if mode[i] == "grounded":
                continue
            if mode[i] == "charge":
                timer[i] -= dt
                if timer[i] <= 0:
                    bat[i] = cfg.endurance_min
                    mode[i] = "idle"
                else:
                    continue
            if mode[i] == "idle":
                tgt, why = choose(i, t)
                if tgt is None:
                    if np.hypot(*(pos[i] - st_pos)) > 1e-6:
                        mode[i] = "return"
                        target[i] = st_cell
                        if record:
                            log.append((t, f"IHA-{i + 1:02d}: uygun gorev yok / batarya yetersiz -> sarj istasyonuna donuyor."))
                    elif bat[i] < 0.98 * cfg.endurance_min:
                        mode[i] = "charge"
                        timer[i] = cfg.charge_min * (1 - bat[i] / cfg.endurance_min)
                        continue
                    else:
                        continue
                else:
                    mode[i] = "fly"
                    target[i] = tgt
                    if record and why:
                        log.append((t, f"IHA-{i + 1:02d} -> {why}"))
            dest = int(target[i])
            path = route_mask(n, origin[i], dest)
            if (path | home[dest]) & forbidden:
                # Ground suspension at the current point, no airborne loiter.
                held.add(i)
                stats["hold_steps"] += 1
                if record:
                    audit.append(dict(kind="hold", t=t, drone=i, cell=dest))
                continue
            remaining = (np.linalg.norm(centers[dest]-pos[i])/vel +
                         d_st[dest]/vel)
            if mode[i] == "fly":
                remaining += cfg.scan_min
            elif mode[i] in ("scan", "verify"):
                remaining += timer[i]
            budget = remaining*k_e + cfg.reserve_min
            if bat[i]+1e-9 < budget:
                ground_error(i, t, budget)
                continue
            if mode[i] in ("fly", "return"):
                tp = centers[dest]
                if record:
                    audit.append(dict(kind=mode[i], t=t, drone=i, start=origin[i], cell=dest,
                                      forbidden=forbidden))
                previous = pos[i].copy()
                v = tp - pos[i]
                dist = float(np.hypot(*v))
                step = vel * dt
                if dist <= step:
                    pos[i] = tp
                    stats["flight_km"] += dist
                    used = dist / vel * k_e
                    arrived = True
                else:
                    pos[i] = pos[i] + v / dist * step
                    stats["flight_km"] += step
                    used = dt * k_e
                    arrived = False
                if segment_blocked(previous/cfg.cell_km, pos[i]/cfg.cell_km, n, forbidden):
                    stats["airspace_violations"] += 1
                    raise RuntimeError(f"Blocked flight at {t}, drone {i}")
                bat[i] -= used
                stats["energy_min"] += used
                if arrived:
                    origin[i] = dest
                    if mode[i] == "fly":
                        mode[i] = "scan"
                        timer[i] = cfg.scan_min
                        # Next observation can use only the part of this tick after arrival.
                        arrival_offset[i] = dist / vel
                    else:
                        mode[i] = "idle"
                        target[i] = -1
                        if bat[i] < 0.98 * cfg.endurance_min:
                            mode[i] = "charge"
                            timer[i] = cfg.charge_min * (1 - bat[i] / cfg.endurance_min)
            elif mode[i] in ("scan", "verify"):
                duration = min(max(0., dt - arrival_offset[i]), timer[i])
                arrival_offset[i] = 0.
                used = duration * k_e
                bat[i] -= used
                stats["energy_min"] += used
                stats[mode[i] + "_energy"] += used
                timer[i] -= duration
                if timer[i] <= 1e-10:
                    if mode[i] == "verify":
                        mode[i] = "idle"
                        target[i] = -1
                    else:
                        c = int(target[i])
                        r, cx = divmod(c, n)
                        stats["scans"] += 1
                        if record:
                            audit.append(dict(kind="visit", drone=i, t=t, cell=c))
                        last_visit[c] = t
                        f = int(fid[r, cx])
                        fault = False
                        if state[r, cx] == 1 and f >= 0:
                            if fires[f]["t_det"] is None:
                                if rng_det.random() < cfg.p_detect:
                                    detect(f, t, "uav", drone=i)
                                    if cfg.airspace:
                                        dyn_block |= dilate(fid == f).ravel()
                                        forbidden = static_bits | bits(dyn_block)
                                else:
                                    stats["missed_scans"] += 1
                        elif rng_det.random() < cfg.p_false:
                            stats["false_alarms"] += 1
                            # dogrulama ancak guvenli donus enerjisi kalirsa yapilir
                            fault = (d_st[c] / vel + cfg.verify_min) * k_e + cfg.reserve_min <= bat[i]
                            if record and fault:
                                log.append((t, f"IHA-{i + 1:02d}: hucre {r},{cx} icin YANLIS ALARM, {cfg.verify_min:.0f} dk dogrulama."))
                        if fault:
                            mode[i] = "verify"
                            timer[i] = cfg.verify_min
                        else:
                            mode[i] = "idle"
                            target[i] = -1
            return_need = np.hypot(*(pos[i]-st_pos))/vel*k_e + cfg.reserve_min
            if bat[i] < 0 or bat[i]+1e-9 < return_need:
                ground_error(i, t, return_need)
            stats["min_batt"] = min(stats["min_batt"], bat[i])

        # ---------------- olcumler ----------------
        age = t - last_visit
        ok = ~static_block
        stats["age_top"] += age[top20 & ok].mean()
        stats["age_all"] += age[ok].mean()
        stats["max_age"] = max(stats["max_age"], age[ok].max())

        if record and k % 5 == 0:
            frames.append(dict(t=t, state=state.copy(), pos=pos.copy(), mode=["hold" if i in held else mode[i] for i in range(D)], target=target.copy(),
                               age=age.reshape(n, n).copy(), bat=bat.copy(), block=dyn_block.reshape(n, n).copy()))

    # ---------------- ozet ----------------
    horizon = steps * dt
    for fr in fires:
        fr["delay_censored_min"] = (horizon if fr["t_det"] is None else fr["t_det"]) - fr["t_ign"]
        fr["area_end"] = int(((fid == fr["id"]) & (state > 0)).sum())
    delays = [fr["delay_censored_min"] for fr in fires]
    uav_delays = [fr["t_det"] - fr["t_ign"] for fr in fires if fr["by"] == "uav"]
    areas_det = [fr["area_det"] * cfg.cell_km**2 for fr in fires if fr["t_det"] is not None]
    res = dict(
        method=method, seed=seed,
        mean_area_at_detection=float(np.mean(areas_det)) if areas_det else np.nan,
        mean_delay_censored_min=float(np.mean(delays)) if delays else np.nan,
        uav_share=(sum(fr["by"] == "uav" for fr in fires) / len(fires)) if fires else np.nan,
        mean_age_top20_min=stats["age_top"] / steps,
        mean_age_all_min=stats["age_all"] / steps,
        scenario_hash=env.hexdigest(), candidate_hash=sha256(repr(candidates).encode()).hexdigest(),
        n_candidates=len(events), n_blocked=len(events)-len(fires),
        min_batt=stats["min_batt"], energy_errors=stats["energy_errors"],
        airspace_violations=stats["airspace_violations"], hold_steps=stats["hold_steps"],
        scan_energy=stats["scan_energy"], verify_energy=stats["verify_energy"],
        n_fires=len(fires),
        n_det_uav=sum(fr["by"] == "uav" for fr in fires),
        n_det_ext=sum(fr["by"] == "external" for fr in fires),
        n_undetected=sum(fr["t_det"] is None for fr in fires),
        mean_delay_uav_min=float(np.mean(uav_delays)) if uav_delays else np.nan,
        max_area_at_detection=max(areas_det) if areas_det else np.nan,
        burned_cells=int((state > 0).sum()),
        flight_km=stats["flight_km"], energy_min=stats["energy_min"], scans=stats["scans"],
        false_alarms=stats["false_alarms"], missed_scans=stats["missed_scans"],
        forced_landings=stats["forced_landings"],
        max_age_min=stats["max_age"],
    )
    out = dict(res=res, fires=fires, events=events, audit=audit)
    if record:
        out.update(frames=frames, log=sorted(log, key=lambda x: x[0]), final_state=state.copy(), owners=fid.copy())
    return out
