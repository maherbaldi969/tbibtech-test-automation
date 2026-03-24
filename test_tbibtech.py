"""
╔══════════════════════════════════════════════════════════════════╗
║      🦷 TbibTech - Suite de Tests Automatisés  v2.0            ║
║      Site : https://baldiweb.xyz/rendez-vous                   ║
╚══════════════════════════════════════════════════════════════════╝

Installation :
    pip install selenium faker requests

Exécution :
    python test_tbibtech.py
"""

import time, random, threading, json, os
from datetime import datetime, timedelta
from dataclasses import dataclass
from typing import List

import requests
from faker import Faker
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import (
    NoSuchElementException, ElementClickInterceptedException, TimeoutException
)

# ═══════════════════════════════════════════════════════════════
# CONFIG
# ═══════════════════════════════════════════════════════════════
BASE_URL       = "https://baldiweb.xyz/rendez-vous"
SCREENSHOT_DIR = "screenshots"
REPORT_FILE    = "rapport_test.html"
TARGET_RDV     = 10
fake           = Faker("fr_FR")
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

SERVICES = ["Consultation", "Détartrage", "Extraction", "Blanchiment", "Urgence"]
SEXES    = ["Homme", "Femme"]

# ═══════════════════════════════════════════════════════════════
# DONNÉES DE TEST
# ═══════════════════════════════════════════════════════════════
def generate_rdv_data(valid=True):
    future = (datetime.now() + timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d")
    dob    = fake.date_of_birth(minimum_age=10, maximum_age=80).strftime("%Y-%m-%d")
    if valid:
        return {
            "nom":       fake.name(),
            "telephone": f"06{random.randint(10000000, 99999999)}",
            "email":     fake.email(),
            "naissance": dob,
            "sexe":      random.choice(SEXES),
            "service":   random.choice(SERVICES),
            "date_rdv":  future,
            "shift_idx": 1,
            "message":   fake.sentence(),
        }
    return {
        "nom": "", "telephone": "", "email": "mauvais-email",
        "naissance": "", "sexe": "Homme", "service": "Consultation",
        "date_rdv": "", "shift_idx": 1, "message": "",
    }

# ═══════════════════════════════════════════════════════════════
# RÉSULTATS
# ═══════════════════════════════════════════════════════════════
@dataclass
class TestResult:
    name:        str
    status:      str
    duration_ms: float = 0.0
    message:     str   = ""
    screenshot:  str   = ""

results: List[TestResult] = []

def log(r: TestResult):
    icon = {"PASS": "✅", "FAIL": "❌", "WARN": "⚠️"}.get(r.status, "ℹ️")
    print(f"  {icon} [{r.status}] {r.name} ({r.duration_ms:.0f}ms)")
    if r.message:
        print(f"       → {r.message.splitlines()[0][:120]}")
    results.append(r)

# ═══════════════════════════════════════════════════════════════
# DRIVER
# ═══════════════════════════════════════════════════════════════
def get_driver(headless=True):
    opts = Options()
    if headless:
        opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--window-size=1920,1080")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)
    d = webdriver.Chrome(options=opts)
    d.set_page_load_timeout(30)
    return d

def js_click(driver, element):
    """Clic JavaScript — contourne les overlays et éléments hors écran."""
    driver.execute_script(
        "arguments[0].scrollIntoView({behavior:'instant',block:'center'});", element
    )
    time.sleep(0.4)
    try:
        element.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", element)

def safe_screenshot(driver, name):
    path = os.path.join(SCREENSHOT_DIR, f"{name}_{int(time.time())}.png")
    try:
        driver.save_screenshot(path)
    except Exception:
        pass
    return path

def wait_page(driver, timeout=15):
    """Attend que le formulaire soit présent et la page stable."""
    try:
        WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.TAG_NAME, "form"))
        )
    except TimeoutException:
        pass
    time.sleep(1.5)

def is_still_on_form(driver):
    url = driver.current_url.rstrip("/").lower()
    return "rendez-vous" in url or "rendez" in url

