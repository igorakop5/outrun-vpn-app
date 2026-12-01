# ⚡ OutrunVPN

<div align="center">
  <h3>Минималистичный кроссплатформенный VPN клиент в стиле Synthwave / Outrun</h3>
  <p>Android • Windows • macOS • iOS • Linux</p>
</div>

---

## ✨ Особенности

- 🚀 **1-Click импорт:** вставка конфигурации или подписки из буфера обмена одной кнопкой.
- ⚡ **Минималистичный UX:** большая центральная кнопка включения/выключения со светящейся неоновой анимацией статуса.
- 🗑️ **Быстрый сброс:** очистка конфигурации в один клик.
- 🌐 **Поддержка протоколов:** VLESS (Reality / XHTTP / WS / gRPC), VMess, Trojan, Shadowsocks, а также HTTP/HTTPS ссылки подписок.
- 📊 **Мониторинг в реальном времени:** пинг сервера (ms), статус подключения, скорость отдачи и скачивания.

---

## 📥 Установка приложения

Готовые дистрибутивы для всех поддерживаемых платформ публикуются на странице **[GitHub Releases](https://github.com/igorakop5/outrun-vpn-app/releases)**.

### 🪟 Windows (10 / 11, x64)
1. Перейдите в раздел **[Releases](https://github.com/igorakop5/outrun-vpn-app/releases)** и скачайте:
   - **`OutrunVPN-Windows-Setup.exe`** — стандартный установщик с ярлыками в меню «Пуск» / на Рабочем столе (рекомендуется);
   - *или* **`OutrunVPN-Windows-Portable.zip`** — портативная версия без установки.
2. Запустите `OutrunVPN-Windows-Setup.exe` и пройдите шаги мастера установки *(если появится предупреждение Windows SmartScreen, нажмите «Подробнее» → «Выполнить в любом случае»)*.
   > Необходимое VPN-ядро `xray.exe` уже встроено в дистрибутив Windows — ничего дополнительно скачивать не нужно.
3. Откройте **Outrun VPN**:
   - Скопируйте ваш VPN-ключ (`vless://`, `vmess://`, `trojan://`, `ss://`) или URL подписки в буфер обмена;
   - Нажмите **«Вставить ключ»**, затем нажмите большую кнопку **«ВКЛЮЧИТЬ»** — приложение запустит туннель и автоматически включит системный прокси Windows.

### 🤖 Android
1. На странице **[Releases](https://github.com/igorakop5/outrun-vpn-app/releases)** скачайте APK-файл:
   - **`OutrunVPN-Android-arm64-v8a.apk`** — облегчённая сборка для большинства современных смартфонов;
   - *или* **`OutrunVPN-Android-Universal.apk`** — универсальный APK для любых архитектур.
2. Откройте скачанный `.apk` файл на телефоне. При первом запуске разрешите браузеру или файловому менеджеру **установку приложений из неизвестных источников** в настройках Android.
3. Установите и откройте приложение **Outrun VPN**, скопируйте конфигурацию в буфер обмена и нажмите **«Вставить ключ»**.

### 🍎 macOS (Apple Silicon / Intel)
1. Скачайте **`OutrunVPN-macOS.zip`** со страницы **[Releases](https://github.com/igorakop5/outrun-vpn-app/releases)**, распакуйте архив и перетащите **`outrun_vpn.app`** в папку **Программы (`/Applications`)**.
2. Установите сетевое ядро через Homebrew (если ещё не установлено):
   ```bash
   brew install xray
   ```
3. Если macOS блокирует запуск неподписанного приложения, выполните в Терминале:
   ```bash
   xattr -cr /Applications/outrun_vpn.app
   ```
4. Запустите **Outrun VPN** (при первом подключении система может запросить пароль администратора / Touch ID для настройки системного прокси).

---

## 🛠️ Разработка и сборка из исходников

### Требования
- [Flutter SDK](https://flutter.dev) (`v3.47.7+`)
- **macOS:** Xcode + CocoaPods (`brew install xray`)
- **Android:** Android Studio / Android SDK + Java 17+
- **Windows:** Visual Studio 2022 с компонентом *«Разработка классических приложений на C++»* и [Inno Setup 6](https://jrsoftware.org/isinfo.php) (для сборки `.exe`-инсталлятора)

### Локальный запуск и тестирование
```bash
# Установить зависимости
flutter pub get

# Прогнать тесты
flutter test

# Запуск на macOS / Windows
flutter run -d macos
flutter run -d windows
```

### Команды сборки дистрибутивов
* **Android APK:**
  ```bash
  flutter build apk --release
  flutter build apk --release --split-per-abi
  ```
* **Windows (Setup.exe + Portable.zip):**
  ```powershell
  .\windows\build_windows_dist.ps1
  ```
* **macOS (.app):**
  ```bash
  flutter build macos --release
  ```
* **Автоматическая мультиплатформенная сборка (GitHub Actions CI/CD):**
  ```bash
  git tag v1.0.0
  git push origin v1.0.0
  ```
  После отправки тега `v*` GitHub Actions автоматически соберёт сборки под **Android**, **Windows** и **macOS** и опубликует их в **Releases**.
