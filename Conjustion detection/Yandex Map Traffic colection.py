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
# Параметры скриншота и OCR
# -------------------------------
screenshot_path = "screenshot.png"
csv_file = "traffic_erevan.csv"

# Координаты области с баллами пробок (подбираются вручную)
left = 144
top = 138
right = 157
bottom = 151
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
        driver.get("https://yandex.ru/maps/?ll=44.5136%2C40.1792&z=12&l=map,trf")

        # Ждем загрузки карты и слоя пробок
        time.sleep(15)

        # Скриншот
        driver.save_screenshot(screenshot_path)
        driver.quit()

        # Вырезаем область с пробками
        image = Image.open(screenshot_path)
        traffic_area = image.crop((left, top, right, bottom))

        # Предобработка для OCR
        traffic_area = ImageOps.grayscale(traffic_area)
        traffic_area = ImageOps.invert(traffic_area)
        enhancer = ImageEnhance.Contrast(traffic_area)
        traffic_area = enhancer.enhance(2)
        traffic_area.save("traffic_area_processed.png")  # для проверки

        # OCR
        traffic_score = pytesseract.image_to_string(
            traffic_area, config='--psm 7 -c tessedit_char_whitelist=0123456789'
        ).strip()

        # Сохраняем в CSV
        current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if not os.path.exists(csv_file):
            with open(csv_file, mode="w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["datetime", "traffic_score"])

        with open(csv_file, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([current_time, traffic_score])

        print(f"{current_time} | Пробки: {traffic_score}")

    except Exception as e:
        print(f"Ошибка при сборе пробок: {e}")

# -------------------------------
# Планирование каждые 30 минут
# -------------------------------
schedule.every(30).minutes.do(collect_traffic)

print("Сбор пробок запущен. Ctrl+C для остановки.")

# Сразу первый сбор
collect_traffic()

# Цикл планировщика
while True:
    schedule.run_pending()
    time.sleep(10)