# ═══════════════════════════════════════════════════════════════
# REMPLISSAGE FORMULAIRE
# ═══════════════════════════════════════════════════════════════
def fill_form(driver, data: dict, submit=False) -> bool:
    wait = WebDriverWait(driver, 10)

    # Nom
    try:
        nom = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR,
            "input[name='nom'], input[name='nomComplet'], "
            "input[placeholder*='Nom'], input[id*='nom']")))
        nom.clear()
        nom.send_keys(data.get("nom", ""))
    except Exception as e:
        print(f"         [nom] {str(e).splitlines()[0][:80]}")

    # Téléphone
    try:
        tel = driver.find_element(By.CSS_SELECTOR,
            "input[name='telephone'], input[type='tel'], "
            "input[placeholder*='phone'], input[placeholder*='l\u00e9phone']")
        tel.clear()
        tel.send_keys(data.get("telephone", ""))
    except Exception as e:
        print(f"         [tel] {str(e).splitlines()[0][:80]}")

    # Email
    try:
        email = driver.find_element(By.CSS_SELECTOR,
            "input[type='email'], input[name='email'], input[placeholder*='mail']")
        email.clear()
        if data.get("email"):
            email.send_keys(data["email"])
    except Exception:
        pass

    # Date de naissance (cherche input date avec "naissance" dans le nom/id)
    try:
        dob_els = driver.find_elements(By.CSS_SELECTOR, "input[type='date']")
        for el in dob_els:
            nm  = (el.get_attribute("name") or "").lower()
            id_ = (el.get_attribute("id") or "").lower()
            if "naissance" in nm or "birth" in nm or "naissance" in id_:
                if data.get("naissance"):
                    driver.execute_script(
                        "arguments[0].value = arguments[1];", el, data["naissance"])
                break
    except Exception:
        pass

    # Sexe
    try:
        sexe_el = driver.find_element(By.CSS_SELECTOR,
            "select[name*='sexe'], select[id*='sexe']")
        Select(sexe_el).select_by_visible_text(data.get("sexe", "Homme"))
    except Exception:
        pass

    # Service
    try:
        svc = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR,
            "select[name*='service'], select[id*='service']")))
        Select(svc).select_by_visible_text(data.get("service", "Consultation"))
    except Exception as e:
        print(f"         [service] {str(e).splitlines()[0][:80]}")

    # Date RDV (input date qui ne contient pas "naissance")
    try:
        all_dates = driver.find_elements(By.CSS_SELECTOR, "input[type='date']")
        for el in all_dates:
            nm  = (el.get_attribute("name") or "").lower()
            id_ = (el.get_attribute("id") or "").lower()
            if "naissance" not in nm and "birth" not in nm and "naissance" not in id_:
                rdv_date = data.get("date_rdv") or \
                           (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
                driver.execute_script(
                    "arguments[0].value = arguments[1];", el, rdv_date)
                break
    except Exception as e:
        print(f"         [date] {str(e).splitlines()[0][:80]}")

    # Shift
    try:
        shift_el = driver.find_element(By.CSS_SELECTOR,
            "select[name*='shift'], select[id*='shift']")
        opts = Select(shift_el).options
        idx  = data.get("shift_idx", 1)
        if idx < len(opts):
            Select(shift_el).select_by_index(idx)
    except Exception:
        pass

    # Message
    try:
        msg = driver.find_element(By.CSS_SELECTOR, "textarea")
        msg.clear()
        if data.get("message"):
            msg.send_keys(data["message"])
    except Exception:
        pass

    # Submit
    if submit:
        try:
            btn = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR,
                "button[type='submit'], input[type='submit']")))
            js_click(driver, btn)
            return True
        except Exception as e:
            print(f"         [submit] {str(e).splitlines()[0][:80]}")
            return False

    return True

