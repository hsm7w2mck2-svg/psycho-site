import json
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="CODEX — Психоаналитический движок (4 системы)")

TEXTS_PATH = Path("texts.json")
DB_PATH = Path("orders.db")

DEFAULT_TEXTS = {
    "free_slot1_vector": {
        "leader_hard": "Ваш главный двигатель — высокая внутренняя автономия и сильная воля. Вы привыкли сами задавать правила игры, быстро принимаете решения и плохо переносите, когда на вас давят или пытаются контролировать.",
        "leader_soft": "Вы обладаете природным авторитетом и харизмой дипломата. Вы умеете вести людей за собой не через жёсткий приказ, а через убеждение, личный пример и умение договариваться.",
        "executor_action": "Ваша главная опора — практичность и действие. Вместо долгих споров о том, как должно быть, вы просто берёте и делаете, опираясь на здравый смысл и личный опыт.",
        "observer_deep": "Вы человек тонкого внутреннего устройства и наблюдательности. Вы не стремитесь лезть на трибуну первым, но умеете считывать скрытые мотивы людей и выбирать самый точный момент для шага.",
    },
    "free_slot2_energy": {
        "sprint_adrenaline": "Ваша энергия работает по принципу спринтера: вы способны выдавать колоссальные рывки на интересе и адреналине, но после пика нагрузки вам жизненно необходима тишина и перезагрузка.",
        "marathon_steady": "У вас мощный, ровный запас жизненной батарейки. Вы способны тащить сложные, долгие проекты, на которых другие быстро выдыхаются, и заряжаете своим ресурсом окружающих.",
        "careful_saver": "Ваш организм работает в режиме энергосбережения: вы не любите суету и бессмысленную трату сил, поэтому интуитивно выбираете задачи с максимальным КПД.",
    },
    "free_slot3_mind": {
        "analyst_intuition": "Редкое сочетание острого аналитического ума и сильного чутья: вы сначала интуитивно угадываете верный ход, а затем безошибочно просчитываете его логикой.",
        "inventor_practice": "Вы схватываете всё на лету через практику и эксперимент. Строгие инструкции вызывают у вас скуку, зато в нестандартной ситуации вы находите выход быстрее всех.",
        "deep_memory": "У вас системный ум и цепкая память на детали, факты и прошлый опыт. Вы редко наступаете на одни и те же грабли дважды и умеете выстраивать долгосрочные стратегии.",
    },
    "free_slot4_hook": {
        "risk_no_brakes": "Скрытая точка напряжения: мощный напор и амбиции при слабых внутренних тормозах иногда толкают вас на неоправданный риск ради быстрого результата.",
        "burnout_control": "Скрытая точка напряжения: привычка тащить всё на себе и не просить помощи часто приводит к скрытому эмоциональному истощению.",
        "perfection_delay": "Скрытая точка напряжения: склонность всё глубоко анализировать и сомневаться иногда заставляет вас упускать удачные шансы на старте.",
    },
    "paid_personality": {
        "amplifier_power": "Ваш главный природный усилитель — умение превращать идеи в реальный результат. Когда вы ставите чёткую цель, ваша воля и энергия синхронизируются, сметая внешние препятствия.",
        "compensator_balance": "Ваш скрытый компенсатор — гибкость и способность адаптироваться. Там, где не хватает врождённого напора или физического ресурса, вы выигрываете за счёт тактики и умения выбирать правильное окружение.",
        "transition_advice": "Инструкция по перенастройке: чтобы избыток внутреннего напряжения и амбиций не уходил в раздражительность и споры с близкими, направляйте этот ресурс в наставничество, управление проектами или регулярную физическую нагрузку. Помощь другим без ожидания мгновенной отдачи резко повышает ваш уровень удачи.",
        "cycle_will": "Текущий жизненный цикл (вектор Личной Воли): сейчас период, когда успех на 80% зависит от вашей собственной инициативы. Не ждите у моря погоды — берите ответственность и запускайте новые проекты.",
        "cycle_fate": "Текущий жизненный цикл (вектор Потока и Обстоятельств): сейчас внешняя среда сама подбрасывает нужных людей и шансы. Ваша задача — не ломать двери головой, а вовремя замечать подсказки и плыть по течению.",
    },
    "paid_usin_wellness": {
        "wood_stress": "Зона внимания (баланс первоэлементов): ваша система чувствительна к застоям энергии и подавленному стрессу. При перегрузках первыми реагируют пищеварение, уровень раздражительности и качество сна. Критически важны регулярная физическая разгрузка и режим отдыха.",
        "fire_heart": "Зона внимания (баланс первоэлементов): высокий внутренний темп и эмоциональная вовлечённость дают нагрузку на сосудистый и нервный ритм. Старайтесь чередовать пиковую активность с полноценным сном и информационным детоксом.",
        "metal_breath": "Зона внимания (баланс первоэлементов): при сильном ментальном перегрузе страдает дыхательный и обменный ритм организма. Вам особенно важны свежий воздух, водный баланс и умеренные кардионагрузки.",
        "balanced": "Зона внимания (баланс первоэлементов): ваши внутренние резервы распределены достаточно ровно. Главное правило сохранения ресурса — не нарушать привычный режим сна и питания в периоды авралов.",
    },
    "pair_compatibility": {
        "union_mirror": "Тип союза — Зеркальный: вы очень похожи по внутреннему устройству и понимаете друг друга с полуслова. Главный плюс — общие ценности и лёгкость в быту. Главный риск — борьба за лидерство и обоюдное упрямство, если никто не захочет уступить первым.",
        "union_donor": "Тип союза — Энергетический баланс (Донор и Аккумулятор): один из вас генерирует импульс и идеи, а второй придаёт им форму и стабильность. Вы идеально закрываете слабые места друг друга, если не начинаете предъявлять взаимные претензии за разный темперамент.",
        "union_karmic": "Тип союза — Точка роста: вы пришли в жизнь друг друга, чтобы научиться гибкости и принятию. В паре много страсти и эмоций, но без чёткой договорённости о личных границах и бытовых ролях возможны яркие вспышки конфликтов.",
        "pair_advice": "Инструкция для пары: разделите зоны ответственности так, чтобы каждый отвечал за свой участок без мелочного контроля со стороны партнёра. В острые моменты берите паузу на 15 минут перед обсуждением проблемы.",
    },
}


