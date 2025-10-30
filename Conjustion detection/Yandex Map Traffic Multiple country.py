from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from PIL import Image, ImageOps, ImageEnhance
import pytesseract
import datetime
import csv
import os
import time
import schedule

# -------------------------------
# Указываем путь к Tesseract (Windows)
# -------------------------------
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# -------------------------------
# Параметры
# -------------------------------
screenshot_path = "screenshot.png"
csv_file = "traffic_multi.csv"

# Список городов: name, link, crop box (left, top, right, bottom)
cities = [
    {
        "name": "Yerevan",
        "url": "https://yandex.ru/maps/?ll=44.5136%2C40.1792&z=12&l=map,trf",
        "crop": (144, 138, 160, 155)  # проверить вручную
    },
    {
        "name": "Gyumri",
        "url": "https://yandex.ru/maps/?ll=43.8453%2C40.7896&z=12&l=map,trf",
        "crop": (144, 138, 157, 151)  # проверить вручную
    },
    {
        "name": "Vanadzor",
        "url": "https://yandex.ru/maps/?ll=44.4939%2C40.8128&z=12&l=map,trf",
        "crop": (144, 138, 157, 151)  # проверить вручную
    },
    {
        "name": "Tbilisi",
        "url": "https://yandex.ru/maps/?ll=44.8271%2C41.7151&z=12&l=map,trf",
        "crop": (144, 138, 157, 151)  # проверить вручную
    },
    {
        "name": "Tehran",
        "url": "https://yandex.ru/maps/?ll=51.3890%2C35.6892&z=12&l=map,trf",
        "crop": (144, 138, 157, 151)  # проверить вручную
    }
]

# -------------------------------
# Функция сбора пробок
# -------------------------------
def collect_traffic():
    try:
        # Настройка Selenium
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        profile_path = os.path.join(os.getcwd(), "selenium_profile")
        os.makedirs(profile_path, exist_ok=True)
        chrome_options.add_argument(f"--user-data-dir={profile_path}")

        driver = webdriver.Chrome(options=chrome_options)

        results = []

        for city in cities:
            driver.get(city["url"])
            time.sleep(15)  # ждем прогрузки карты

            # Скриншот
            driver.save_screenshot(screenshot_path)

            # Вырезаем область с пробками
            image = Image.open(screenshot_path)
            traffic_area = image.crop(city["crop"])

            # Предобработка
            traffic_area = ImageOps.grayscale(traffic_area)
            traffic_area = ImageOps.invert(traffic_area)
            enhancer = ImageEnhance.Contrast(traffic_area)
            traffic_area = enhancer.enhance(2)

            # OCR
            traffic_score = pytesseract.image_to_string(
                traffic_area, config='--psm 7 -c tessedit_char_whitelist=0123456789'
            ).strip()

            current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            results.append((current_time, city["name"], traffic_score))

            print(f"{current_time} | {city['name']} | Пробки: {traffic_score}")

        driver.quit()

        # Сохраняем все города в один CSV
        if not os.path.exists(csv_file):
            with open(csv_file, mode="w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["datetime", "city", "traffic_score"])

        with open(csv_file, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            for row in results:
                writer.writerow(row)

    except Exception as e:
        print(f"Ошибка при сборе пробок: {e}")

# -------------------------------
# Планирование каждые 30 минут
# -------------------------------
schedule.every(30).minutes.do(collect_traffic)

print("Сбор пробок запущен для всех городов. Ctrl+C для остановки.")

# Сразу первый сбор
collect_traffic()

# Цикл планировщика
while True:
    schedule.run_pending()
    time.sleep(10)