# ═══════════════════════════════════════════════════════════════
# ① DISPONIBILITÉ
# ═══════════════════════════════════════════════════════════════
def test_availability():
    print("\n📡 [1/4] Tests de disponibilité & performance réseau")

    t0 = time.time()
    try:
        hdrs = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/145.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
            "Accept-Language": "fr-FR,fr;q=0.9",
        }
        r  = requests.get(BASE_URL, timeout=10, headers=hdrs)
        ms = (time.time() - t0) * 1000
        if r.status_code == 200:
            log(TestResult("Page rendez-vous accessible (HTTP)", "PASS", ms,
                           f"HTTP {r.status_code} ✓"))
        elif r.status_code == 403:
            log(TestResult("Page rendez-vous accessible (HTTP)", "WARN", ms,
                           "HTTP 403 — protection anti-bot (normal, Selenium contourne)"))
        else:
            log(TestResult("Page rendez-vous accessible (HTTP)", "FAIL", ms,
                           f"HTTP {r.status_code}"))
    except Exception as e:
        log(TestResult("Page rendez-vous accessible (HTTP)", "FAIL", 0, str(e)[:80]))

    driver = get_driver()
    try:
        t0 = time.time()
        driver.get(BASE_URL)
        wait_page(driver)
        ms = (time.time() - t0) * 1000
        log(TestResult("Chargement page complet (Selenium)",
                       "PASS" if ms < 3000 else "WARN", ms,
                       f"{'Rapide ✓' if ms < 3000 else 'Lent > 3s'}"))
        title = driver.title
        log(TestResult("Titre de page correct",
                       "PASS" if ("TbibTech" in title or "Rendez" in title) else "WARN",
                       0, title))
    finally:
        driver.quit()

# ═══════════════════════════════════════════════════════════════
# ② VALIDATION DES CHAMPS
# ═══════════════════════════════════════════════════════════════
def test_field_validation():
    print("\n🔍 [2/4] Tests de validation des champs")
    driver = get_driver()

    try:
        # 2.1 Formulaire vide
        driver.get(BASE_URL)
        wait_page(driver)
        t0 = time.time()
        try:
            btn = driver.find_element(By.CSS_SELECTOR,
                "button[type='submit'], input[type='submit']")
            js_click(driver, btn)
            time.sleep(1.5)
            still = is_still_on_form(driver)
            scr   = safe_screenshot(driver, "form_vide")
            r = TestResult("Blocage soumission formulaire vide",
                           "PASS" if still else "FAIL",
                           (time.time()-t0)*1000,
                           "Formulaire bloqué correctement ✓" if still
                           else "❌ Soumis sans données !")
            r.screenshot = scr
            log(r)
        except Exception as e:
            log(TestResult("Blocage soumission formulaire vide", "WARN", 0,
                           str(e).splitlines()[0][:100]))

        # 2.2 Sans Nom
        driver.get(BASE_URL); wait_page(driver)
        data = generate_rdv_data(valid=True); data["nom"] = ""
        fill_form(driver, data, submit=True); time.sleep(1.5)
        still = is_still_on_form(driver)
        log(TestResult("Champ 'Nom' obligatoire",
                       "PASS" if still else "FAIL", 0,
                       "Bloqué sans nom ✓" if still else "❌ Soumis sans nom !"))

        # 2.3 Sans Téléphone
        driver.get(BASE_URL); wait_page(driver)
        data = generate_rdv_data(valid=True); data["telephone"] = ""
        fill_form(driver, data, submit=True); time.sleep(1.5)
        still = is_still_on_form(driver)
        log(TestResult("Champ 'Téléphone' obligatoire",
                       "PASS" if still else "FAIL", 0,
                       "Bloqué sans téléphone ✓" if still else "❌ Soumis sans téléphone !"))

        # 2.4 Email invalide
        driver.get(BASE_URL); wait_page(driver)
        data = generate_rdv_data(valid=True); data["email"] = "pas-un-email"
        fill_form(driver, data, submit=True); time.sleep(1.5)
        still = is_still_on_form(driver)
        log(TestResult("Validation format email",
                       "PASS" if still else "WARN", 0,
                       "Email invalide rejeté ✓" if still else "Email invalide accepté"))

        # 2.5 Soumission complète valide
        driver.get(BASE_URL); wait_page(driver)
        data = generate_rdv_data(valid=True)
        t0   = time.time()
        fill_form(driver, data, submit=True)
        time.sleep(3)
        ms        = (time.time()-t0)*1000
        changed   = not is_still_on_form(driver)
        has_msg   = any(kw in driver.page_source.lower()
                        for kw in ["succ", "confirm", "merci", "thank", "enregistr"])
        passed    = changed or has_msg
        scr       = safe_screenshot(driver, "form_valide")
        r = TestResult("Soumission formulaire valide complet",
                       "PASS" if passed else "WARN", ms,
                       f"URL après: {driver.current_url[:70]}")
        r.screenshot = scr
        log(r)

        # 2.6 Présence de tous les champs
        driver.get(BASE_URL); wait_page(driver)
        src = driver.page_source.lower()
        champs = {
            "Nom complet":       ["nom", "nomcomplet"],
            "Téléphone":         ["telephone", "tel"],
            "Email":             ["email"],
            "Date de naissance": ["naissance"],
            "Sexe":              ["sexe"],
            "Service":           ["service"],
            "Date RDV":          ["date"],
            "Shift":             ["shift"],
            "Message":           ["message", "textarea"],
        }
        for champ, kws in champs.items():
            found = any(k in src for k in kws)
            log(TestResult(f"Champ présent: {champ}",
                           "PASS" if found else "FAIL", 0,
                           "Trouvé ✓" if found else "ABSENT !"))

    finally:
        driver.quit()

