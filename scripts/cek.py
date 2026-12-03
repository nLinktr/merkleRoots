"""nLink Güven Defteri: günlük kökleri çeker, denetler ve depoya yazar.

- Her kök roots/YYYY/YYYY-MM-DD.json olarak bir kez yazılır, sonra asla değiştirilmez.
  Sunucu geçmiş bir kökü farklı gösterirse alarms/ altına kayıt düşer ve iş kırmızıya döner.
- anchor_digest yerelde yeniden hesaplanır; .ots kanıtının özeti bununla aynı olmalı.
- Ardışık köklerde seq kesintisiz olmalı (bir sonraki günün first_seq'i = öncekinin last_seq + 1).
- Bekleyen .ots kanıtları `ots upgrade` ile Bitcoin onayına yükseltilir.
"""
import hashlib, json, os, pathlib, subprocess, sys, urllib.request

API = os.environ.get("NLINK_API", "https://api.nlink.tr/api")
ROOT = pathlib.Path(__file__).resolve().parent.parent
UA = {"User-Agent": "nlink-merkle-roots/1.0 (+https://github.com/nLinktr/merkleRoots)"}
FIELDS = ["day", "count", "first_seq", "last_seq", "last_hash", "merkle_root", "kr_minted", "kr_spent", "anchor_digest"]
OTS_HEAD = b"\x00OpenTimestamps\x00\x00Proof\x00\xbf\x89\xe2\xe8\x84\xe8\x92\x94\x01\x08"

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()

def digest(r):
    s = f"nl-root-v1|{r['day']}|{r['count']}|{r['first_seq']}|{r['last_seq']}|{r['last_hash']}|{r['merkle_root']}"
    return hashlib.sha256(s.encode()).hexdigest()

def path(day, ext):
    return ROOT / "roots" / day[:4] / f"{day}.{ext}"

alarms = []
data = json.loads(get(f"{API}/universe/trust/roots"))
for r in sorted(data.get("roots", []), key=lambda x: x["day"]):
    day = r["day"]
    rec = {k: r.get(k) for k in FIELDS}
    if not rec["anchor_digest"]:
        print(f"{day}: özet henüz yok, atlandı")
        continue
    if digest(rec) != rec["anchor_digest"]:
        alarms.append(f"{day}: anchor_digest alanlardan yeniden hesaplanan özetle uyuşmuyor")
        continue
    p = path(day, "json")
    if p.exists():
        old = json.loads(p.read_text(encoding="utf-8"))
        if old != rec:
            alarms.append(f"{day}: sunucunun gösterdiği kök depodaki kayıttan farklı\n  depo:  {json.dumps(old, sort_keys=True)}\n  sunucu: {json.dumps(rec, sort_keys=True)}")
    else:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{day}: yeni kök yazıldı")
    o = path(day, "ots")
    if r.get("ots") and not o.exists():
        b = get(f"{API}/universe/trust/roots/{day}/ots")
        if b[:33] != OTS_HEAD or b[33:65].hex() != rec["anchor_digest"]:
            alarms.append(f"{day}: .ots kanıtı bu günün özetine ait değil")
        else:
            o.write_bytes(b)
            print(f"{day}: .ots kanıtı indirildi")

# seq sürekliliği (depodaki bütün kökler üzerinden)
prev = None
for p in sorted((ROOT / "roots").glob("*/*.json")):
    r = json.loads(p.read_text(encoding="utf-8"))
    if prev and r["first_seq"] != prev["last_seq"] + 1:
        alarms.append(f"{r['day']}: seq boşluğu ({prev['day']} son {prev['last_seq']}, {r['day']} ilk {r['first_seq']})")
    prev = r

# bekleyen kanıtları Bitcoin onayına yükselt (onay gelmediyse dosya değişmez)
for o in sorted((ROOT / "roots").glob("*/*.ots")):
    info = subprocess.run(["ots", "info", str(o)], capture_output=True, text=True).stdout
    if "BitcoinBlockHeaderAttestation" in info:
        continue
    subprocess.run(["ots", "upgrade", str(o)], capture_output=True, text=True)
    bak = o.with_suffix(".ots.bak")
    if bak.exists():
        bak.unlink()
        print(f"{o.name}: Bitcoin onayına yükseltildi")

if alarms:
    a = ROOT / "alarms"
    a.mkdir(exist_ok=True)
    from datetime import datetime, timezone
    (a / f"{datetime.now(timezone.utc):%Y-%m-%dT%H%M%SZ}.txt").write_text("\n".join(alarms) + "\n", encoding="utf-8")
    print("ALARM:\n" + "\n".join(alarms))
    sys.exit(1)
print("tamam")
