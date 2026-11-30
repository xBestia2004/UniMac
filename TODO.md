# UniMac — TODO

Stan na 1.12.2026. Rdzeń działa na prawdziwych danych od Apple: pobieranie, weryfikacja chunklist
i zapis GPT + HFS+ do obrazu dysku są sprawdzone (High Sierra 10.13.6, Sonoma 14.6.1).
**Ty** = wymaga sprzętu albo Twojej decyzji. **Ryszard** = mogę zrobić sam.

## 1. Testy na prawdziwym sprzęcie (blokują wydanie)

- [ ] **Ty:** Linux → zapis na prawdziwy pendrive przez pkexec: najpierw 1 wersja, potem 2–3 naraz
- [ ] **Ty:** Mac z procesorem Intel → start z ⌥ Option, wybór wersji, Recovery się uruchamia i pobiera macOS przez Wi-Fi
- [ ] **Ty:** Mac z chipem T2 (2018–2020) → sprawdzić, czy trzeba włączyć „Allow booting from external media” w Startup Security Utility
- [ ] **Ty:** Windows (prawdziwy albo VM z przekazanym USB) → okno UAC, diskpart, zapis, wykrywanie pendrive'ów
- [ ] **Ty:** macOS → `UniMac.command`, pobieranie przez softwareupdate, createinstallmedia, ISO dla VM
- [ ] **Ty:** obraz VM → odpalić `.img` / `.qcow2` w Proxmoxie albo UTM
- [ ] **Ty:** Anuluj w trakcie zapisu → pendrive da się potem utworzyć od nowa

## 2. Ważne poprawki w kodzie

- [ ] **Ryszard:** Recovery z osrecovery to obrazy dla Maców **Intel**. Na Apple Silicon (M1–M4) taki pendrive nie wystartuje. Dopisać to w GUI i README, a na Macu z Apple Silicon kierować do pełnych instalatorów
- [ ] **Ryszard:** strona „Pomoc / Problemy”: klawisz ⌥, Secure Boot na T2, Recovery wymaga internetu, co zrobić, gdy wersja nie pojawia się na liście startowej
- [ ] **Ryszard:** wznawianie przerwanego pobierania (HTTP Range) i sprzątanie starych plików `.part`
- [ ] **Ryszard:** opcjonalna weryfikacja po zapisie (odczyt z pendrive'a i porównanie z obrazem)
- [ ] **Ryszard:** przycisk „Zapisz log do pliku” na stronie Dziennik (do zgłoszeń od klientów)

## 3. Wygląd i paczki

- [ ] **Ryszard:** własna ikona aplikacji UniMac (`.png` / `.ico` / `.icns`) zamiast starych grafik MultiMac; usunąć `multimac.png`, `splash_2.0.png`, `icon.icns`
- [ ] **Ryszard:** Linux: plik `.desktop` + AppImage, ewentualnie PKGBUILD pod Archa
- [ ] **Ryszard:** testy automatyczne (pytest): GPT, UDIF, chunklist, writer na pliku; podpiąć pod GitHub Actions
- [ ] **Ty (koszt):** podpis kodu na Windowsa (bez tego SmartScreen ostrzega przy starcie)
- [ ] **Ty (koszt 99 USD/rok):** konto Apple Developer do notaryzacji `.app` (bez tego Gatekeeper blokuje start)

## 4. Formalności

- [ ] **Ty:** napisać do autora MultiMac (KantBStoppd) o licencję, zanim cokolwiek opublikujesz albo sprzedasz
- [ ] **Ty:** założyć prywatne repo na GitHubie, wypchnąć, dać tag `v0.1.0`, a Actions zbuduje paczki (szkic wydania, nic nie idzie publicznie samo)
- [ ] **Ty:** usunąć plik testowy `~/.cache/unimac-test` (4,7 GB) i stare pliki `.part` w `~/Downloads/macOSRecovery/Monterey` i `Ventura`

## 5. Na później (pomysły)

- [ ] Pełny instalator offline na Linuxie/Windowsie: rozpakować `InstallAssistant.pkg` od Apple bez Maca (duża robota, ale wtedy nie trzeba internetu przy instalacji)
- [ ] Tryb serwisowy: kilka pendrive'ów naraz (dla warsztatu)
- [ ] OpenCore dla nieobsługiwanych Maców (OCLP) jako dodatkowa opcja