# ═══════════════════════════════════════════════════════════════
# ③ TESTS VISUELS / RESPONSIVE
# ═══════════════════════════════════════════════════════════════
def test_visual():
    print("\n📸 [3/4] Tests visuels & responsive")
    viewports = [
        ("Desktop 1920x1080", 1920, 1080),
        ("Tablet  768x1024",   768, 1024),
        ("Mobile  375x812",    375,  812),
    ]
    for name, w, h in viewports:
        driver = get_driver()
        try:
            driver.set_window_size(w, h)
            t0 = time.time()
            driver.get(BASE_URL)
            wait_page(driver)
            ms  = (time.time()-t0)*1000
            scr = safe_screenshot(driver, f"visual_{w}x{h}")
            try:
                driver.find_element(By.CSS_SELECTOR,
                    "button[type='submit'], input[type='submit']")
                r = TestResult(f"Rendu {name}", "PASS", ms,
                               f"Formulaire visible en {w}x{h} ✓")
            except NoSuchElementException:
                r = TestResult(f"Rendu {name}", "FAIL", ms,
                               f"Bouton submit introuvable en {w}x{h}")
            r.screenshot = scr
            log(r)
        except Exception as e:
            log(TestResult(f"Rendu {name}", "FAIL", 0,
                           str(e).splitlines()[0][:80]))
        finally:
            driver.quit()

# ═══════════════════════════════════════════════════════════════
# ④ PERFORMANCE — 10 RDV en parallèle
# ═══════════════════════════════════════════════════════════════
perf_results = []

def submit_one_rdv(rdv_id: int):
    driver = get_driver(headless=True)
    result = {
        "id": rdv_id, "start": time.time(),
        "success": False, "duration": 0,
        "url_after": "", "error": "",
    }
    try:
        driver.get(BASE_URL)
        wait_page(driver)
        data = generate_rdv_data(valid=True)
        fill_form(driver, data, submit=True)
        time.sleep(2.5)
        result["duration"]  = (time.time() - result["start"]) * 1000
        result["url_after"] = driver.current_url
        changed             = not is_still_on_form(driver)
        has_msg             = any(kw in driver.page_source.lower()
                                  for kw in ["succ","confirm","merci","enregistr"])
        result["success"]   = changed or has_msg
    except Exception as e:
        result["error"]    = str(e).splitlines()[0][:80]
        result["duration"] = (time.time() - result["start"]) * 1000
    finally:
        driver.quit()

    icon = "✅" if result["success"] else "❌"
    print(f"       {icon} RDV #{rdv_id:02d} — {result['duration']:.0f}ms")
    perf_results.append(result)