# --- 1. ЗАГРУЗКА БАЗЫ ТЕКСТОВ ---
def load_texts() -> dict:
    if TEXTS_PATH.exists():
        with TEXTS_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
        merged = {k: (dict(v) if isinstance(v, dict) else v) for k, v in DEFAULT_TEXTS.items()}
        for section, values in data.items():
            if isinstance(values, dict) and isinstance(merged.get(section), dict):
                merged[section].update(values)
            else:
                merged[section] = values
        return merged
    return DEFAULT_TEXTS


# --- 2. НАСТРОЙКА БАЗЫ ДАННЫХ SQLITE ---
def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                birth_date1 TEXT,
                birth_date2 TEXT,
                is_paid_personal INTEGER DEFAULT 0,
                is_paid_pair INTEGER DEFAULT 0,
                created_at TEXT
            )
            """
        )
        conn.commit()


init_db()


# --- 3. МАТЕМАТИЧЕСКОЕ ЯДРО (4 СИСТЕМЫ) ---
def analyze_single_date(date_str: str) -> dict:
    dt = datetime.strptime(date_str.strip(), "%d.%m.%Y")
    day, month, year = dt.day, dt.month, dt.year

    raw_digits_str = f"{day:02d}{month:02d}{year}"
    digits_list = [int(d) for d in raw_digits_str]

    r1 = sum(digits_list)
    r2 = sum(int(d) for d in str(r1))
    first_non_zero = int(str(day).lstrip("0")[0])
    r3 = abs(r1 - 2 * first_non_zero)
    r4 = sum(int(d) for d in str(r3))

    all_numbers_str = raw_digits_str + f"{r1}{r2}{r3}{r4}"
    all_digits = [int(d) for d in all_numbers_str]
    counts = {i: all_digits.count(i) for i in range(10)}

    day_no_zero = int(str(day).replace("0", "") or "1")
    month_no_zero = int(str(month).replace("0", "") or "1")
    will_code = str(day_no_zero * month_no_zero * year).ljust(7, "0")
    fate_code = str(int(f"{day:02d}{month:02d}") * year).ljust(7, "0")

    current_age = datetime.now().year - year
    step_idx = min(max(current_age // 12, 0), 6)
    will_val = int(will_code[step_idx])
    fate_val = int(fate_code[step_idx])
    dominant_cycle = "will" if will_val >= fate_val else "fate"

    scores = {
        "will": min(25 + counts[1] * 18, 98),
        "energy": min(20 + counts[2] * 22, 98),
        "logic": min(25 + (counts[5] + counts[9]) * 18, 98),
        "intuition": min(20 + (counts[7] + counts[3]) * 20, 98),
    }

    if counts[1] >= 4:
        slot1 = "leader_hard"
    elif counts[1] == 3 and counts[2] >= 2:
        slot1 = "leader_soft"
    elif counts[6] >= 2 or counts[4] >= 2:
        slot1 = "executor_action"
    else:
        slot1 = "observer_deep"

    if counts[2] >= 3:
        slot2 = "marathon_steady"
    elif counts[2] == 2:
        slot2 = "sprint_adrenaline"
    else:
        slot2 = "careful_saver"

    if counts[5] >= 2 and counts[7] >= 1:
        slot3 = "analyst_intuition"
    elif counts[3] >= 2 and counts[5] == 0:
        slot3 = "inventor_practice"
    else:
        slot3 = "deep_memory"

    if counts[1] >= 4 and counts[8] == 0:
        slot4 = "risk_no_brakes"
    elif counts[2] >= 3 and counts[4] == 0:
        slot4 = "burnout_control"
    else:
        slot4 = "perfection_delay"

    if counts[8] >= 2 or counts[3] >= 2:
        usin_key = "wood_stress"
    elif counts[7] >= 2 or counts[2] >= 3:
        usin_key = "fire_heart"
    elif counts[9] >= 3 or counts[4] >= 2:
        usin_key = "metal_breath"
    else:
        usin_key = "balanced"

    return {
        "counts": counts,
        "scores": scores,
        "slots": (slot1, slot2, slot3, slot4),
        "cycle": dominant_cycle,
        "usin": usin_key,
    }


def analyze_pair(d1_counts: dict, d2_counts: dict) -> tuple[str, int]:
    diff_will = abs(d1_counts[1] - d2_counts[1])
    diff_energy = abs(d1_counts[2] - d2_counts[2])
    harmony_index = max(42, min(96, 92 - diff_will * 11 - diff_energy * 9))

    if diff_will <= 1 and diff_energy <= 1:
        return "union_mirror", harmony_index
    if (d1_counts[2] >= 3 and d2_counts[2] <= 1) or (d2_counts[2] >= 3 and d1_counts[2] <= 1):
        return "union_donor", harmony_index
    return "union_karmic", harmony_index


# --- 4. API-ЭНДПОИНТЫ ---
class CalcRequest(BaseModel):
    birth_date: str


class PairRequest(BaseModel):
    order_id: str
    partner_date: str


@app.post("/api/calculate")
def api_calculate(req: CalcRequest):
    try:
        analysis = analyze_single_date(req.birth_date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Неверный формат даты. Используйте ДД.ММ.ГГГГ")

    texts = load_texts()
    order_id = str(uuid.uuid4())[:8]

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO orders (order_id, birth_date1, created_at) VALUES (?, ?, ?)",
            (order_id, req.birth_date.strip(), datetime.now().isoformat()),
        )
        conn.commit()

    s1, s2, s3, s4 = analysis["slots"]
    free_report = [
        {"tag": "Вектор", "text": texts["free_slot1_vector"][s1]},
        {"tag": "Энергия", "text": texts["free_slot2_energy"][s2]},
        {"tag": "Мышление", "text": texts["free_slot3_mind"][s3]},
        {"tag": "Точка риска", "text": texts["free_slot4_hook"][s4]},
    ]

    return {
        "order_id": order_id,
        "scores": analysis["scores"],
        "cycle": analysis["cycle"],
        "usin": analysis["usin"],
        "free_report": free_report,
    }


@app.post("/api/pay_personal/{order_id}")
def api_pay_personal(order_id: str):
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT birth_date1 FROM orders WHERE order_id = ?", (order_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Заказ не найден")

        cur.execute("UPDATE orders SET is_paid_personal = 1 WHERE order_id = ?", (order_id,))
        conn.commit()

    analysis = analyze_single_date(row[0])
    texts = load_texts()
    cycle_key = "cycle_will" if analysis["cycle"] == "will" else "cycle_fate"

    paid_report = [
        {"tag": "Усилитель", "text": texts["paid_personality"]["amplifier_power"]},
        {"tag": "Компенсатор", "text": texts["paid_personality"]["compensator_balance"]},
        {"tag": "Перенастройка", "text": texts["paid_personality"]["transition_advice"]},
        {"tag": "Цикл года", "text": texts["paid_personality"][cycle_key]},
        {"tag": "У-Син", "text": texts["paid_usin_wellness"][analysis["usin"]]},
    ]

    return {"status": "paid", "paid_report": paid_report}


@app.post("/api/calculate_pair")
def api_calculate_pair(req: PairRequest):
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT birth_date1 FROM orders WHERE order_id = ?", (req.order_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Основной заказ не найден")

        try:
            a1 = analyze_single_date(row[0])
            a2 = analyze_single_date(req.partner_date)
        except ValueError:
            raise HTTPException(status_code=400, detail="Неверный формат даты партнёра")

        cur.execute(
            "UPDATE orders SET birth_date2 = ?, is_paid_pair = 1 WHERE order_id = ?",
            (req.partner_date.strip(), req.order_id),
        )
        conn.commit()

    texts = load_texts()
    p_s1, p_s2, p_s3, _ = a2["slots"]
    union_key, harmony_index = analyze_pair(a1["counts"], a2["counts"])

    partner_summary = [
        {"tag": "Вектор", "text": texts["free_slot1_vector"][p_s1]},
        {"tag": "Энергия", "text": texts["free_slot2_energy"][p_s2]},
        {"tag": "Мышление", "text": texts["free_slot3_mind"][p_s3]},
        {"tag": "У-Син", "text": texts["paid_usin_wellness"][a2["usin"]]},
    ]
    compatibility_report = [
        {"tag": "Тип союза", "text": texts["pair_compatibility"][union_key]},
        {"tag": "Практика пары", "text": texts["pair_compatibility"]["pair_advice"]},
    ]

    return {
        "harmony_index": harmony_index,
        "partner_scores": a2["scores"],
        "partner_summary": partner_summary,
        "compatibility_report": compatibility_report,
    }


# --- 5. ВСТРОЕННЫЙ ВЕБ-ИНТЕРФЕЙС ---
@app.get("/", response_class=HTMLResponse)
def home_page():
    return """
    <!DOCTYPE html>
    <html lang="ru">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>CODEX — Психологический код личности</title>
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
        <link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
        <style>
            :root {
                --bg: #0b0d12;
                --surface: rgba(20, 24, 34, 0.86);
                --surface-2: rgba(30, 36, 51, 0.78);
                --border: rgba(255, 255, 255, 0.09);
                --text: #f3f4f6;
                --muted: #9ca3af;
                --gold: #e5b869;
                --accent: #6366f1;
                --emerald: #10b981;
                --violet: #a855f7;
                --danger: #f87171;
            }
            * { box-sizing: border-box; }
            html { scroll-behavior: smooth; }
            body {
                margin: 0;
                min-height: 100vh;
                font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
                color: var(--text);
                background:
                    radial-gradient(900px 500px at 15% -10%, rgba(99, 102, 241, 0.22), transparent 60%),
                    radial-gradient(800px 500px at 90% 0%, rgba(229, 184, 105, 0.16), transparent 55%),
                    var(--bg);
                padding: 18px 16px 72px;
            }
            .wrap { max-width: 820px; margin: 0 auto; }

            /* Навигация и логотип */
            .topbar {
                position: sticky;
                top: 12px;
                z-index: 30;
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 12px;
                padding: 12px 16px;
                border-radius: 18px;
                background: rgba(14, 17, 25, 0.82);
                backdrop-filter: blur(16px);
                border: 1px solid var(--border);
                margin-bottom: 24px;
            }
            .brand {
                display: flex;
                align-items: center;
                gap: 11px;
                text-decoration: none;
                color: var(--text);
            }
            .brand-name {
                font-family: 'Cormorant Garamond', Georgia, serif;
                font-size: 23px;
                font-weight: 700;
                letter-spacing: 0.08em;
                line-height: 1;
            }
            .brand-sub {
                font-size: 10px;
                color: var(--gold);
                letter-spacing: 0.14em;
                text-transform: uppercase;
                margin-top: 2px;
            }
            .nav {
                display: flex;
                align-items: center;
                gap: 6px;
                flex-wrap: wrap;
            }
            .nav a {
                text-decoration: none;
                color: var(--muted);
                font-size: 13px;
                font-weight: 500;
                padding: 7px 11px;
                border-radius: 10px;
                transition: color 0.15s, background 0.15s;
            }
            .nav a:hover, .nav a.active {
                color: var(--text);
                background: rgba(255, 255, 255, 0.07);
            }
            @media (max-width: 640px) {
                .topbar { flex-direction: column; align-items: flex-start; }
                .nav { width: 100%; justify-content: space-between; }
                .nav a { padding: 6px 8px; font-size: 12px; }
            }

            header.hero {
                text-align: center;
                padding: 16px 12px 28px;
            }
            .eyebrow {
                display: inline-flex;
                align-items: center;
                gap: 8px;
                padding: 6px 14px;
                border-radius: 999px;
                border: 1px solid rgba(229, 184, 105, 0.35);
                background: rgba(229, 184, 105, 0.08);
                color: var(--gold);
                font-size: 12px;
                letter-spacing: 0.12em;
                text-transform: uppercase;
                font-weight: 600;
            }
            h1 {
                font-family: 'Cormorant Garamond', Georgia, serif;
                font-size: clamp(36px, 6vw, 56px);
                line-height: 1.05;
                margin: 16px 0 12px;
                font-weight: 700;
            }
            .subtitle {
                color: var(--muted);
                font-size: 16px;
                max-width: 560px;
                margin: 0 auto;
                line-height: 1.6;
            }
            .card {
                background: var(--surface);
                backdrop-filter: blur(18px);
                border: 1px solid var(--border);
                border-radius: 24px;
                padding: 26px;
                margin-bottom: 20px;
                box-shadow: 0 24px 60px rgba(0, 0, 0, 0.35);
            }
            .card-head {
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 12px;
                margin-bottom: 16px;
            }
            h2 { margin: 0; font-size: 20px; font-weight: 600; }
            .lead { margin: 0 0 16px; color: var(--muted); font-size: 14px; line-height: 1.55; }
            .badge {
                font-size: 12px;
                padding: 5px 11px;
                border-radius: 999px;
                background: var(--surface-2);
                border: 1px solid var(--border);
                color: var(--muted);
                white-space: nowrap;
            }
            .form-row {
                display: grid;
                grid-template-columns: 1fr auto;
                gap: 12px;
            }
            @media (max-width: 600px) {
                .form-row { grid-template-columns: 1fr; }
                .card { padding: 20px; border-radius: 20px; }
            }
            input {
                width: 100%;
                padding: 15px 18px;
                font-size: 16px;
                color: var(--text);
                background: rgba(11, 13, 18, 0.75);
                border: 1px solid var(--border);
                border-radius: 14px;
                outline: none;
                transition: border-color 0.2s, box-shadow 0.2s;
            }
            input:focus {
                border-color: var(--gold);
                box-shadow: 0 0 0 3px rgba(229, 184, 105, 0.16);
            }
            button {
                padding: 15px 24px;
                font-size: 15px;
                font-weight: 600;
                color: #0b0d12;
                background: linear-gradient(135deg, #f3d28d, #d89f43);
                border: none;
                border-radius: 14px;
                cursor: pointer;
                transition: transform 0.15s ease, filter 0.2s ease;
                white-space: nowrap;
            }
            button:hover { filter: brightness(1.06); transform: translateY(-1px); }
            button.emerald {
                width: 100%;
                color: #062118;
                background: linear-gradient(135deg, #34d399, #059669);
                margin-top: 16px;
            }
            button.violet {
                color: #fff;
                background: linear-gradient(135deg, #a855f7, #6366f1);
            }
            .scores-grid {
                display: grid;
                grid-template-columns: repeat(2, 1fr);
                gap: 14px;
                margin-bottom: 20px;
            }
            @media (max-width: 560px) { .scores-grid { grid-template-columns: 1fr; } }
            .score-box {
                background: var(--surface-2);
                border: 1px solid var(--border);
                border-radius: 16px;
                padding: 14px 16px;
            }
            .score-top {
                display: flex;
                justify-content: space-between;
                font-size: 13px;
                color: var(--muted);
                margin-bottom: 8px;
            }
            .score-val { color: var(--text); font-weight: 700; }
            .bar-bg {
                height: 7px;
                border-radius: 999px;
                background: rgba(255, 255, 255, 0.08);
                overflow: hidden;
            }
            .bar-fill {
                height: 100%;
                width: 0;
                border-radius: 999px;
                background: linear-gradient(90deg, var(--accent), var(--gold));
                transition: width 0.7s cubic-bezier(0.22, 1, 0.36, 1);
            }
            .items { display: grid; gap: 12px; }
            .item {
                background: var(--surface-2);
                border: 1px solid var(--border);
                border-radius: 16px;
                padding: 15px 18px;
            }
            .item-tag {
                display: inline-block;
                font-size: 11px;
                text-transform: uppercase;
                letter-spacing: 0.08em;
                color: var(--gold);
                font-weight: 700;
                margin-bottom: 6px;
            }
            .item p { margin: 0; font-size: 15px; line-height: 1.6; color: #e5e7eb; }
            .paywall {
                margin-top: 18px;
                border-radius: 18px;
                border: 1px dashed rgba(229, 184, 105, 0.4);
                background: rgba(229, 184, 105, 0.05);
                padding: 18px;
            }
            .blur-sample {
                filter: blur(5px);
                user-select: none;
                color: var(--muted);
                font-size: 14px;
                line-height: 1.6;
            }
            .harmony-pill {
                display: inline-flex;
                align-items: center;
                gap: 8px;
                padding: 8px 14px;
                border-radius: 999px;
                background: rgba(168, 85, 247, 0.16);
                border: 1px solid rgba(168, 85, 247, 0.35);
                color: #e9d5ff;
                font-weight: 600;
                font-size: 14px;
                margin-bottom: 16px;
            }
            .systems-grid {
                display: grid;
                grid-template-columns: repeat(2, 1fr);
                gap: 12px;
            }
            @media (max-width: 600px) { .systems-grid { grid-template-columns: 1fr; } }
            .sys-box {
                background: var(--surface-2);
                border: 1px solid var(--border);
                border-radius: 16px;
                padding: 16px;
            }
            .sys-num {
                font-size: 11px;
                font-weight: 700;
                color: var(--gold);
                letter-spacing: 0.1em;
                text-transform: uppercase;
            }
            .sys-title { font-size: 15px; font-weight: 600; margin: 4px 0 6px; }
            .sys-desc { font-size: 13px; color: var(--muted); line-height: 1.5; margin: 0; }
            .hidden { display: none; }
            .error { color: var(--danger); font-size: 14px; margin-top: 10px; }
            .modal-backdrop {
                position: fixed;
                inset: 0;
                background: rgba(5, 7, 11, 0.72);
                backdrop-filter: blur(8px);
                display: none;
                align-items: center;
                justify-content: center;
                padding: 16px;
                z-index: 50;
            }
            .modal-backdrop.open { display: flex; }
            .modal {
                width: 100%;
                max-width: 420px;
                background: #141822;
                border: 1px solid var(--border);
                border-radius: 22px;
                padding: 24px;
                box-shadow: 0 30px 80px rgba(0, 0, 0, 0.6);
            }
            .modal-actions { display: flex; gap: 10px; margin-top: 18px; }
            .btn-ghost {
                background: transparent;
                color: var(--muted);
                border: 1px solid var(--border);
            }
            footer {
                text-align: center;
                color: var(--muted);
                font-size: 13px;
                padding-top: 12px;
            }
        </style>
    </head>
    <body>
        <div class="wrap">
            <nav class="topbar" aria-label="Основная навигация">
                <a class="brand" href="#top">
                    <svg width="38" height="38" viewBox="0 0 40 40" fill="none" aria-hidden="true">
                        <defs>
                            <linearGradient id="codexGold" x1="0" y1="0" x2="40" y2="40" gradientUnits="userSpaceOnUse">
                                <stop offset="0%" stop-color="#f7dc9c"/>
                                <stop offset="100%" stop-color="#c98e32"/>
                            </linearGradient>
                        </defs>
                        <rect x="1.5" y="1.5" width="37" height="37" rx="12" fill="rgba(229,184,105,0.08)" stroke="url(#codexGold)" stroke-width="1.5"/>
                        <circle cx="20" cy="20" r="9.5" stroke="url(#codexGold)" stroke-width="1.4" stroke-dasharray="3 2.5"/>
                        <path d="M24.5 14.2A6.8 6.8 0 1 0 24.5 25.8" stroke="#f3f4f6" stroke-width="2" stroke-linecap="round"/>
                        <circle cx="20" cy="20" r="2.2" fill="url(#codexGold)"/>
                    </svg>
                    <div>
                        <div class="brand-name">CODEX</div>
                        <div class="brand-sub">4 системы кода</div>
                    </div>
                </a>
                <div class="nav">
                    <a href="#calc-section" class="active">Разбор</a>
                    <a href="#full-section">Полный доступ</a>
                    <a href="#pair-section">Пара</a>
                    <a href="#about-section">Как устроено</a>
                </div>
            </nav>

            <header id="top" class="hero">
                <div class="eyebrow">Психоаналитический движок • SQLite • FastAPI</div>
                <h1>Психологический код личности</h1>
                <p class="subtitle">
                    Единый разбор характера, энергии, точек напряжения, баланса первоэлементов У-Син и совместимости пары.
                </p>
            </header>

            <section id="calc-section" class="card">
                <div class="card-head">
                    <h2>1. Бесплатный срез по дате</h2>
                    <span class="badge">4 слота</span>
                </div>
                <p class="lead">Введите дату рождения в формате ДД.ММ.ГГГГ, чтобы получить вектор, энергию, мышление и точку риска.</p>
                <div class="form-row">
                    <input id="birthDate" type="text" placeholder="ДД.ММ.ГГГГ" value="15.05.1992">
                    <button id="calcBtn" onclick="calcPersonal()">Рассчитать</button>
                </div>
                <div id="errorBox" class="error"></div>
            </section>

            <section id="full-section" class="card hidden">
                <div class="card-head">
                    <h2>2. Профиль и полный разбор</h2>
                    <span id="orderBadge" class="badge">Заказ #—</span>
                </div>

                <div id="scoresBox" class="scores-grid"></div>
                <div id="freeReportBox" class="items"></div>

                <div id="paywallBox" class="paywall">
                    <div class="blur-sample">
                        Усилитель, компенсатор, инструкция по перенастройке, текущий цикл Воли/Судьбы и карта первоэлементов У-Син.
                    </div>
                    <button class="emerald" onclick="openPayModal()">Открыть полный разбор — 49 ₽ (тест)</button>
                </div>

                <div id="paidReportBox" class="hidden" style="margin-top:20px;">
                    <div class="card-head">
                        <h2 style="font-size:18px;">Открытые разделы</h2>
                        <span class="badge" style="color:#6ee7b7;border-color:rgba(16,185,129,0.4);">Оплачено</span>
                    </div>
                    <div id="paidItems" class="items"></div>
                </div>
            </section>

            <section id="pair-section" class="card hidden">
                <div class="card-head">
                    <h2>3. Совместимость с партнёром</h2>
                    <span class="badge">Анализ пары</span>
                </div>
                <p class="lead">Сравним ваш профиль с датой партнёра: индекс созвучия, тип союза и практические рекомендации.</p>
                <div class="form-row">
                    <input id="partnerDate" type="text" placeholder="Дата партнёра (ДД.ММ.ГГГГ)" value="20.08.1994">
                    <button class="violet" onclick="calcPair()">Рассчитать пару</button>
                </div>
                <div id="pairError" class="error"></div>
                <div id="pairResultBox" class="hidden" style="margin-top:18px;"></div>
            </section>

            <section id="about-section" class="card">
                <div class="card-head">
                    <h2>4. Как устроен движок</h2>
                    <span class="badge">Методика</span>
                </div>
                <div class="systems-grid">
                    <div class="sys-box">
                        <div class="sys-num">Система 01</div>
                        <div class="sys-title">Матрица и рабочие числа</div>
                        <p class="sys-desc">Расчёт базовых показателей, Воли, Энергии, Логики и Интуиции.</p>
                    </div>
                    <div class="sys-box">
                        <div class="sys-num">Система 02</div>
                        <div class="sys-title">Прикладные слоты</div>
                        <p class="sys-desc">Подбор ключевых акцентов поведения, темпа и скрытых триггеров.</p>
                    </div>
                    <div class="sys-box">
                        <div class="sys-num">Система 03</div>
                        <div class="sys-title">Возрастная динамика</div>
                        <p class="sys-desc">Оценка текущего вектора: личная инициатива или адаптация к потоку.</p>
                    </div>
                    <div class="sys-box">
                        <div class="sys-num">Система 04</div>
                        <div class="sys-title">Карта У-Син и пары</div>
                        <p class="sys-desc">Зоны внимания по первоэлементам и разбор динамики союза.</p>
                    </div>
                </div>
            </section>

            <footer>CODEX • Единый FastAPI-сервис с сохранением заказов в SQLite</footer>
        </div>

        <div id="payModal" class="modal-backdrop" onclick="closePayModal()">
            <div class="modal" onclick="event.stopPropagation()">
                <h2 style="margin-bottom:8px;">Тестовая оплата полного разбора</h2>
                <p style="margin:0;color:var(--muted);font-size:14px;line-height:1.5;">
                    Заказ <strong id="modalOrderId" style="color:var(--text);">—</strong>. Позже сюда подключается банковский webhook.
                </p>
                <div class="modal-actions">
                    <button class="btn-ghost" style="flex:1;" onclick="closePayModal()">Отмена</button>
                    <button class="emerald" style="flex:1.4;margin-top:0;" onclick="confirmPayPersonal()">Подтвердить 49 ₽</button>
                </div>
            </div>
        </div>

        <script>
            let currentOrderId = null;
            const labels = { will: "Воля", energy: "Энергия", logic: "Логика", intuition: "Интуиция" };

            function renderScores(scores) {
                const box = document.getElementById("scoresBox");
                box.innerHTML = Object.entries(scores).map(([k, v]) => `
                    <div class="score-box">
                        <div class="score-top"><span>${labels[k] || k}</span><span class="score-val">${v}%</span></div>
                        <div class="bar-bg"><div class="bar-fill" data-w="${v}"></div></div>
                    </div>
                `).join("");
                requestAnimationFrame(() => {
                    box.querySelectorAll(".bar-fill").forEach(el => {
                        el.style.width = el.dataset.w + "%";
                    });
                });
            }

            function renderItems(items) {
                return items.map(it => `
                    <div class="item">
                        <div class="item-tag">${it.tag}</div>
                        <p>${it.text}</p>
                    </div>
                `).join("");
            }

            async function calcPersonal() {
                const errorBox = document.getElementById("errorBox");
                errorBox.textContent = "";
                const birthDate = document.getElementById("birthDate").value;

                const res = await fetch("/api/calculate", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ birth_date: birthDate })
                });
                const data = await res.json();
                if (!res.ok) {
                    errorBox.textContent = data.detail || "Ошибка расчёта";
                    return;
                }

                currentOrderId = data.order_id;
                document.getElementById("orderBadge").textContent = `Заказ #${currentOrderId}`;
                document.getElementById("full-section").classList.remove("hidden");
                document.getElementById("pair-section").classList.remove("hidden");
                document.getElementById("paywallBox").classList.remove("hidden");
                document.getElementById("paidReportBox").classList.add("hidden");
                document.getElementById("pairResultBox").classList.add("hidden");

                renderScores(data.scores);
                document.getElementById("freeReportBox").innerHTML = renderItems(data.free_report);
                document.getElementById("full-section").scrollIntoView({ behavior: "smooth", block: "start" });
            }

            function openPayModal() {
                if (!currentOrderId) return;
                document.getElementById("modalOrderId").textContent = "#" + currentOrderId;
                document.getElementById("payModal").classList.add("open");
            }

            function closePayModal() {
                document.getElementById("payModal").classList.remove("open");
            }

            async function confirmPayPersonal() {
                if (!currentOrderId) return;
                const res = await fetch(`/api/pay_personal/${currentOrderId}`, { method: "POST" });
                const data = await res.json();
                closePayModal();
                if (!res.ok) return;

                document.getElementById("paywallBox").classList.add("hidden");
                const paidBox = document.getElementById("paidReportBox");
                paidBox.classList.remove("hidden");
                document.getElementById("paidItems").innerHTML = renderItems(data.paid_report);
            }

            async function calcPair() {
                if (!currentOrderId) return;
                const err = document.getElementById("pairError");
                err.textContent = "";
                const partnerDate = document.getElementById("partnerDate").value;

                const res = await fetch("/api/calculate_pair", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ order_id: currentOrderId, partner_date: partnerDate })
                });
                const data = await res.json();
                if (!res.ok) {
                    err.textContent = data.detail || "Ошибка расчёта пары";
                    return;
                }

                const box = document.getElementById("pairResultBox");
                box.classList.remove("hidden");
                box.innerHTML = `
                    <div class="harmony-pill">Индекс созвучия: ${data.harmony_index}%</div>
                    <div class="items" style="margin-bottom:16px;">${renderItems(data.compatibility_report)}</div>
                    <h3 style="margin:0 0 12px;font-size:16px;color:var(--muted);">Профиль партнёра</h3>
                    <div class="items">${renderItems(data.partner_summary)}</div>
                `;
            }
        </script>
    </body>
    </html>
    """
