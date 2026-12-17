# Elpris per timme – webbapp

Filer: `index.html`, `icon.png`, `icon-512.png`, `manifest.webmanifest`.

## Lägg upp gratis på GitHub Pages (ca 10 min)
1. Skapa ett gratis konto på github.com.
2. Klicka **+** uppe till höger → **New repository**. Namn: `elpris`, välj **Public**, klicka **Create repository**.
3. Klicka **uploading an existing file**, dra in de fyra filerna och klicka **Commit changes**.
4. Gå till **Settings → Pages**. Under *Branch* väljer du `main` och `/ (root)` och klickar **Save**.
5. Efter 1–2 minuter ligger appen på `https://DITTNAMN.github.io/elpris/`.

## Lägg den på hemskärmen
- **iPhone:** öppna adressen i Safari → dela-knappen → **Lägg till på hemskärmen**. Den öppnas då i helskärm utan adressfält.
- **Android:** öppna i Chrome → menyn ⋮ → **Lägg till på startskärmen**.

## Använda
- Tryck på elområdet uppe till vänster för att byta område och välja spotpris, spotpris inkl. moms eller totalpris.
- Under totalpris fyller du i påslag, överföringsavgift, energiskatt och moms. De sparas per elområde i telefonen.
- Vrid telefonen till liggande läge för nattduksvyn med stor klocka. Tryck **Håll skärmen tänd** när den står på laddning.
- Tryck på en stapel för att se priset den timmen.

## Datakällor
| Område | Källa |
|---|---|
| SE1–SE4 | elprisetjustnu.se (reserv: Energy-Charts) |
| NO1–NO5 | hvakosterstrommen.no (reserv: Energy-Charts) |
| DK1, DK2 | Energi Data Service, Energinet, CC BY 4.0 (reserv: Energy-Charts) |
| FI, DE-LU, NL, BE, AT, FR, ES | Energy-Charts, Fraunhofer ISE |

Energy-Charts tillåter bara ett par anrop per minut, så appen sparar priserna och hämtar nya högst var 15:e minut.

**Innan du säljer:** elbörsernas priser får inte alltid återanvändas kommersiellt. Kontrollera licensen per källa och område först.