def test_performance():
    print(f"\n⚡ [4/4] Test performance — {TARGET_RDV} RDV en parallèle (vagues de 3)")

    threads = [threading.Thread(target=submit_one_rdv, args=(i,))
               for i in range(1, TARGET_RDV + 1)]

    t_start = time.time()
    batch   = 3

    for i in range(0, len(threads), batch):
        grp = threads[i:i+batch]
        for t in grp: t.start()
        for t in grp: t.join()
        print(f"       ⏱  Lot {i//batch+1} terminé — {time.time()-t_start:.1f}s")
        if i + batch < len(threads):
            time.sleep(2)

    total_s   = time.time() - t_start
    successes = sum(1 for r in perf_results if r["success"])
    if perf_results:
        avg_ms = sum(r["duration"] for r in perf_results) / len(perf_results)
        min_ms = min(r["duration"] for r in perf_results)
        max_ms = max(r["duration"] for r in perf_results)
    else:
        avg_ms = min_ms = max_ms = 0
    rdv_pm = (successes / total_s) * 60 if total_s > 0 else 0

    print(f"\n       📊 Résultats performance:")
    print(f"          ✅ Succès     : {successes}/{TARGET_RDV}")
    print(f"          ❌ Échecs     : {TARGET_RDV - successes}/{TARGET_RDV}")
    print(f"          ⏱  Durée tot : {total_s:.1f}s")
    print(f"          📈 Débit     : {rdv_pm:.1f} RDV/min")
    print(f"          ⚡ Moy/Min/Max: {avg_ms:.0f}ms / {min_ms:.0f}ms / {max_ms:.0f}ms")

    log(TestResult(f"Performance: {TARGET_RDV} RDV en {total_s:.0f}s",
                   "PASS" if rdv_pm >= 10 else "WARN",
                   total_s * 1000,
                   f"{rdv_pm:.1f} RDV/min {'≥ 10 ✓' if rdv_pm >= 10 else '(objectif: 10/min)'}"))
    log(TestResult("Taux de succès des RDV",
                   "PASS" if successes == TARGET_RDV else
                   ("WARN" if successes >= TARGET_RDV * 0.7 else "FAIL"),
                   avg_ms,
                   f"{successes}/{TARGET_RDV} ({100*successes//TARGET_RDV}%)"))

    with open("perf_results.json", "w") as f:
        json.dump(perf_results, f, indent=2, default=str)
    print(f"       💾 Données brutes → perf_results.json")

# ═══════════════════════════════════════════════════════════════
# RAPPORT HTML
# ═══════════════════════════════════════════════════════════════
def generate_html_report():
    passed = sum(1 for r in results if r.status == "PASS")
    failed = sum(1 for r in results if r.status == "FAIL")
    warned = sum(1 for r in results if r.status == "WARN")
    total  = len(results)
    score  = int(100 * passed / total) if total else 0
    color  = "#22c55e" if score >= 80 else ("#f59e0b" if score >= 60 else "#ef4444")
    now    = datetime.now().strftime("%d/%m/%Y à %H:%M:%S")

    rows = ""
    for i, r in enumerate(results, 1):
        badge = {"PASS":"#22c55e","FAIL":"#ef4444","WARN":"#f59e0b"}.get(r.status,"#94a3b8")
        icon  = {"PASS":"✅","FAIL":"❌","WARN":"⚠️"}.get(r.status,"ℹ️")
        clean = r.message.splitlines()[0][:200] if r.message else ""
        scr   = (f' &nbsp;<a href="{r.screenshot}" target="_blank">📷</a>'
                 if r.screenshot and os.path.exists(r.screenshot) else "")
        rows += f"""
        <tr>
          <td>{i}</td><td>{r.name}</td>
          <td><span style="background:{badge};color:#fff;padding:3px 12px;
              border-radius:20px;font-size:12px">{icon} {r.status}</span></td>
          <td style="white-space:nowrap">{r.duration_ms:.0f} ms</td>
          <td>{clean}{scr}</td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<title>Rapport Tests TbibTech</title>
<style>
  *{{margin:0;padding:0;box-sizing:border-box}}
  body{{font-family:'Segoe UI',sans-serif;background:#f1f5f9;color:#1e293b}}
  header{{background:linear-gradient(135deg,#0ea5e9,#0369a1);color:#fff;padding:32px 40px}}
  header h1{{font-size:26px;margin-bottom:6px}}
  header p{{opacity:.85;font-size:13px}}
  .cards{{display:flex;gap:16px;padding:28px 40px;flex-wrap:wrap}}
  .card{{background:#fff;border-radius:14px;padding:20px 28px;flex:1;min-width:130px;
         box-shadow:0 2px 10px rgba(0,0,0,.07);text-align:center}}
  .card .val{{font-size:40px;font-weight:700;line-height:1}}
  .card .lab{{font-size:12px;color:#64748b;margin-top:6px;text-transform:uppercase;letter-spacing:.5px}}
  .score-wrap{{padding:0 40px 10px;text-align:center}}
  .score-label{{font-size:22px;font-weight:700;color:{color};margin-bottom:8px}}
  .bar{{height:12px;background:#e2e8f0;border-radius:6px;margin-bottom:24px}}
  .bar-fill{{height:100%;border-radius:6px;background:{color};width:{score}%}}
  table{{width:calc(100% - 80px);margin:0 40px 40px;border-collapse:collapse;
         background:#fff;border-radius:14px;overflow:hidden;
         box-shadow:0 2px 10px rgba(0,0,0,.07)}}
  th{{background:#0ea5e9;color:#fff;padding:13px 16px;text-align:left;font-size:13px}}
  td{{padding:12px 16px;font-size:13px;border-bottom:1px solid #f1f5f9;vertical-align:middle}}
  tr:last-child td{{border-bottom:none}}
  tr:hover td{{background:#f8fafc}}
  a{{color:#0ea5e9;text-decoration:none}}
  footer{{text-align:center;padding:24px;color:#94a3b8;font-size:12px}}
</style>
</head>
<body>
<header>
  <h1>🦷 Rapport de Tests Automatisés — TbibTech</h1>
  <p>Généré le {now} &nbsp;|&nbsp; Site : {BASE_URL}</p>
</header>
<div class="cards">
  <div class="card"><div class="val" style="color:#1e293b">{total}</div><div class="lab">Total</div></div>
  <div class="card"><div class="val" style="color:#22c55e">{passed}</div><div class="lab">✅ Réussis</div></div>
  <div class="card"><div class="val" style="color:#ef4444">{failed}</div><div class="lab">❌ Échecs</div></div>
  <div class="card"><div class="val" style="color:#f59e0b">{warned}</div><div class="lab">⚠️ Warnings</div></div>
  <div class="card"><div class="val" style="color:{color}">{score}%</div><div class="lab">Score</div></div>
</div>
<div class="score-wrap">
  <div class="score-label">Score global : {score} / 100</div>
  <div class="bar"><div class="bar-fill"></div></div>
</div>
<table>
  <thead><tr><th>#</th><th>Test</th><th>Statut</th><th>Durée</th><th>Détails</th></tr></thead>
  <tbody>{rows}</tbody>
</table>
<footer>TbibTech Automated Test Suite v2.0 — Python / Selenium</footer>
</body>
</html>"""

    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"\n  📄 Rapport HTML → {REPORT_FILE}")

# ═══════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════
if __name__ == "__main__":
    print("╔══════════════════════════════════════════════════════════╗")
    print("║     🦷 TbibTech — Suite de Tests Automatisés  v2.0     ║")
    print(f"║     Cible : {BASE_URL:<44}║")
    print("╚══════════════════════════════════════════════════════════╝")
    print(f"  ⏰ Début : {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")

    try:
        test_availability()
        test_field_validation()
        test_visual()
        test_performance()
    except KeyboardInterrupt:
        print("\n  ⛔ Tests interrompus par l'utilisateur")

    passed = sum(1 for r in results if r.status == "PASS")
    failed = sum(1 for r in results if r.status == "FAIL")
    warned = sum(1 for r in results if r.status == "WARN")
    total  = len(results)

    print(f"\n{'═'*55}")
    print("  📊 RÉSUMÉ FINAL")
    print(f"{'═'*55}")
    print(f"  Total  : {total} tests")
    print(f"  ✅ PASS : {passed}")
    print(f"  ❌ FAIL : {failed}")
    print(f"  ⚠️  WARN : {warned}")
    print(f"  Score  : {100*passed//total if total else 0}%")
    print(f"{'═'*55}")

    generate_html_report()
    print(f"\n  🎉 Terminé ! Lance : start {REPORT_FILE}\n")
